"""Load and validate the curated event log in events/*.yaml (schema: events/README.md)."""
from __future__ import annotations

import re
from datetime import date

import pandas as pd
import yaml

from .paths import ROOT

EVENTS_DIR = ROOT / "events"

TYPES = {
    "price_increase": -1, "price_decrease": +1, "rate_limit_cut": -1, "rate_limit_increase": +1,
    "deprecation": -1, "quality_regression": -1, "outage": -1, "policy_change": -1,
    "access_restriction": -1, "safety_incident": -1, "corporate_controversy": -1,
    "open_weight_release": +1,
}
SURFACES = {"api", "subscription", "consumer_app", "open_weights"}
CONFIDENCE = {"confirmed", "reported", "alleged"}
REQUIRED = ["id", "date", "org", "type", "models", "surface", "severity", "confidence", "title",
            "summary", "sources"]
_ID = re.compile(r"^\d{4}-\d{2}-[a-z0-9]+(?:-[a-z0-9.]+)+$")


class EventError(ValueError):
    pass


def _as_date(v, field: str, eid: str) -> date:
    if isinstance(v, date):
        return v
    try:
        return date.fromisoformat(str(v))
    except ValueError as e:
        raise EventError(f"{eid}: `{field}` is not an ISO date: {v!r}") from e


def validate(ev: dict, known_models: set[str] | None = None) -> list[str]:
    """Return a list of problems (empty = valid). Unknown model IDs are reported, not fatal."""
    eid = ev.get("id", "<no id>")
    errs = [f"{eid}: missing `{k}`" for k in REQUIRED if k not in ev]
    if errs:
        return errs
    if not _ID.match(eid):
        errs.append(f"{eid}: id must look like YYYY-MM-org-slug")
    try:
        d = _as_date(ev["date"], "date", eid)
        if not str(eid).startswith(f"{d:%Y-%m}"):
            errs.append(f"{eid}: id prefix does not match date {d}")
        if "announced" in ev and _as_date(ev["announced"], "announced", eid) > d:
            errs.append(f"{eid}: announced after effective date")
        if "started" in ev and _as_date(ev["started"], "started", eid) > d:
            errs.append(f"{eid}: started after date")
        if "ended" in ev and "started" in ev and _as_date(ev["ended"], "ended", eid) < _as_date(ev["started"], "started", eid):
            errs.append(f"{eid}: ended before started")
    except EventError as e:
        errs.append(str(e))
    if ev["type"] not in TYPES:
        errs.append(f"{eid}: unknown type {ev['type']!r}")
    if not set(ev["surface"]) <= SURFACES or not ev["surface"]:
        errs.append(f"{eid}: surface must be a non-empty subset of {sorted(SURFACES)}")
    if ev["severity"] not in (1, 2, 3):
        errs.append(f"{eid}: severity must be 1, 2 or 3")
    if ev["confidence"] not in CONFIDENCE:
        errs.append(f"{eid}: confidence must be one of {sorted(CONFIDENCE)}")
    if not ev["sources"] or not all(str(s.get("url", "")).startswith("https://") for s in ev["sources"]):
        errs.append(f"{eid}: needs ≥ 1 source with an https URL")
    for m in ev["models"] or []:
        if not m.startswith(f"{ev['org']}/"):
            errs.append(f"{eid}: model {m} does not belong to org {ev['org']}")
        elif known_models is not None and m not in known_models:
            errs.append(f"{eid}: WARNING unknown model id {m}")
    return errs


def load(known_models: set[str] | None = None, strict: bool = True) -> pd.DataFrame:
    rows, problems, seen = [], [], set()
    for f in sorted(EVENTS_DIR.glob("*.yaml")):
        for ev in yaml.safe_load(f.read_text(encoding="utf-8")) or []:
            errs = validate(ev, known_models)
            if ev.get("id") in seen:
                errs.append(f"{ev['id']}: duplicate id")
            seen.add(ev.get("id"))
            problems += [f"{f.name}: {e}" for e in errs]
            if any("WARNING" not in e for e in errs):
                continue
            rows.append({
                "id": ev["id"], "date": _as_date(ev["date"], "date", ev["id"]).isoformat(),
                "announced": str(ev.get("announced")) if ev.get("announced") else None,
                "started": str(ev.get("started")) if ev.get("started") else None,
                "ended": str(ev.get("ended")) if ev.get("ended") else None,
                "org": ev["org"], "type": ev["type"], "direction": TYPES[ev["type"]],
                "models": list(ev["models"] or []), "surface": list(ev["surface"]),
                "severity": ev["severity"], "confidence": ev["confidence"], "title": ev["title"],
                "summary": " ".join(str(ev["summary"]).split()),
                "sources": [s["url"] for s in ev["sources"]], "file": f.name,
            })
    fatal = [p for p in problems if "WARNING" not in p]
    if strict and fatal:
        raise EventError("Invalid events:\n  " + "\n  ".join(fatal))
    df = pd.DataFrame(rows)
    df.attrs["problems"] = problems
    return df.sort_values("date").reset_index(drop=True) if len(df) else df
