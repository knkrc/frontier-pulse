"""Synthetic-data checks: every model must recover structure that we planted on purpose."""
import numpy as np
import pandas as pd
import pytest

from models import adoption, capability, event_effect, trend
from pipeline import impact

DAYS = pd.date_range("2025-01-01", "2026-09-30")


def _usage(seed=0, events=()):
    """Six orgs launch a model every ~45 days. Log share = org level + 0.8·capability + noise."""
    rng = np.random.default_rng(seed)
    orgs = {f"org{i}": lvl for i, lvl in enumerate([-2.5, -3.0, -3.5, -4.0, -4.5, -5.0])}
    rows, models = [], []
    for org, lvl in orgs.items():
        for k, t0 in enumerate(pd.date_range("2025-01-20", "2026-06-01", freq="45D")):
            t0 = t0 + pd.Timedelta(days=int(rng.integers(0, 20)))
            cid, cap = f"{org}/m{k}", rng.normal()
            models.append({"canonical_id": cid, "first_seen": t0.date().isoformat(), "capability": cap})
            age = (DAYS - t0).days.to_numpy()
            alive = age >= 0
            y = lvl + 0.8 * cap - 0.004 * np.clip(age, 0, None) + rng.normal(0, 0.08, len(DAYS))
            for e in events:
                if cid in e["models"]:
                    y = y + np.where((DAYS - pd.Timestamp(e["date"])).days >= 0, e["effect"], 0)
            rows += [(d.date().isoformat(), cid, np.exp(v)) for d, v, a in zip(DAYS, y, alive) if a]
    u = pd.DataFrame(rows, columns=["date", "canonical_id", "share"])
    return u, pd.DataFrame(models)


def test_adoption_beats_baselines_on_planted_signal():
    u, m = _usage()
    cap = m.set_index("canonical_id")["capability"]
    feats = pd.DataFrame(index=cap.index, data={"log_price": 0.0, "open_weight": 0.0,
                                                "reasoning": 0.0, "log_context": 17.0})
    panel = adoption.launch_panel(u, feats, cap)
    fit = adoption.fit(panel)
    assert fit is not None
    w4 = fit["w4"]
    assert w4["mae_model"] < w4["mae_org_prior"] < w4["mae_global_mean"]
    assert w4["coef"]["capability"] > 0 and w4["coef"]["org_track_record"] > 0


def test_event_model_recovers_planted_effects():
    rng = np.random.default_rng(3)
    _, m = _usage()
    picks = rng.choice(m[m["first_seen"] < "2025-12-01"]["canonical_id"], 10, replace=False)
    planted = []
    for i, cid in enumerate(picks):
        t0 = pd.Timestamp(m.set_index("canonical_id").loc[cid, "first_seen"]) + pd.Timedelta(days=120)
        typ, eff = ("price_increase", -0.35) if i < 6 else ("price_decrease", 0.25)
        planted.append({"id": f"e{i}", "date": t0.date().isoformat(), "started": None, "announced": None,
                        "org": cid.split("/")[0], "type": typ, "models": [cid], "surface": ["api"],
                        "severity": 2, "direction": -1 if eff < 0 else 1, "effect": eff})
    u, m = _usage(events=planted)
    ev = pd.DataFrame(planted).drop(columns="effect")
    arena = pd.DataFrame(columns=["arena", "category", "vote_count", "date", "canonical_id", "rating"])
    imp = impact.run(ev, u, arena, m)
    model = event_effect.fit(imp, ev)
    assert model.loc["price_increase", "pooled"] == pytest.approx(-0.35, abs=0.1)
    s = event_effect.scenario(model, "price_increase", severity=2)
    assert s["status"] == "ok" and s["pct_lo90"] < s["pct_change"] < s["pct_hi90"] < 0.05


def test_dersimonian_laird_detects_heterogeneity():
    y = np.array([-0.1, -0.5, -0.9, -0.3, -0.7])
    mu, _se, tau2 = event_effect.dersimonian_laird(y, np.full(5, 0.05))
    assert mu == pytest.approx(y.mean(), abs=0.05) and tau2 > 0.05
    _, _, tau0 = event_effect.dersimonian_laird(np.array([-0.3, -0.31, -0.29]), np.full(3, 0.05))
    assert tau0 == 0


def test_capability_completion_recovers_low_rank_matrix():
    rng = np.random.default_rng(0)
    U, V = rng.normal(size=(120, 2)), rng.normal(size=(25, 2))
    Z = U @ V.T + rng.normal(0, 0.1, (120, 25))
    mask = rng.random(Z.shape) < 0.35
    Uh, Vh = capability.als(np.where(mask, Z, 0), mask, k=2, lam=0.5)
    err = np.sqrt(np.mean(((Uh @ Vh.T) - Z)[~mask] ** 2))
    assert err < 0.35 * Z[~mask].std()


def test_trend_frontier_turnover():
    idx = pd.date_range("2025-01-01", periods=300, freq="7D")
    a = pd.Series(1400.0, index=idx)
    b = pd.Series(1450.0, index=idx[150:])                    # new leader appears mid-way
    t = trend.turnover({"x/a": a, "x/b": b}, h=90, since="2025-01-01")
    assert 0 < t["p_new_leader"] < 0.2
    assert trend.frontier({"x/a": a, "x/b": b})["leader"].iloc[-1] == "x/b"
