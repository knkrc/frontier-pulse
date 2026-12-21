"""`python -m pipeline events`: validate the log, detect data events, run the event study, report."""
from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd

from . import detect, events, impact
from .paths import DOCS, EXPORTS, PROCESSED
from .quality import _md


def run() -> pd.DataFrame:
    models = pd.read_parquet(PROCESSED / "models.parquet")
    ev = events.load(set(models["canonical_id"]))
    catalog = pd.read_parquet(PROCESSED / "catalog.parquet")
    usage = pd.read_parquet(PROCESSED / "usage_daily.parquet")
    arena = pd.read_parquet(PROCESSED / "arena_ratings.parquet")

    detected = detect.detect(catalog)
    impacts = impact.run(ev, usage, arena, models)
    detected.to_parquet(PROCESSED / "detected_events.parquet", index=False)
    impacts.to_parquet(PROCESSED / "event_impacts.parquet", index=False)

    _export(ev, impacts)
    _report(ev, detected, impacts, usage_available=not usage.empty)
    return impacts


def _export(ev: pd.DataFrame, impacts: pd.DataFrame) -> None:
    payload = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "events": json.loads(ev.drop(columns=["file"]).to_json(orient="records")),
        "impacts": json.loads(impacts.to_json(orient="records")),
    }
    (EXPORTS / "events.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")


def _report(ev, detected, impacts, usage_available: bool) -> None:
    sig = lambda p: "" if pd.isna(p) else ("**" if p < 0.05 else "") + f"{p:.2f}" + ("**" if p < 0.05 else "")
    lines = [
        "# Event Log & Impact Analysis", "",
        (f"_Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `python -m pipeline events`. Do not edit by hand. "
        "The log itself lives in [`events/`](../events/), where the schema and editorial rules are._"), "",
        "## Method", "",
        ("For each event, the outcome series of each affected model (or the org's total for org-wide "
        "events) is compared with its own trend fitted over days −56 to −8 before the event. The "
        "**abnormal change** is the mean gap between the actual values and that trend over days 0 to 6 "
        "(*short*) and days 7 to 27 (*long*). Significance comes from **placebo dates**: the same "
        "statistic is computed at a few hundred non-event dates of the same series, and *p* is the "
        "share of placebos at least as extreme. Results with a same-org model launch or another "
        "event in the window are flagged. These are associations, not proven causal effects."), "",
        ("Outcomes: **usage** = daily share of all OpenRouter tokens (log scale, so the change reads "
        "as %). **arena** = text-arena rating, tested only for `quality_regression` events."), "",
    ]
    if not usage_available:
        lines += [("> ⚠️ **Usage data not loaded yet** (no `OPENROUTER_API_KEY`). Only arena-rating "
                  "outcomes are estimated below. Add the key and re-run `python -m pipeline all` "
                  "then `python -m pipeline events`."), ""]

    lines += ["## Summary", ""]
    s = ev.groupby("type").agg(events=("id", "size"), orgs=("org", "nunique"),
                               mean_severity=("severity", "mean")).reset_index()
    lines += [_md(s, floatfmt="{:.1f}"), "",
              (f"{len(ev)} curated events · {ev['org'].nunique()} companies · "
              f"{ev['date'].min()} → {ev['date'].max()}"), ""]

    lines += ["## Estimated impacts", ""]
    ok = impacts[impacts["status"] == "ok"].copy() if "status" in impacts else impacts.iloc[0:0]
    if ok.empty:
        lines += ["_No estimable impacts yet._", ""]
    else:
        ok = ok.merge(ev[["id", "date", "title"]], left_on="event_id", right_on="id")
        def fmt(r, k):
            if r["outcome"] == "usage_log_share":
                v = r[f"pct_{k}"]
                return "" if pd.isna(v) else f"{v:+.0%}"
            v = r[f"effect_{k}"]
            return "" if pd.isna(v) else f"{v:+.1f} Elo"
        ok["short"] = ok.apply(lambda r: fmt(r, "short"), axis=1)
        ok["long"] = ok.apply(lambda r: fmt(r, "long"), axis=1)
        ok["p (short)"] = ok["p_short"].map(sig)
        ok["p (long)"] = ok["p_long"].map(sig)
        lines += [_md(ok[["date", "event_id", "outcome", "unit", "short", "p (short)", "long",
                          "p (long)", "flags"]].sort_values("date")), ""]
    missing = impacts[impacts["status"] != "ok"] if "status" in impacts else impacts
    if len(missing):
        lines += [f"<details><summary>{len(missing)} event × unit pairs without estimable data</summary>", "",
                  _md(missing[["event_id", "outcome", "unit", "status"]]), "</details>", ""]

    lines += ["## Event log", ""]
    t = ev.assign(src=ev["sources"].map(lambda u: " ".join(f"[{i + 1}]({x})" for i, x in enumerate(u))))
    lines += [_md(t[["date", "org", "type", "severity", "confidence", "title", "src"]]
                  .rename(columns={"src": "sources"})), ""]

    lines += ["## Detected from data", "",
              ("Machine-detected from OpenRouter catalog snapshots: price moves ≥ 5% between snapshots, "
              "and announced `expiration_date`s. Price history builds up with each weekly snapshot."), ""]
    lines += [_md(detected.drop(columns=["source"]).head(50)) if len(detected) else "_None yet._\n", ""]
    (DOCS / "EVENTS.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
