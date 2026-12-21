"""Trend forecast: where will each model's preference rating (and usage share) be in 30/60/90 days?

Chosen method ("drift"): last value + a learned drift that depends on the horizon and on the
series' age. New models' Arena ratings typically move in their first weeks as votes accumulate;
established ones barely move. The drift table is learned only from origins *before* the test
period. A damped linear trend was also tried: it extrapolates vote noise and lost to the naive
baseline at every horizon, so it is kept only for the backtest record.

Prediction intervals are empirical: quantiles of out-of-sample errors at the same horizon and age
bucket (split-conformal), so no Gaussian assumption is needed.

The app also shows "who leads in 90 days" probabilities, by Monte Carlo over the backtest error
distribution (errors drawn independently per model, which is conservative for close races).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

HORIZONS = (30, 60, 90)
FIT_DAYS = 120
PHI = 0.97            # per-step damping on the trend (per leaderboard update ≈ few days)
MIN_POINTS = 4


def _damped(t: np.ndarray, y: np.ndarray, h_days: int) -> float:
    """Fit y ≈ a + b·t on the window and extrapolate with a damped slope."""
    if len(y) < MIN_POINTS or np.ptp(t) < 14:
        return float(y[-1])
    b, a = np.polyfit(t, y, 1)
    # damping in days: the slope contribution saturates at b·Σφ^(d/7) over h days (weekly steps)
    steps = h_days / 7
    damp = PHI * (1 - PHI ** steps) / (1 - PHI) * 7
    return float(a + b * t[-1] + b * damp)


def forecast_series(s: pd.Series, origin: pd.Timestamp, h: int, method: str = "damped") -> float:
    w = s[(s.index <= origin) & (s.index > origin - pd.Timedelta(days=FIT_DAYS))].dropna()
    if w.empty:
        return np.nan
    if method == "naive":
        return float(w.iloc[-1])
    t = (w.index - origin).days.to_numpy(dtype=float)
    return _damped(t, w.to_numpy(dtype=float), h)


def _value_at(s: pd.Series, when: pd.Timestamp, tol_days: int = 10) -> float:
    """Observed value nearest to `when` (leaderboards are not daily)."""
    if s.empty:
        return np.nan
    i = np.abs((s.index - when).days).argmin()
    return float(s.iloc[i]) if abs((s.index[i] - when).days) <= tol_days else np.nan


AGE_BINS = [0, 30, 90, 180, 100_000]
AGE_LABELS = ["<30d", "30-90d", "90-180d", ">180d"]


def age_bucket(age_days) -> pd.Categorical:
    return pd.cut(pd.Series(age_days, dtype=float), AGE_BINS, labels=AGE_LABELS, right=False)


def backtest(series: dict[str, pd.Series], start: str, end: str, step_days: int = 14) -> pd.DataFrame:
    """Rolling-origin record of the naive and damped forecasts for every horizon, with series age."""
    rows = []
    for origin in pd.date_range(start, end, freq=f"{step_days}D"):
        for cid, s in series.items():
            if s.index.min() > origin - pd.Timedelta(days=7) or s.index.max() < origin:
                continue
            for h in HORIZONS:
                truth = _value_at(s, origin + pd.Timedelta(days=h))
                if np.isnan(truth):
                    continue
                age = (origin - s.index.min()).days
                for method in ("damped", "naive"):
                    f = forecast_series(s, origin, h, method)
                    if not np.isnan(f):
                        rows.append((origin, cid, h, age, method, f, truth))
    bt = pd.DataFrame(rows, columns=["origin", "unit", "h", "age", "method", "forecast", "truth"])
    bt["age_bucket"] = age_bucket(bt["age"]).to_numpy()
    return bt.assign(error=lambda d: d["truth"] - d["forecast"])


def fit_drift(bt: pd.DataFrame) -> pd.Series:
    """Median naive error per (horizon, age bucket): the expected drift."""
    n = bt[bt["method"] == "naive"]
    return n.groupby(["h", "age_bucket"], observed=True)["error"].median()


def add_drift_method(bt: pd.DataFrame, drift: pd.Series) -> pd.DataFrame:
    n = bt[bt["method"] == "naive"].copy()
    d = drift.reindex(pd.MultiIndex.from_arrays([n["h"], n["age_bucket"]])).fillna(0).to_numpy()
    n["forecast"] = n["forecast"] + d
    n["method"] = "drift"
    n["error"] = n["truth"] - n["forecast"]
    return pd.concat([bt, n], ignore_index=True)


def evaluate(series: dict[str, pd.Series], train: tuple[str, str], test: tuple[str, str]):
    """Learn drift on the train origins, then score every method on the test origins."""
    bt_train = backtest(series, *train)
    drift = fit_drift(bt_train)
    bt_test = add_drift_method(backtest(series, *test), drift)
    return drift, bt_train, bt_test


def summarize(bt: pd.DataFrame) -> pd.DataFrame:
    g = bt.groupby(["h", "method"])["error"]
    return pd.DataFrame({
        "n": g.size(), "mae": g.apply(lambda e: e.abs().mean()), "bias": g.mean(),
        "q05": g.quantile(0.05), "q95": g.quantile(0.95),
    }).reset_index()


def forecast(series: dict[str, pd.Series], drift: pd.Series, bt_test: pd.DataFrame,
             origin: pd.Timestamp) -> pd.DataFrame:
    """Drift forecasts with 90 % conformal intervals (per horizon × age bucket) for live series."""
    d = bt_test[bt_test["method"] == "drift"]
    q = d.groupby(["h", "age_bucket"], observed=True)["error"].quantile([0.05, 0.95]).unstack()
    qh = d.groupby("h")["error"].quantile([0.05, 0.95]).unstack()
    rows = []
    for cid, s in series.items():
        s = s.dropna()
        if s.empty or s.index.max() < origin - pd.Timedelta(days=21):     # stale: no forecast
            continue
        last = float(s.iloc[-1])
        bucket = age_bucket([(origin - s.index.min()).days]).iloc[0]
        for h in HORIZONS:
            f = last + float(drift.get((h, bucket), 0.0))
            lo, hi = (q.loc[(h, bucket)] if (h, bucket) in q.index else qh.loc[h])[[0.05, 0.95]]
            rows.append((cid, h, str(bucket), last, f, f + lo, f + hi))
    return pd.DataFrame(rows, columns=["unit", "h", "age_bucket", "last", "forecast", "lo90", "hi90"])


def frontier(series: dict[str, pd.Series]) -> pd.DataFrame:
    """Top rating and leader on every leaderboard date."""
    df = pd.DataFrame(series)
    top = df.idxmax(axis=1)
    return pd.DataFrame({"top_rating": df.max(axis=1), "leader": top,
                         "org": top.str.split("/").str[0]}).dropna()


def turnover(series: dict[str, pd.Series], h: int = 90, since: str = "2024-06-01") -> dict:
    """How often the #1 model h days later had not yet appeared at the origin, and which orgs
    produced those new leaders (from leaderboard history)."""
    fr = frontier(series)
    first = {cid: s.dropna().index.min() for cid, s in series.items()}
    rows = []
    for origin in fr.index[fr.index >= since]:
        later = fr.index[fr.index >= origin + pd.Timedelta(days=h)]
        if later.empty:
            break
        lead = fr.loc[later[0], "leader"]
        rows.append((origin, lead, first[lead] > origin, lead.split("/")[0]))
    t = pd.DataFrame(rows, columns=["origin", "leader_later", "new_entrant", "org"])
    new = t[t["new_entrant"]]
    return {"h": h, "n_origins": len(t), "p_new_leader": float(t["new_entrant"].mean()),
            "new_leader_orgs": new["org"].value_counts(normalize=True).to_dict()}


def frontier_trend(series: dict[str, pd.Series], days: int = 365) -> dict:
    """Pace of the frontier: Elo/month of the top rating over the last `days`."""
    fr = frontier(series)
    w = fr[fr.index >= fr.index.max() - pd.Timedelta(days=days)]
    t = (w.index - w.index.max()).days.to_numpy(dtype=float)
    b, _a = np.polyfit(t, w["top_rating"].to_numpy(), 1)
    return {"elo_per_month": float(b * 30.44), "current_top": float(w["top_rating"].iloc[-1]),
            "leader": w["leader"].iloc[-1], "window_days": days}


def leader_probabilities(fc: pd.DataFrame, bt_test: pd.DataFrame, h: int = 90, top: int = 15,
                         n_sims: int = 4000, seed: int = 0) -> pd.Series:
    """P(highest rating at horizon h), sampling each model's error from its own age bucket."""
    rng = np.random.default_rng(seed)
    d = bt_test[(bt_test["method"] == "drift") & (bt_test["h"] == h)]
    pools = {b: g["error"].to_numpy() for b, g in d.groupby("age_bucket", observed=True)}
    allerr = d["error"].to_numpy()
    f = fc[fc["h"] == h].nlargest(top, "forecast")
    noise = np.column_stack([rng.choice(pools.get(b, allerr), size=n_sims) for b in f["age_bucket"]])
    sims = f["forecast"].to_numpy()[None, :] + noise
    wins = np.bincount(sims.argmax(axis=1), minlength=len(f)) / n_sims
    return pd.Series(wins, index=f["unit"].to_numpy()).sort_values(ascending=False)


def leader_outlook(fc: pd.DataFrame, bt_test: pd.DataFrame, turn: dict, h: int = 90,
                   top: int = 15) -> pd.DataFrame:
    """Who is #1 in h days? Incumbents share (1 − p_new) in proportion to their Monte-Carlo odds;
    "a new release from org X" gets p_new × X's historical share of new leaders (add-one smoothed)."""
    inc = leader_probabilities(fc, bt_test, h=h, top=top) * (1 - turn["p_new_leader"])
    orgs = turn["new_leader_orgs"]
    n = turn["n_origins"] * turn["p_new_leader"]
    k = len(orgs) + 1                                     # +1 bucket: "another lab"
    smoothed = {o: (p * n + 1) / (n + k) for o, p in orgs.items()}
    smoothed["other"] = 1 / (n + k)
    new = pd.Series({f"new release: {o}": p * turn["p_new_leader"] for o, p in smoothed.items()})
    out = pd.concat([inc.rename("p").to_frame().assign(kind="incumbent"),
                     new.rename("p").to_frame().assign(kind="new release")])
    return out.sort_values("p", ascending=False)
