"""Shared inputs for every model: the capability matrix and per-model features."""
from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline.paths import PROCESSED

MIN_COL_OBS = 15      # a benchmark/category needs this many models to be a column
MIN_ROW_OBS = 3       # a model needs this many observed columns to be a row

# Arena columns used as capability measurements (latest leaderboard, best variant ≥ 500 votes).
ARENA_COLUMNS = {
    ("text", "overall"): "arena:overall", ("text", "coding"): "arena:coding",
    ("text", "math"): "arena:math", ("text", "creative_writing"): "arena:creative_writing",
    ("text", "instruction_following"): "arena:instruction_following",
    ("text", "hard_prompts"): "arena:hard_prompts", ("text", "multi_turn"): "arena:multi_turn",
    ("text", "longer_query"): "arena:longer_query", ("text", "expert"): "arena:expert",
    ("text", "non_english"): "arena:non_english", ("text", "chinese"): "arena:chinese",
    ("text", "industry_software_and_it_services"): "arena:industry_software",
    ("text", "industry_medicine_and_healthcare"): "arena:industry_medicine",
    ("text", "industry_legal_and_government"): "arena:industry_legal",
    ("text", "industry_business_and_management_and_financial_operations"): "arena:industry_business",
    ("webdev", "overall"): "arena:webdev", ("vision", "overall"): "arena:vision",
    ("search", "overall"): "arena:search", ("document", "overall"): "arena:document",
}


def load(name: str) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / f"{name}.parquet")


def _logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def benchmark_matrix(benchmarks: pd.DataFrame) -> pd.DataFrame:
    """Model × benchmark, scores rescaled between random baseline and ceiling, then logit."""
    b = benchmarks.dropna(subset=["canonical_id", "score"]).copy()
    base = b["random_baseline"].fillna(0).astype(float)
    ceil = b["score_ceiling"].fillna(1).astype(float).where(lambda c: c > base + 1e-6, 1.0)
    b["x"] = _logit((b["score"] - base) / (ceil - base))
    m = b.groupby(["canonical_id", "benchmark"])["x"].max().unstack()   # best variant, as on leaderboards
    m.columns = [f"bench:{c}" for c in m.columns]
    return m


def arena_matrix(arena: pd.DataFrame, as_of: str | None = None) -> pd.DataFrame:
    """Model × arena category: rating on the latest leaderboard of each arena (on/before `as_of`)."""
    a = arena[arena["vote_count"] >= 500]
    if as_of:
        a = a[a["date"] <= as_of]
    cols = {}
    for (arena_name, cat), col in ARENA_COLUMNS.items():
        x = a[(a["arena"] == arena_name) & (a["category"] == cat)]
        if x.empty:
            continue
        x = x[x["date"] == x["date"].max()]
        cols[col] = x.groupby("canonical_id")["rating"].max()
    return pd.DataFrame(cols)


def capability_matrix(include_arena: bool = True, as_of: str | None = None) -> pd.DataFrame:
    """Raw (unstandardised) capability matrix, filtered to well-observed rows and columns."""
    bench = load("benchmarks")
    if as_of:
        bench = bench[pd.to_datetime(bench["release_date"], errors="coerce") <= as_of]
    parts = [benchmark_matrix(bench)]
    if include_arena:
        parts.append(arena_matrix(load("arena_ratings"), as_of))
    m = pd.concat(parts, axis=1)
    for _ in range(3):                      # filtering rows changes column counts and vice versa
        m = m.loc[:, m.notna().sum() >= MIN_COL_OBS]
        m = m[m.notna().sum(axis=1) >= MIN_ROW_OBS]
    return m.sort_index()


def model_features(models: pd.DataFrame) -> pd.DataFrame:
    """Non-capability features per model (price, context, openness…) for the Usability Index."""
    f = models.set_index("canonical_id")
    price = (f["price_in_per_mtok"] * 3 + f["price_out_per_mtok"]) / 4    # 3:1 input:output blend
    out = pd.DataFrame(index=f.index)
    out["log_price"] = np.log10(price.where(price > 0))
    out["log_context"] = np.log2(f["context_length"].where(f["context_length"] > 0))
    out["open_weight"] = f["is_open_weight"].astype(float)
    out["reasoning"] = f["reasoning_efforts"].fillna("").str.len().gt(0).astype(float)
    out["tools"] = f["supports_tools"].astype(float)
    out["vision"] = f["input_modalities"].fillna("").str.contains("image").astype(float)
    first = pd.to_datetime(f["first_seen"], errors="coerce")
    out["age_days"] = (pd.Timestamp.now().normalize() - first).dt.days.astype(float)
    out["on_openrouter"] = f["on_openrouter"].astype(float)
    return out
