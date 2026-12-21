import numpy as np
import pandas as pd
import pytest

from pipeline import impact
from pipeline.detect import price_changes


def _series(effect_log: float, seed: int = 0, days: int = 400, event_day: int = 250, noise: float = 0.05):
    rng = np.random.default_rng(seed)
    idx = pd.date_range("2025-01-01", periods=days, freq="D")
    t = np.arange(days)
    y = -3.0 + 0.002 * t + rng.normal(0, noise, days)       # gentle upward trend in log share
    y[event_day:] += effect_log
    return pd.Series(y, index=idx), idx[event_day]


def test_recovers_known_drop():
    s, t0 = _series(np.log(0.7))                           # usage falls 30 % at the event
    short, long_, n_pre = impact.abnormal(s, t0)
    assert n_pre == 49
    assert short == pytest.approx(np.log(0.7), abs=0.06)
    assert long_ == pytest.approx(np.log(0.7), abs=0.06)


def test_placebo_p_value_separates_signal_from_noise():
    rng = np.random.default_rng(1)
    s, t0 = _series(np.log(0.7))
    null = impact.placebo(s, [t0], impact.DAILY, rng)
    short, _, _ = impact.abnormal(s, t0)
    assert len(null) > 50
    assert impact._p_value(short, null[:, 0]) < 0.05

    flat, t1 = _series(0.0, seed=3)
    short0, _, _ = impact.abnormal(flat, t1)
    null0 = impact.placebo(flat, [t1], impact.DAILY, rng)
    assert impact._p_value(short0, null0[:, 0]) > 0.05


def test_trend_is_not_mistaken_for_effect():
    s, t0 = _series(0.0, noise=0.0)                        # pure trend, no event
    short, long_, _ = impact.abnormal(s, t0)
    assert abs(short) < 1e-9 and abs(long_) < 1e-9


def test_insufficient_pre_data_returns_nan():
    s, t0 = _series(-0.5)
    short, long_, n_pre = impact.abnormal(s[s.index > t0 - pd.Timedelta(days=10)], t0)
    assert np.isnan(short) and np.isnan(long_) and n_pre < impact.DAILY.min_pre


def test_price_change_detection():
    cat = pd.DataFrame({
        "snapshot_date": ["2026-12-01", "2026-12-08", "2026-12-15"],
        "or_id": ["g/m"] * 3, "canonical_id": ["google/m"] * 3, "or_variant": [None] * 3,
        "price_in_per_mtok": [2.0, 4.0, 4.01], "price_out_per_mtok": [10.0, 20.0, 20.0],
    })
    d = price_changes(cat)
    assert set(d["field"]) == {"price_in_per_mtok", "price_out_per_mtok"}
    assert (d["date"] == "2026-12-08").all() and (d["type"] == "price_increase").all()
    assert d["rel_change"].round(2).tolist() == [1.0, 1.0]     # the 0.5 % move is ignored
