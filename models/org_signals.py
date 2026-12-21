"""Provider-risk signals from the event log, used by the recommender.

Each negative event (price increase, rate-limit cut, deprecation, quality regression, access
restriction, …) adds weight to its org, per surface:

    weight = severity × confidence factor × 0.5^(age / HALF_LIFE_DAYS)

The sum maps to a 0–1 risk with 1 − exp(−sum / SCALE). Positive events (price cuts, open-weight
releases) do not offset risk. A cheaper model doesn't undo a surprise retirement.

This is a transparent heuristic, not a trained model. The recommender only uses it when the user
asks to weigh provider risk, and it always shows the underlying events.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HALF_LIFE_DAYS = 180
SCALE = 4.0
CONFIDENCE = {"confirmed": 1.0, "reported": 0.7, "alleged": 0.4}
SURFACES = ("api", "subscription", "consumer_app", "open_weights")


def org_signals(events: pd.DataFrame, today: pd.Timestamp) -> dict:
    ev = events.assign(d=pd.to_datetime(events["date"]))
    past = ev[(ev["direction"] < 0) & (ev["d"] <= today)].copy()
    past["age"] = (today - past["d"]).dt.days
    past["w"] = (past["severity"] * past["confidence"].map(CONFIDENCE).fillna(0.5)
                 * 0.5 ** (past["age"] / HALF_LIFE_DAYS))
    out = {}
    for org, g in past.groupby("org"):
        risk = {}
        for s in SURFACES:
            w = g[g["surface"].map(lambda xs, s=s: s in xs)]["w"].sum()
            risk[s] = round(float(1 - np.exp(-w / SCALE)), 3)
        recent = g[g["age"] <= 365].sort_values("d", ascending=False).head(4)
        out[org] = {
            "risk": risk,
            "recent": [{"id": r.id, "date": r.date, "type": r.type, "title": r.title,
                        "surface": list(r.surface), "severity": int(r.severity)}
                       for r in recent.itertuples(index=False)],
        }
    return out


def model_warnings(events: pd.DataFrame, models: pd.DataFrame, today: pd.Timestamp) -> dict[str, list]:
    """Per-model notices: "retired" (an API deprecation in the log has taken effect, so the
    recommender drops the model), "scheduled" retirements (event log + OpenRouter
    `expiration_date`), and "recent" model-specific negative events (last 120 days)."""
    w: dict[str, list] = {}
    ev = events.assign(d=pd.to_datetime(events["date"]))
    for e in ev[ev["direction"] < 0].itertuples(index=False):
        for m in e.models:
            age = (today - e.d).days
            if e.type == "deprecation" and "api" in e.surface and e.d <= today:
                w.setdefault(m, []).append({"kind": "retired", "date": e.date, "type": e.type,
                                            "title": e.title, "surface": list(e.surface)})
            elif e.d > today:
                w.setdefault(m, []).append({"kind": "scheduled", "date": e.date, "type": e.type,
                                            "title": e.title, "surface": list(e.surface)})
            elif age <= 120:
                w.setdefault(m, []).append({"kind": "recent", "date": e.date, "type": e.type,
                                            "title": e.title, "surface": list(e.surface)})
    exp = models.dropna(subset=["expiration_date"])
    for cid, d in zip(exp["canonical_id"], exp["expiration_date"]):
        if pd.Timestamp(d) >= today:
            w.setdefault(cid, []).append({"kind": "scheduled", "date": str(d)[:10], "type": "deprecation",
                                          "title": "Scheduled retirement on OpenRouter", "surface": ["api"]})
    return w
