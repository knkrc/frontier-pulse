"""Time series for the web app: the weekly frontier per lab and each current model's rating.

Writes data/exports/history.json:

    dates      weekly dates (Mondays) since HISTORY_START, plus the latest leaderboard date
    frontier   {"top": [...], "leader": [...]}: the best overall text-Arena rating and its model
    orgs       {org: [...]}: each lab's best rating that week (labs that ever led, plus the big ones)
    models     {canonical_id: [...]}: rating per week for models in predictions.json (null = not rated)

Ratings are rounded to 0.1 Elo; nulls keep the arrays aligned with `dates`.
"""
from __future__ import annotations

import json

import pandas as pd

from pipeline.paths import EXPORTS

HISTORY_START = "2024-01-01"
ORGS = ("openai", "google", "anthropic", "xai", "deepseek", "meta", "qwen")


def _r(v) -> float | None:
    return None if pd.isna(v) else round(float(v), 1)


def weekly(series: dict[str, pd.Series], start: str = HISTORY_START, stale_days: int = 28) -> pd.DataFrame:
    """Wide table (week × model): the last rating seen in the previous `stale_days` days."""
    df = pd.DataFrame(series).sort_index()
    df.index = pd.to_datetime(df.index)
    weeks = pd.date_range(pd.Timestamp(start), df.index.max(), freq="W-MON")
    weeks = weeks.union([df.index.max()])                  # end on the latest leaderboard, not the last Monday
    idx = df.index.union(weeks)
    when = pd.Series(df.index, index=df.index)
    seen = pd.DataFrame({c: when.where(df[c].notna()) for c in df.columns}).reindex(idx).ffill()
    vals = df.reindex(idx).ffill()
    age = seen.rsub(pd.Series(idx, index=idx), axis=0)
    return vals.where(age <= pd.Timedelta(days=stale_days)).reindex(weeks)


def build(series: dict[str, pd.Series], model_ids: list[str]) -> dict:
    w = weekly(series)
    w = w.loc[w.notna().any(axis=1).idxmax():]          # start at the first week with data
    top = w.max(axis=1)
    leader = w.apply(lambda r: r.idxmax() if r.notna().any() else None, axis=1)
    orgs = {o: [_r(v) for v in w[[c for c in w.columns if c.split("/")[0] == o]].max(axis=1)]
            for o in ORGS if any(c.split("/")[0] == o for c in w.columns)}
    models = {m: [_r(v) for v in w[m]] for m in model_ids if m in w.columns and w[m].notna().any()}
    return {
        "dates": [d.date().isoformat() for d in w.index],
        "frontier": {"top": [_r(v) for v in top], "leader": [None if pd.isna(v) else v for v in leader]},
        "orgs": orgs,
        "models": models,
    }


def write(series: dict[str, pd.Series], model_ids: list[str]) -> dict:
    payload = build(series, model_ids)
    (EXPORTS / "history.json").write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return payload
