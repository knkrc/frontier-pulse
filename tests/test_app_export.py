import pandas as pd

from models import app_export


def _s(points):
    return pd.Series({pd.Timestamp(d): v for d, v in points})


def test_weekly_carries_ratings_forward_and_drops_stale_ones():
    series = {
        "a/one": _s([("2024-01-01", 1200.0), ("2024-01-10", 1210.0)]),
        "b/two": _s([("2024-01-01", 1100.0), ("2024-03-20", 1300.0)]),
    }
    w = app_export.weekly(series, start="2024-01-01", stale_days=28)
    assert w.loc["2024-01-15", "a/one"] == 1210.0          # last value carried forward
    assert pd.isna(w.loc["2024-02-26", "a/one"])            # more than 28 days old → gap
    assert w.index[-1] == pd.Timestamp("2024-03-20")        # ends on the latest leaderboard date
    assert w.loc["2024-03-20", "b/two"] == 1300.0


def test_build_reports_frontier_leader_and_per_org_best():
    series = {
        "openai/x": _s([("2024-01-01", 1200.0), ("2024-01-15", 1250.0)]),
        "google/y": _s([("2024-01-01", 1220.0), ("2024-01-15", 1230.0)]),
    }
    out = app_export.build(series, ["openai/x", "google/y", "missing/z"])
    assert out["frontier"]["leader"][0] == "google/y"
    assert out["frontier"]["leader"][-1] == "openai/x"
    assert out["orgs"]["openai"][-1] == 1250.0
    assert set(out["models"]) == {"openai/x", "google/y"}
    assert all(len(v) == len(out["dates"]) for v in out["models"].values())
