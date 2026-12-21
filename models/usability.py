"""Usability Index: how usable a model is today, from real adoption and human preference.

    UI = 100 × mean of the available components, each scaled 0–1:
      • adoption:   percentile of log OpenRouter token share over the last 28 days, among current models
      • preference: expected win rate against the median current model in Arena (text, overall),
                    from the Elo gap: 1 / (1 + 10^((R_median − R) / 400))

With no adoption history (a brand-new model or no API key), the adoption model's prediction fills
the slot when it is trained. Otherwise the index uses preference alone and is marked "provisional".
For a model with no Arena rating, preference is imputed by the capability model, and the
imputation error is carried into the uncertainty band.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

WEIGHTS = {"adoption": 0.5, "preference": 0.5}


def current_models(models: pd.DataFrame, today: pd.Timestamp | None = None) -> pd.Index:
    """Models a user could pick today: on OpenRouter and not past their retirement date."""
    today = today or pd.Timestamp.now().normalize()
    exp = pd.to_datetime(models["expiration_date"], errors="coerce")
    ok = models["on_openrouter"].fillna(False).astype(bool) & ~(exp < today)
    return pd.Index(models.loc[ok, "canonical_id"])


def preference(cap: dict, ids: pd.Index) -> pd.DataFrame:
    col = "arena:overall"
    z = cap["z_filled"].reindex(ids)[col]
    observed = cap["observed_mask"].reindex(ids)[col].fillna(False).astype(bool)
    rating = z * cap["sd"][col] + cap["mean"][col]
    # Imputation error: small when the model has other Arena categories, large (~75 Elo) when only
    # benchmarks are known. Both are measured out of sample in the capability model.
    # Only *text*-arena categories pin down the text-overall rating; webdev/vision alone do not.
    other = {"arena:webdev", "arena:vision", "arena:search", "arena:document"}
    arena_cols = [c for c in cap["observed_mask"].columns if c.startswith("arena:") and c not in other]
    any_arena = cap["observed_mask"].reindex(ids)[arena_cols].fillna(False).astype(bool).any(axis=1)
    se_arena = cap["col_rmse"].get(col, np.nan) * cap["sd"][col]
    se_bench = cap.get("arena_from_benchmarks", {}).get("rmse", np.nan) * cap["sd"][col]
    se = np.where(observed, 0.0, np.where(any_arena, se_arena, se_bench))
    ref = rating[observed].median() if observed.any() else rating.median()
    win = 1 / (1 + 10 ** ((ref - rating) / 400))
    lo = 1 / (1 + 10 ** ((ref - (rating - 1.64 * se)) / 400))
    hi = 1 / (1 + 10 ** ((ref - (rating + 1.64 * se)) / 400))
    source = np.where(observed, "observed", np.where(any_arena, "imputed (other Arena text categories)",
                                                     "imputed (benchmarks only)"))
    return pd.DataFrame({"arena_rating": rating, "arena_observed": observed, "arena_source": source,
                         "arena_se": se, "preference": win, "preference_lo": lo, "preference_hi": hi},
                        index=ids)


def adoption(models: pd.DataFrame, ids: pd.Index, predicted: pd.Series | None = None) -> pd.DataFrame:
    share = pd.to_numeric(models.set_index("canonical_id")["usage_share_28d"], errors="coerce").reindex(ids)
    observed = share.notna() & (share > 0)
    if predicted is not None:
        share = share.where(observed, predicted.reindex(ids))
    logs = np.log(share.where(share > 0))
    pct = logs.rank(pct=True)
    return pd.DataFrame({"usage_share_28d": share, "usage_observed": observed, "adoption": pct}, index=ids)


def index(cap: dict, models: pd.DataFrame, adoption_pred: pd.Series | None = None) -> pd.DataFrame:
    ids = current_models(models).intersection(cap["z_filled"].index)
    p = preference(cap, ids)
    a = adoption(models, ids, adoption_pred)
    out = p.join(a)
    comps = pd.DataFrame({k: out[k] for k in WEIGHTS})
    w = pd.Series(WEIGHTS)
    avail = comps.notna()
    out["usability_index"] = 100 * (comps.fillna(0) * w).sum(axis=1) / (avail * w).sum(axis=1)
    lo = pd.DataFrame({"adoption": out["adoption"], "preference": out["preference_lo"]})
    hi = pd.DataFrame({"adoption": out["adoption"], "preference": out["preference_hi"]})
    out["usability_lo"] = 100 * (lo.fillna(0) * w).sum(axis=1) / (avail * w).sum(axis=1)
    out["usability_hi"] = 100 * (hi.fillna(0) * w).sum(axis=1) / (avail * w).sum(axis=1)
    out["status"] = np.select(
        [avail.all(axis=1) & out["usage_observed"] & out["arena_observed"], avail.all(axis=1)],
        ["measured", "partly predicted"], default="provisional (preference only)")
    return out.sort_values("usability_index", ascending=False)
