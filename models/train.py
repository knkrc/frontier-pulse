"""Train every model, run the backtests, and write the app exports and the model card.

    python -m pipeline train
"""
from __future__ import annotations

import json
import re
from datetime import UTC, datetime

import numpy as np
import pandas as pd

from pipeline import impact
from pipeline.paths import DOCS, EXPORTS, PROCESSED

from . import (
    adoption,
    app_export,
    capability,
    event_effect,
    features,
    org_signals,
    trend,
    usability,
)

SNAPSHOT = re.compile(r"-(0[1-9]|1[0-2])(0[1-9]|[12]\d|3[01])$")     # "-0813": a dated snapshot

USE_CASE_EXPORT_MIN = 0.0


def _pct(s: pd.Series) -> pd.Series:
    return (100 * s.rank(pct=True)).round(1)


def run() -> dict:
    models = features.load("models")
    release = models.set_index("canonical_id")["first_seen"]
    usage = features.load("usage_daily")
    arena = features.load("arena_ratings")
    has_usage = not usage.empty
    today = pd.Timestamp(arena["date"].max())

    # 1. Capability imputation ---------------------------------------------------------------
    cap = capability.fit(features.capability_matrix(), release)
    feats = features.model_features(models)

    # 2. Adoption (needs usage) ---------------------------------------------------------------
    adopt, adopt_pred = None, None
    if has_usage:
        panel = adoption.launch_panel(usage, feats, cap["use_cases"].get("general", pd.Series(dtype=float)))
        adopt = adoption.fit(panel)
        if adopt:
            cur = usability.current_models(models)
            X = feats.reindex(cur).assign(
                capability=cap["use_cases"]["general"].reindex(cur),
                org_prior_log_share=np.nan, org_track_record=np.nan, days_since_org_launch=np.nan)
            adopt_pred = adoption.predict(adopt, X)["share"]

    # 3. Usability Index ------------------------------------------------------------------------
    ui = usability.index(cap, models, adopt_pred)

    # 4. Trends -------------------------------------------------------------------------------
    ar = impact.arena_series(arena)
    drift, _, bt = trend.evaluate(ar, ("2024-06-01", "2025-08-31"), ("2025-09-01", str((today - pd.Timedelta(days=90)).date())))
    fc = trend.forecast(ar, drift, bt, today)
    turn = trend.turnover(ar, h=90)
    outlook = trend.leader_outlook(fc, bt, turn)
    pace = trend.frontier_trend(ar)
    trend_metrics = trend.summarize(bt)
    usage_fc = None
    if has_usage:
        us = {k: np.log(v.clip(lower=1e-6)) for k, v in impact.usage_series(usage).items()}
        start = pd.to_datetime(usage["date"]).min() + pd.Timedelta(days=120)
        mid = start + (today - start) / 2
        ud, _, ubt = trend.evaluate(us, (str(start.date()), str(mid.date())), (str(mid.date()), str((today - pd.Timedelta(days=90)).date())))
        usage_fc = trend.forecast(us, ud, ubt, pd.to_datetime(usage["date"]).max())

    # 5. Event impact ----------------------------------------------------------------------------
    ev_model, subst = None, pd.DataFrame()
    imp_path = PROCESSED / "event_impacts.parquet"
    if has_usage and imp_path.exists():
        from pipeline import events as ev_mod
        evs = ev_mod.load(set(models["canonical_id"]))
        ev_model = event_effect.fit(pd.read_parquet(imp_path), evs)
        subst = event_effect.substitution(evs, usage)

    from pipeline import events as ev_mod
    evs_all = ev_mod.load(set(models["canonical_id"]))
    signals = org_signals.org_signals(evs_all, today)
    warnings = org_signals.model_warnings(evs_all, models, today)

    result = {"signals": signals, "warnings": warnings, "today": today, "cap": cap, "ui": ui, "fc": fc, "outlook": outlook, "pace": pace,
              "turn": turn, "trend_metrics": trend_metrics, "adopt": adopt, "usage_fc": usage_fc,
              "ev_model": ev_model, "subst": subst, "has_usage": has_usage, "models": models}
    _export(result)
    app_export.write(ar, [str(i) for i in ui.index])
    _model_card(result)
    return result


def _export(r: dict) -> None:
    ui, cap, models = r["ui"], r["cap"], r["models"].set_index("canonical_id")
    ids = ui.index
    uc = cap["use_cases"].reindex(ids)
    uc_pct = uc.apply(_pct)
    obs = cap["observed_mask"].reindex(ids).fillna(False).astype(bool)
    coverage = pd.DataFrame({
        k: obs[[c for c in cols if c in obs.columns]].mean(axis=1)
        for k, cols in capability.USE_CASES.items() if any(c in obs.columns for c in cols)})
    fc = r["fc"].set_index(["unit", "h"])
    idset = set(ids)
    rows = []
    for cid in ids:
        m = models.loc[cid]
        row = ui.loc[cid]
        f = {f"d{h}": [round(fc.loc[(cid, h), c], 1) for c in ("forecast", "lo90", "hi90")]
             for h in trend.HORIZONS if (cid, h) in fc.index}
        rows.append({
            "id": cid, "name": m["name"], "org": m["org"],
            "usability": round(float(row["usability_index"]), 1),
            "usability_range": [round(float(row["usability_lo"]), 1), round(float(row["usability_hi"]), 1)],
            "status": row["status"],
            "preference": round(float(row["preference"]), 3),
            "arena_rating": round(float(row["arena_rating"]), 1), "arena_observed": bool(row["arena_observed"]),
            "arena_source": row["arena_source"], "arena_se": round(float(row["arena_se"]), 1),
            "usage_share_28d": None if pd.isna(row["usage_share_28d"]) else float(row["usage_share_28d"]),
            "use_cases": {k: (None if pd.isna(v) else float(v)) for k, v in uc_pct.loc[cid].items()},
            "price_in": _num(m["price_in_per_mtok"]), "price_out": _num(m["price_out_per_mtok"]),
            "context": _num(m["context_length"]), "open_weight": bool(m["is_open_weight"]) if pd.notna(m["is_open_weight"]) else None,
            "reasoning": bool(isinstance(m["reasoning_efforts"], str) and len(m["reasoning_efforts"]) > 0),
            "tools": bool(m["supports_tools"]) if pd.notna(m["supports_tools"]) else None,
            "vision": "image" in str(m["input_modalities"]),
            "use_case_coverage": {k: round(float(v), 2) for k, v in coverage.loc[cid].items()},
            "snapshot_of": _snapshot_of(cid, idset),
            "warnings": r["warnings"].get(cid, []),
            "first_seen": m["first_seen"], "rating_forecast": f,
        })
    payload = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "as_of": str(r["today"].date()),
        "usage_available": r["has_usage"],
        "models": rows,
        "org_signals": r["signals"],
        "frontier": {**r["pace"], "turnover_90d": r["turn"],
                     "leader_outlook_90d": [{"who": k, "p": round(float(v.p), 3), "kind": v.kind}
                                            for k, v in r["outlook"].head(12).iterrows()]},
        "event_model": (r["ev_model"].reset_index().to_dict(orient="records")
                        if r["ev_model"] is not None else {"status": "insufficient data: needs usage"}),
        "attribution": [
            "Usage: OpenRouter (openrouter.ai/rankings), CC BY 4.0",
            "Preference: LMArena leaderboard dataset, CC BY 4.0",
            "Benchmarks: Epoch AI, CC BY 4.0",
        ],
    }
    (EXPORTS / "predictions.json").write_text(json.dumps(payload, indent=1, default=_json), encoding="utf-8")


def _snapshot_of(cid: str, ids: set[str]) -> str | None:
    if not SNAPSHOT.search(cid):
        return None
    base = SNAPSHOT.sub("", cid)
    return base if base in ids else None


def _num(v):
    return None if pd.isna(v) else float(v)


def _json(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    return str(o)


def _model_card(r: dict) -> None:
    from pipeline.quality import _md
    cap, ui = r["cap"], r["ui"]
    nm = cap["new_model_test"]
    cv = cap["cv"]
    best = cv[cv["method"] == "als"].sort_values("mean").iloc[0]
    base = cv[cv["method"] != "als"].set_index("method")["mean"]
    L = ["# Model Card", "",
         f"_Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `python -m pipeline train` (data as of {r['today'].date()}). Do not edit by hand._", "",
         ("Frontier Pulse trains five models. Each is checked against simple baselines on data it did not see. "
         "Where a model needs OpenRouter usage data that is not loaded yet, this card says so instead of reporting numbers."), ""]
    if not r["has_usage"]:
        L += [("> ⚠️ **Usage data not loaded** (no `OPENROUTER_API_KEY`). The adoption and event-impact models "
              "are untrained, and the Usability Index uses human preference only (marked *provisional*). "
              "Both models are verified on synthetic data in `tests/test_models.py`."), ""]

    L += ["## 1. Capability imputation", "",
          (f"Low-rank matrix completion (ALS with a per-model bias) over {cap['z_observed'].shape[0]} models × "
          f"{cap['z_observed'].shape[1]} tasks ({cap['n_observed']:,} observed scores, {cap['density']:.0%} dense). "
          "Benchmarks are rescaled between their random baseline and ceiling, then logit-transformed. Arena ratings are used as they are. "
          "Each column is z-scored."), "",
          "| Evaluation | Model | Row mean | Column mean |", "|---|---|---|---|",
          f"| 5-fold CV over observed scores (RMSE, z units) | **{best['mean']:.3f}** (rank {int(best['k'])}, λ={best['lam']}) | {base['row_mean']:.3f} | {base['column_mean']:.3f} |",
          f"| New-model test: {nm.get('n_models')} recent models reveal 3 scores, predict the other {nm.get('n_predictions')} | **{nm.get('rmse_model', float('nan')):.3f}** (Spearman {nm.get('spearman', float('nan')):.2f}) | {nm.get('rmse_row_mean', float('nan')):.3f} | {nm.get('rmse_column_mean', float('nan')):.3f} |",
          "", "Use-case scores (coding, math, writing…) average a model's observed or imputed z-scores over the tasks listed in `models/capability.py`.", ""]
    ab = cap.get("arena_from_benchmarks", {})
    if ab:
        sd = cap["sd"]["arena:overall"]
        L += [(f"**Arena rating from benchmarks alone** (a model not on Arena yet; {ab['n']} models, 5-fold): "
              f"RMSE **{ab['rmse'] * sd:.0f} Elo**, bias {ab['bias'] * sd:+.0f} Elo, Spearman {ab['spearman']:.2f}. "
              "This is the uncertainty the app shows for such models."), ""]
    worst = cap["col_rmse"].sort_values(ascending=False).head(5)
    L += ["Least predictable tasks (held-out RMSE): " + ", ".join(f"`{k}` {v:.2f}" for k, v in worst.items()), ""]

    L += ["## 2. Usability Index", "",
          ("0–100. The mean of **adoption** (percentile of 28-day OpenRouter token share) and **preference** "
          "(expected Arena win rate against the median current model). The range reflects imputation error when the Arena rating is predicted."), "",
          _md(ui["status"].value_counts().rename_axis("status").reset_index(name="models")), "",
          "Top 10 today (Arena rating observed):", "",
          _md(ui[ui["arena_observed"]].head(10).rename_axis("model").reset_index()[["model", "usability_index", "usability_lo", "usability_hi", "arena_rating"]],
              floatfmt="{:.1f}"), "",
          "Highest predicted, not yet rated on Arena (wide ranges, shown separately in the app):", "",
          _md(ui[~ui["arena_observed"]].head(5).rename_axis("model").reset_index()[["model", "usability_index", "usability_lo", "usability_hi", "arena_source"]],
              floatfmt="{:.1f}"), ""]

    tm = r["trend_metrics"]
    piv = tm.pivot(index="h", columns="method", values="mae").round(2)
    L += ["## 3. Trend forecast", "",
          ("Arena rating 30/60/90 days ahead. The drift is learned on 2024-06 → 2025-08 forecast origins, and the table is scored on later origins. "
          "Intervals are empirical (split-conformal) per horizon and model-age bucket."), "",
          _md(piv.reset_index(), floatfmt="{:.2f}"), "",
          "_MAE in Elo points. The damped linear trend extrapolates vote noise and is not used._", "",
          ("Individual ratings barely move. What changes the leaderboard is **new releases**: "
          f"in {r['turn']['n_origins']} historical origins, the #1 model 90 days later was a model not yet released "
          f"**{r['turn']['p_new_leader']:.0%}** of the time. The frontier advances about **{r['pace']['elo_per_month']:.1f} Elo/month**."), "",
          "Who is #1 in 90 days:", "",
          _md(r["outlook"].head(10).rename_axis("who").reset_index(), floatfmt="{:.3f}"), ""]

    L += ["## 4. Adoption forecast (new models)", ""]
    if r["adopt"]:
        L += ["| Target | n train / test | MAE model | MAE org prior | MAE global mean |", "|---|---|---|---|---|"]
        for k, v in r["adopt"].items():
            L.append(f"| {k} | {v['n_train']} / {v['n_test']} | **{v['mae_model']:.2f}** | {v['mae_org_prior']:.2f} | {v['mae_global_mean']:.2f} |")
        L.append("")
    else:
        L += ["_Not trained: needs OpenRouter usage data._", ""]

    L += ["## 5. Event impact", ""]
    if r["ev_model"] is not None:
        L += [_md(r["ev_model"].reset_index(), floatfmt="{:.3f}"), ""]
    else:
        L += [("_Not trained: needs OpenRouter usage data. Method: random-effects pooling of event-study effects per event type, "
              "with empirical-Bayes shrinkage toward the direction-group mean._"), ""]

    L += ["## Limitations", "",
          "- OpenRouter usage reflects developers routing through OpenRouter, not ChatGPT/Claude.ai/Gemini app users or direct API customers.",
          "- Arena ratings measure preference on Arena prompts, which are not representative of every workload.",
          "- Event effects are associations around dated events, flagged for confounders. They are not proven causal effects.",
          "- Imputed capability scores are estimates. The app always marks observed vs predicted values.", ""]
    (DOCS / "MODEL_CARD.md").write_text("\n".join(L) + "\n", encoding="utf-8")
