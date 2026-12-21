"""Epoch AI: Benchmarking Hub + AI Models database (CC BY 4.0).

Attribution: "Epoch AI, 'Capabilities & benchmarking' and 'AI Models'. Published online at epoch.ai."
"""
from __future__ import annotations

import zipfile

import pandas as pd

from .. import http
from ..paths import RAW

BENCH_URL = "https://epoch.ai/data/benchmark_data.zip"
MODELS_URL = "https://epoch.ai/data/all_ai_models.csv"
RAW_DIR = RAW / "epoch"

MODEL_COLUMNS = {
    "Model": "model",
    "Organization": "organization",
    "Publication date": "publication_date",
    "Parameters": "parameters",
    "Active parameters": "active_parameters",
    "Training compute (FLOP)": "training_compute_flop",
    "Model accessibility": "accessibility",
    "Open model weights?": "open_weights",
    "Frontier model": "frontier_model",
    "Hugging Face developer id": "hf_developer_id",
    "Country (of organization)": "country",
    "Domain": "domain",
}


# Benchmarks whose `benchmark_metadata.csv` row has no source file, even though the file ships in the
# archive. Only 0–1-scalable, usability-relevant ones are mapped. Open-ended scales (Elo, dollars,
# minutes) are left out on purpose. Format: benchmark → (file, score column, multiplier to [0, 1]).
FALLBACK_SOURCES = {
    "SWE-Bench verified": ("swe_bench_verified.csv", "mean_score", 1.0),
    "HLE": ("hle_external.csv", "Accuracy", 1.0),
    "CursorBench": ("cursorbench_external.csv", "Score", 1.0),
    "SciCode": ("scicode_external.csv", "Score", 1.0),
    "DeepSWE": ("deepswe_external.csv", "Pass@1", 1.0),
    "CritPt": ("critpt_external.csv", "Accuracy", 1.0),
    "EnigmaEval": ("enigma_eval_external.csv", "Accuracy", 1.0),
    "LiveBench": ("live_bench_external.csv", "Global average", 0.01),
    "Lech Mazur Writing": ("lech_mazur_writing_external.csv", "Mean score", 0.1),
    "ForecastBench": ("forecastbench_external.csv", "Overall score", 0.01),
    "GDP.pdf": ("gdp_pdf_external.csv", "GDP.pdf score", 1.0),
}


def fetch() -> None:
    with http.client() as c:
        http.download(c, BENCH_URL, RAW_DIR / "benchmark_data.zip")
        http.download(c, MODELS_URL, RAW_DIR / "all_ai_models.csv")


def _zip() -> zipfile.ZipFile:
    return zipfile.ZipFile(RAW_DIR / "benchmark_data.zip")


def load_scores() -> pd.DataFrame:
    """Per model-version benchmark scores for every benchmark Epoch documents.

    `benchmark_metadata.csv` gives each benchmark's source file and headline score column. We
    normalise each score to [0, 1] by multiplying with `scale` and keep `random_baseline` / `score_ceiling` so models
    can rescale later.
    """
    z = _zip()
    meta = pd.read_csv(z.open("benchmark_metadata.csv"))
    names = set(z.namelist())
    frames = []
    for b in meta.itertuples(index=False):
        if not isinstance(b.source_file, str) or b.source_file not in names:
            continue
        df = pd.read_csv(z.open(b.source_file))
        if b.score_column not in df or "Model version" not in df:
            continue
        # `scale` is a multiplier to [0, 1]: 0.01 for percentages, 1.0 for fractions
        scale = float(b.scale) if pd.notna(b.scale) and b.scale else 1.0
        frames.append(
            pd.DataFrame(
                {
                    "model_version": df["Model version"].astype(str),
                    "organization": df.get("Organization"),
                    "release_date": df.get("Release date"),
                    "benchmark": b.benchmark,
                    "score": pd.to_numeric(df[b.score_column], errors="coerce") * scale,
                    "random_baseline": b.random_baseline,
                    "score_ceiling": b.score_ceiling,
                    "in_eci": bool(b.in_eci),
                    "superseded_by": b.superseded_by if isinstance(b.superseded_by, str) else None,
                }
            )
        )
    loaded = {f["benchmark"].iat[0] for f in frames if len(f)}
    for bench, (file, col, scale) in FALLBACK_SOURCES.items():
        if bench in loaded or file not in names:
            continue
        df = pd.read_csv(z.open(file))
        frames.append(pd.DataFrame({
            "model_version": df["Model version"].astype(str), "organization": df.get("Organization"),
            "release_date": df.get("Release date"), "benchmark": bench,
            "score": pd.to_numeric(df[col], errors="coerce") * scale,
            "random_baseline": 0.0, "score_ceiling": 1.0, "in_eci": False, "superseded_by": None,
        }))
    out = pd.concat(frames, ignore_index=True).dropna(subset=["score"])
    # Several runs per model version are possible; keep the best headline score, as Epoch does.
    return (
        out.sort_values("score", ascending=False)
        .drop_duplicates(subset=["model_version", "benchmark"])
        .reset_index(drop=True)
    )


def load_eci() -> pd.DataFrame:
    """Epoch Capabilities Index: a single IRT-style capability score per model, with CIs."""
    df = pd.read_csv(_zip().open("epoch_capabilities_index/eci_scores.csv"))
    return df.rename(
        columns={
            "Model": "model", "Display name": "display_name", "Organization": "organization",
            "Model accessibility": "accessibility", "Accessibility group": "accessibility_group",
            "Country (of organization)": "country",
        }
    )[["model", "display_name", "eci", "eci_ci_low", "eci_ci_high", "date", "organization",
       "accessibility", "accessibility_group", "model_versions"]]


def load_models() -> pd.DataFrame:
    df = pd.read_csv(RAW_DIR / "all_ai_models.csv", low_memory=False)
    df = df[[c for c in MODEL_COLUMNS if c in df]].rename(columns=MODEL_COLUMNS)
    # Language models only. Domain is a comma-separated list such as "Language,Vision".
    return df[df["domain"].fillna("").str.contains("Language")].reset_index(drop=True)
