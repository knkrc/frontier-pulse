"""Event study: how did usage (and preference ratings) move around each curated event?

Method, per event and affected unit (a model or, for org-wide events, the org's total):

1. **Outcome series.** Daily log usage share from OpenRouter, or the text-arena rating.
2. **Counterfactual.** A linear trend fitted on a pre-event window [-56, -8] days before the
   earliest of announced / started / effective date. The gap before the event keeps leaks and
   anticipation out of the fit.
3. **Abnormal change.** The mean of (actual − projected trend) over a short window [0, +6] and a
   long window [+7, +27] after the event. For usage this is in log points: exp(x) − 1 ≈ % change.
4. **Placebo inference.** The same statistic computed at many non-event dates of the same series
   (excluding ±28 days around any event of that org). The p-value is the share of placebo effects
   at least as large in absolute value. This needs no distributional assumptions on noisy data.
5. **Confounders.** The result is flagged if the same org launched a model, or another logged event
   hit the same org, inside the window.

The effects are descriptive associations, not proven causal effects. The README and the app say so.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

PRE = (-56, -8)
SHORT = (0, 6)
LONG = (7, 27)
PLACEBO_EXCLUSION_DAYS = 28
MAX_PLACEBOS = 300


@dataclass(frozen=True)
class Spec:
    min_pre: int      # observations needed in the pre window
    min_post: int     # observations needed in each post window


DAILY = Spec(min_pre=14, min_post=4)
SPARSE = Spec(min_pre=3, min_post=1)     # arena leaderboards are published every few days


def abnormal(series: pd.Series, anchor: pd.Timestamp, pre_anchor: pd.Timestamp | None = None,
             spec: Spec = DAILY) -> tuple[float, float, int]:
    """Return (short-window effect, long-window effect, n_pre) for one series around one anchor date."""
    pre_anchor = pre_anchor if pre_anchor is not None else anchor
    s = series.dropna()
    if s.empty:
        return np.nan, np.nan, 0
    days = (s.index - anchor).days.to_numpy()
    pre_days = (s.index - pre_anchor).days.to_numpy()
    y = s.to_numpy(dtype=float)
    pre = (pre_days >= PRE[0]) & (pre_days <= PRE[1])
    n_pre = int(pre.sum())
    if n_pre < spec.min_pre:
        return np.nan, np.nan, n_pre
    # Fit a slope only when the pre window spans enough time. Otherwise use a flat (mean) baseline.
    if np.ptp(days[pre]) >= 7:
        b, a = np.polyfit(days[pre], y[pre], 1)
    else:
        b, a = 0.0, float(y[pre].mean())
    out = []
    for lo, hi in (SHORT, LONG):
        w = (days >= lo) & (days <= hi)
        out.append(float(np.mean(y[w] - (a + b * days[w]))) if w.sum() >= spec.min_post else np.nan)
    return out[0], out[1], n_pre


def placebo(series: pd.Series, exclude: list[pd.Timestamp], spec: Spec, rng: np.random.Generator,
            n: int = MAX_PLACEBOS) -> np.ndarray:
    """Effects at random non-event anchor dates. Returns array of shape (k, 2): short and long."""
    s = series.dropna()
    if len(s) < spec.min_pre + 2 * spec.min_post:
        return np.empty((0, 2))
    lo = s.index.min() + pd.Timedelta(days=-PRE[0])
    hi = s.index.max() - pd.Timedelta(days=LONG[1])
    if lo >= hi:
        return np.empty((0, 2))
    cands = pd.date_range(lo, hi, freq="D")
    for e in exclude:
        cands = cands[np.abs((cands - e).days) > PLACEBO_EXCLUSION_DAYS]
    if len(cands) == 0:
        return np.empty((0, 2))
    picks = rng.choice(cands, size=min(n, len(cands)), replace=False)
    res = [abnormal(s, pd.Timestamp(p), spec=spec)[:2] for p in picks]
    res = np.array(res, dtype=float)
    return res[~np.isnan(res).any(axis=1)] if len(res) else np.empty((0, 2))


def _p_value(effect: float, null: np.ndarray) -> float:
    if np.isnan(effect) or len(null) < 20:
        return np.nan
    return float((np.sum(np.abs(null) >= abs(effect)) + 1) / (len(null) + 1))


def _z(effect: float, null: np.ndarray) -> float:
    if np.isnan(effect) or len(null) < 20 or np.std(null) == 0:
        return np.nan
    return float((effect - np.mean(null)) / np.std(null))


# --------------------------------------------------------------------------- outcome series

def usage_series(usage: pd.DataFrame) -> dict[str, pd.Series]:
    """canonical_id → daily share (missing days = outside top 50)."""
    if usage.empty:
        return {}
    u = usage[usage["canonical_id"] != "__other__"].copy()
    u["date"] = pd.to_datetime(u["date"])
    return {cid: g.set_index("date")["share"].sort_index() for cid, g in u.groupby("canonical_id")}


def org_usage_series(usage: pd.DataFrame, org: str) -> pd.Series:
    u = usage[usage["canonical_id"].str.startswith(f"{org}/")].copy()
    if u.empty:
        return pd.Series(dtype=float)
    u["date"] = pd.to_datetime(u["date"])
    s = u.groupby("date")["share"].sum().sort_index()
    # Days on which none of the org's models made the top 50 count as zero share, not as missing.
    full = pd.date_range(pd.to_datetime(usage["date"]).min(), pd.to_datetime(usage["date"]).max())
    return s.reindex(full, fill_value=0.0)


def arena_series(arena: pd.DataFrame) -> dict[str, pd.Series]:
    """canonical_id → text-arena overall rating per leaderboard date (best variant with ≥ 500 votes)."""
    a = arena[(arena["arena"] == "text") & (arena["category"] == "overall") & (arena["vote_count"] >= 500)]
    a = a.assign(date=pd.to_datetime(a["date"]))
    best = a.groupby(["canonical_id", "date"])["rating"].max().reset_index()
    return {cid: g.set_index("date")["rating"].sort_index() for cid, g in best.groupby("canonical_id")}


# --------------------------------------------------------------------------- main

def _log(s: pd.Series) -> pd.Series:
    # Floor at 1e-6 so zero-share days (org fell out of the top 50) stay finite.
    return np.log(s.clip(lower=1e-6))


def run(events: pd.DataFrame, usage: pd.DataFrame, arena: pd.DataFrame, models: pd.DataFrame,
        seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    use = usage_series(usage)
    ar = arena_series(arena)
    ev_dates = events.assign(d=pd.to_datetime(events["date"]))
    launches = models.dropna(subset=["first_seen"]).assign(
        d=lambda m: pd.to_datetime(m["first_seen"]), org=lambda m: m["canonical_id"].str.split("/").str[0])

    rows = []
    for e in events.itertuples(index=False):
        eff = pd.Timestamp(e.date)
        anchor = pd.Timestamp(e.started) if e.started else eff
        pre_anchor = min([anchor] + ([pd.Timestamp(e.announced)] if e.announced else []))
        org_events = ev_dates[(ev_dates["org"] == e.org)]["d"].tolist()

        window = (anchor + pd.Timedelta(days=PRE[0]), anchor + pd.Timedelta(days=LONG[1]))
        flags = []
        l = launches[(launches["org"] == e.org) & launches["d"].between(anchor - pd.Timedelta(days=7), window[1])]
        if len(l):
            flags.append(f"same-org launch: {', '.join(l['canonical_id'].head(3))}")
        others = ev_dates[(ev_dates["org"] == e.org) & (ev_dates["id"] != e.id)
                          & ev_dates["d"].between(anchor - pd.Timedelta(days=7), window[1])]
        if len(others):
            flags.append(f"overlapping event: {', '.join(others['id'].head(2))}")
        if eff > pd.Timestamp.now().normalize():
            flags.append("scheduled: not yet in effect")

        units: list[tuple[str, str, pd.Series, Spec, bool]] = []
        if e.models:
            for m in e.models:
                if m in use:
                    units.append(("usage_log_share", m, _log(use[m]), DAILY, True))
                # Arena votes are cast through the API, so only API-side regressions can show up there.
                if m in ar and e.type == "quality_regression" and "api" in e.surface:
                    units.append(("arena_rating", m, ar[m], SPARSE, False))
        elif not usage.empty:
            s = org_usage_series(usage, e.org)
            if len(s):
                units.append(("usage_log_share", f"{e.org}/*", _log(s), DAILY, True))

        if not units:
            rows.append({"event_id": e.id, "type": e.type, "org": e.org, "outcome": None, "unit": None,
                         "status": "no outcome data", "flags": "; ".join(flags)})
            continue
        for outcome, unit, s, spec, is_log in units:
            short, long_, n_pre = abnormal(s, anchor, pre_anchor, spec)
            null = placebo(s, org_events, spec, rng)
            rows.append({
                "event_id": e.id, "type": e.type, "org": e.org, "outcome": outcome, "unit": unit,
                "anchor": anchor.date().isoformat(), "n_pre": n_pre,
                "effect_short": short, "effect_long": long_,
                "pct_short": float(np.expm1(short)) if is_log and not np.isnan(short) else np.nan,
                "pct_long": float(np.expm1(long_)) if is_log and not np.isnan(long_) else np.nan,
                "se_short": float(np.std(null[:, 0])) if len(null) >= 20 else np.nan,
                "se_long": float(np.std(null[:, 1])) if len(null) >= 20 else np.nan,
                "z_short": _z(short, null[:, 0]) if len(null) else np.nan,
                "z_long": _z(long_, null[:, 1]) if len(null) else np.nan,
                "p_short": _p_value(short, null[:, 0]) if len(null) else np.nan,
                "p_long": _p_value(long_, null[:, 1]) if len(null) else np.nan,
                "n_placebo": len(null),
                "status": "ok" if not (np.isnan(short) and np.isnan(long_)) else "insufficient data",
                "flags": "; ".join(flags),
            })
    return pd.DataFrame(rows)
