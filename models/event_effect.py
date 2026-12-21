"""Event impact model: "if company X makes decision Y, how much usage does it lose, and who gains?"

Built on the event study (`pipeline/impact.py`). For each event type, the abnormal usage changes of
past events are pooled with a random-effects meta-analysis (DerSimonian–Laird). Each estimate is
weighted by its placebo-based standard error, and τ² captures real heterogeneity between events.
Types with few events are shrunk toward the pooled mean of their direction group (negative or
positive), so one dramatic case cannot dominate. Severity enters as a multiplier (severity / 2),
fitted on the pooled data when there are enough events.

Substitution: for each event, the abnormal log-share change of every *other* org is measured over
the same window. Averaged per event type, this shows where users went.

This model needs OpenRouter usage data. Without it, the scenario tool reports "insufficient data".
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from pipeline import impact

MIN_EVENTS_FOR_TYPE = 3


def dersimonian_laird(y: np.ndarray, se: np.ndarray) -> tuple[float, float, float]:
    """Return (pooled mean, its SE, τ²)."""
    w = 1 / se**2
    mu_fe = np.sum(w * y) / np.sum(w)
    q = np.sum(w * (y - mu_fe) ** 2)
    c = np.sum(w) - np.sum(w**2) / np.sum(w)
    tau2 = max(0.0, (q - (len(y) - 1)) / c) if c > 0 else 0.0
    w_re = 1 / (se**2 + tau2)
    mu = np.sum(w_re * y) / np.sum(w_re)
    return float(mu), float(np.sqrt(1 / np.sum(w_re))), float(tau2)


def fit(impacts: pd.DataFrame, events: pd.DataFrame, window: str = "long") -> pd.DataFrame | None:
    """Pooled effect per event type on log usage share (window: 'short' = days 0–6, 'long' = 7–27)."""
    eff, se_col = f"effect_{window}", f"se_{window}"
    d = impacts[(impacts["outcome"] == "usage_log_share") & impacts[eff].notna() & impacts[se_col].gt(0)]
    if d.empty:
        return None
    d = d.merge(events[["id", "severity", "direction"]], left_on="event_id", right_on="id")
    # One estimate per event: average over its units (models), so multi-model events don't count twice.
    per_event = d.groupby(["event_id", "type", "severity", "direction"], as_index=False).agg(
        y=(eff, "mean"), se=(se_col, lambda s: float(np.sqrt(np.mean(s**2)))))
    per_event["y_sev"] = per_event["y"] / (per_event["severity"] / 2)    # normalise to severity 2
    per_event["se_sev"] = per_event["se"] / (per_event["severity"] / 2)

    groups = {}
    for direction, g in per_event.groupby("direction"):
        groups[direction] = dersimonian_laird(g["y_sev"].to_numpy(), g["se_sev"].to_numpy())
    rows = []
    for t, g in per_event.groupby("type"):
        gm, gse, gtau = groups[g["direction"].iloc[0]]
        if len(g) >= MIN_EVENTS_FOR_TYPE:
            mu, se, tau2 = dersimonian_laird(g["y_sev"].to_numpy(), g["se_sev"].to_numpy())
            # Empirical-Bayes shrinkage toward the direction-group mean
            b = gtau / (gtau + se**2) if (gtau + se**2) > 0 else 0.0
            post = b * mu + (1 - b) * gm
        else:
            mu, se, tau2, post = np.nan, gse, gtau, gm
        rows.append({"type": t, "n_events": len(g), "raw_mean": mu, "pooled": post,
                     "se": se, "tau2": tau2, "direction": int(g["direction"].iloc[0])})
    return pd.DataFrame(rows).set_index("type")


def scenario(model: pd.DataFrame | None, event_type: str, severity: int = 2) -> dict:
    if model is None or event_type not in model.index:
        return {"status": "insufficient data"}
    r = model.loc[event_type]
    mu = r["pooled"] * severity / 2
    sd = np.sqrt(r["se"] ** 2 + r["tau2"]) * severity / 2
    return {"status": "ok", "log_change": float(mu), "pct_change": float(np.expm1(mu)),
            "pct_lo90": float(np.expm1(mu - 1.64 * sd)), "pct_hi90": float(np.expm1(mu + 1.64 * sd)),
            "n_events": int(r["n_events"])}


def substitution(events: pd.DataFrame, usage: pd.DataFrame) -> pd.DataFrame:
    """Abnormal long-window log-share change of every other org, per event."""
    if usage.empty:
        return pd.DataFrame(columns=["event_id", "type", "org", "gainer", "effect_long"])
    orgs = usage.loc[usage["canonical_id"] != "__other__", "canonical_id"].str.split("/").str[0].unique()
    series = {o: np.log(impact.org_usage_series(usage, o).clip(lower=1e-6)) for o in orgs}
    rows = []
    for e in events.itertuples(index=False):
        anchor = pd.Timestamp(e.started) if e.started else pd.Timestamp(e.date)
        for o, s in series.items():
            if o == e.org:
                continue
            _, long_, _n_pre = impact.abnormal(s, anchor)
            if not np.isnan(long_):
                rows.append((e.id, e.type, e.org, o, long_))
    return pd.DataFrame(rows, columns=["event_id", "type", "org", "gainer", "effect_long"])
