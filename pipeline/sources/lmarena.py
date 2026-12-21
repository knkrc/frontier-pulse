"""LMArena human-preference leaderboards (Hugging Face `lmarena-ai/leaderboard-dataset`, CC BY 4.0).

Each arena (config) has a `full` split with every published leaderboard since 2023 and a `latest` split.
Attribution: "Source: LMArena (lmarena.ai), lmarena-ai/leaderboard-dataset. Licensed under CC BY 4.0."
"""
from __future__ import annotations

import pandas as pd

from .. import http
from ..paths import RAW

REPO = "https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset/resolve/main"
RAW_DIR = RAW / "lmarena"

# Arenas that measure general-purpose LLM usability. Style-control and factuality variants are
# re-scorings of the same votes. We may add them later as robustness checks.
ARENAS = ("text", "webdev", "vision", "search", "document", "agent")

COLUMNS = [
    "leaderboard_publish_date", "arena", "category", "model_name", "organization", "license",
    "rating", "rating_lower", "rating_upper", "vote_count", "rank",
]


def fetch(arenas: tuple[str, ...] = ARENAS) -> list[str]:
    done = []
    with http.client() as c:
        for a in arenas:
            http.download(c, f"{REPO}/{a}/full-00000-of-00001.parquet", RAW_DIR / f"{a}_full.parquet")
            done.append(a)
    return done


def load(arenas: tuple[str, ...] = ARENAS) -> pd.DataFrame:
    frames = []
    for a in arenas:
        p = RAW_DIR / f"{a}_full.parquet"
        if not p.exists():
            continue
        df = pd.read_parquet(p)
        df["arena"] = a
        for col in COLUMNS:
            if col not in df:
                df[col] = None
        frames.append(df[COLUMNS])
    if not frames:
        return pd.DataFrame(columns=COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    out = out.rename(columns={"leaderboard_publish_date": "date"})
    out["date"] = pd.to_datetime(out["date"]).dt.date.astype(str)
    out["category"] = out["category"].astype("category")
    out["arena"] = out["arena"].astype("category")
    return out
