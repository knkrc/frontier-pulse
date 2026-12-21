"""Detect events directly from data, complementing the hand-curated log.

* Price changes: compare consecutive OpenRouter catalog snapshots per model (needs ≥ 2 snapshots).
  The weekly refresh builds this history going forward.
* Scheduled retirements: OpenRouter's `expiration_date` field.

Detected events are machine-generated, so they live in data/processed/detected_events.parquet,
separate from the curated events/*.yaml.
"""
from __future__ import annotations

import pandas as pd

# Ignore rounding noise and tiny provider adjustments.
MIN_PRICE_CHANGE = 0.05


def price_changes(catalog: pd.DataFrame) -> pd.DataFrame:
    cols = ["date", "canonical_id", "or_id", "type", "field", "old", "new", "rel_change"]
    base = catalog[catalog["or_variant"].isna()] if "or_variant" in catalog else catalog
    if base["snapshot_date"].nunique() < 2:
        return pd.DataFrame(columns=cols)
    rows = []
    for or_id, g in base.sort_values("snapshot_date").groupby("or_id"):
        g = g.drop_duplicates("snapshot_date")
        for field in ("price_in_per_mtok", "price_out_per_mtok"):
            prev = g[field].shift()
            for date, cid, old, new in zip(g["snapshot_date"], g["canonical_id"], prev, g[field]):
                if pd.isna(old) or pd.isna(new) or old <= 0:
                    continue
                rel = new / old - 1
                if abs(rel) >= MIN_PRICE_CHANGE:
                    rows.append((date, cid, or_id, "price_increase" if rel > 0 else "price_decrease",
                                 field, old, new, rel))
    return pd.DataFrame(rows, columns=cols)


def scheduled_retirements(catalog: pd.DataFrame) -> pd.DataFrame:
    latest = catalog[catalog["snapshot_date"] == catalog["snapshot_date"].max()]
    s = latest.dropna(subset=["expiration_date"])
    return pd.DataFrame({
        "date": s["expiration_date"].astype(str), "canonical_id": s["canonical_id"], "or_id": s["or_id"],
        "type": "deprecation", "field": "expiration_date", "old": None, "new": None, "rel_change": None,
    })


def detect(catalog: pd.DataFrame) -> pd.DataFrame:
    out = pd.concat([price_changes(catalog), scheduled_retirements(catalog)], ignore_index=True)
    out["source"] = "openrouter_catalog"
    return out.sort_values("date").reset_index(drop=True)
