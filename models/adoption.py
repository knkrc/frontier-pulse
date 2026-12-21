"""Adoption forecast: what usage share will a new model reach in week 4 and week 12?

Training rows are model launches seen in OpenRouter's daily top-50 since 2025-01-15, so launches
are not cut off at the start of the data. The target is the log mean share over days 22–28 (week 4)
and days 78–84 (week 12) after first appearance. A day outside the top 50 counts as a floor value,
because the true share is below the 50th model's share.

Features, all known at launch: general capability (from the capability model), blended log price,
open weights, reasoning, log context, the org's share in the 28 days before launch, the org's track
record (the mean week-4 log share of its earlier launches, counting only those whose week 4 had
already passed), and days since the org's previous launch. The model is ridge regression, since the dataset is small and a linear
model is easy to inspect. The test split is by time (later launches), compared against
"org prior" and "global mean" baselines. Intervals come from split-conformal residual quantiles.

This model needs OpenRouter usage data (OPENROUTER_API_KEY). Without it, `fit` returns None.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import RidgeCV
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

FLOOR = 1e-5
WEEKS = {"w4": (22, 28), "w12": (78, 84)}
FEATURES = ["capability", "log_price", "open_weight", "reasoning", "log_context",
            "org_prior_log_share", "org_track_record", "days_since_org_launch"]
DATA_START = pd.Timestamp("2025-01-15")


def launch_panel(usage: pd.DataFrame, feats: pd.DataFrame, capability: pd.Series) -> pd.DataFrame:
    u = usage[usage["canonical_id"] != "__other__"].copy()
    u["date"] = pd.to_datetime(u["date"])
    days = pd.date_range(u["date"].min(), u["date"].max())
    wide = u.pivot_table(index="date", columns="canonical_id", values="share", aggfunc="sum").reindex(days)
    first = wide.notna().idxmax()
    last_day = days.max()
    org_of = pd.Series(wide.columns.str.split("/").str[0], index=wide.columns)
    org_share = wide.fillna(0).T.groupby(org_of).sum().T

    launches = first[first >= DATA_START].sort_values()
    rows = []
    for cid, t0 in launches.items():
        org = cid.split("/")[0]
        prior = org_share.loc[t0 - pd.Timedelta(days=28): t0 - pd.Timedelta(days=1), org] \
            if org in org_share else pd.Series(dtype=float)
        prev = launches[(launches.index.str.startswith(org + "/")) & (launches < t0)]
        r = {"canonical_id": cid, "launch": t0, "org": org,
             "org_prior_log_share": np.log(max(prior.mean(), FLOOR)) if len(prior) else np.log(FLOOR),
             "days_since_org_launch": float((t0 - prev.max()).days) if len(prev) else 365.0,
             "capability": capability.get(cid, np.nan)}
        for k, (a, b) in WEEKS.items():
            if t0 + pd.Timedelta(days=b) > last_day:
                r[k] = np.nan                                    # not observed yet
            else:
                w = wide.loc[t0 + pd.Timedelta(days=a): t0 + pd.Timedelta(days=b), cid].fillna(FLOOR)
                r[k] = float(np.log(w.clip(lower=FLOOR).mean()))
        rows.append(r)
    p = pd.DataFrame(rows).set_index("canonical_id")
    # Track record: mean w4 of the org's earlier launches whose week 4 had already been observed.
    end4 = p["launch"] + pd.Timedelta(days=WEEKS["w4"][1])
    p["org_track_record"] = [
        p.loc[(p["org"] == o) & (end4 < t0), "w4"].mean() for o, t0 in zip(p["org"], p["launch"])
    ]
    f = feats.reindex(p.index)
    for c in ("log_price", "open_weight", "reasoning", "log_context"):
        p[c] = f[c]
    return p


def _model():
    return make_pipeline(StandardScaler(), RidgeCV(alphas=np.logspace(-2, 3, 30)))


def _impute(X: pd.DataFrame, ref: pd.DataFrame) -> pd.DataFrame:
    return X.fillna(ref.median(numeric_only=True))


def fit(panel: pd.DataFrame, test_frac: float = 0.25) -> dict | None:
    if panel.empty or panel["w4"].notna().sum() < 25:
        return None
    out = {}
    for target in WEEKS:
        d = panel.dropna(subset=[target]).sort_values("launch")
        if len(d) < 25:
            continue
        n_test = max(5, int(len(d) * test_frac))
        tr, te = d.iloc[:-n_test], d.iloc[-n_test:]
        Xtr = _impute(tr[FEATURES], tr[FEATURES])
        m = _model().fit(Xtr, tr[target])
        pred = m.predict(_impute(te[FEATURES], tr[FEATURES]))
        org_mean = tr.groupby("org")[target].mean()
        base_org = te["org"].map(org_mean).fillna(tr[target].mean())
        resid = te[target] - pred
        mae = lambda e: float(np.mean(np.abs(e)))
        final = _model().fit(_impute(d[FEATURES], d[FEATURES]), d[target])
        out[target] = {
            "model": final, "fill": d[FEATURES].median(numeric_only=True),
            "n_train": len(tr), "n_test": len(te),
            "mae_model": mae(resid), "mae_org_prior": mae(te[target] - base_org),
            "mae_global_mean": mae(te[target] - tr[target].mean()),
            "q05": float(np.quantile(resid, 0.05)), "q95": float(np.quantile(resid, 0.95)),
            "coef": dict(zip(FEATURES, final[-1].coef_.round(3))),
        }
    return out or None


def predict(fitted: dict, X: pd.DataFrame, target: str = "w4") -> pd.DataFrame:
    f = fitted[target]
    p = f["model"].predict(X[FEATURES].fillna(f["fill"]))
    return pd.DataFrame({"log_share": p, "share": np.exp(p), "share_lo90": np.exp(p + f["q05"]),
                         "share_hi90": np.exp(p + f["q95"])}, index=X.index)
