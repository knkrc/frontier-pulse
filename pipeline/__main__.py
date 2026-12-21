"""Command line: python -m pipeline {fetch|build|report|events|train|all|check-events} [--strict]

    fetch    download every source (OpenRouter usage is skipped if OPENROUTER_API_KEY is unset)
    build    rebuild data/processed/*.parquet and data/exports/*.json
    report   write docs/DATA_QUALITY.md (with --strict, exit 1 if any check fails)
    events   validate events/*.yaml, detect data events, run the event study → docs/EVENTS.md
    train    fit all prediction models, backtest → data/exports/predictions.json, docs/MODEL_CARD.md
    all      fetch → build → report → events → train
    check-events   validate events/*.yaml only: offline, no downloads (for contributors and CI)
"""
from __future__ import annotations

import argparse
import sys
import time

from dotenv import load_dotenv

from .paths import ROOT, ensure_dirs


def _step(label: str, fn):
    t = time.perf_counter()
    print(f"→ {label} …", flush=True)
    out = fn()
    print(f"  done in {time.perf_counter() - t:.1f}s", flush=True)
    return out


def fetch() -> None:
    from .sources import epoch, lmarena, openrouter

    _step("OpenRouter catalog", openrouter.fetch_models)
    try:
        _step("OpenRouter daily usage", openrouter.fetch_rankings_daily)
    except openrouter.MissingKey as e:
        print(f"  ! skipped: {e}")
    _step("LMArena leaderboards", lmarena.fetch)
    _step("Epoch AI benchmarks + models", epoch.fetch)


def check_events() -> int:
    """Validate the event log without any data. Unknown model ids are warnings, not failures."""
    import json

    from . import events
    from .paths import EXPORTS

    known = None
    if (EXPORTS / "models.json").exists():
        data = json.loads((EXPORTS / "models.json").read_text(encoding="utf-8"))
        known = {m["canonical_id"] for m in data["models"]}
    try:
        df = events.load(known_models=known, strict=True)
    except events.EventError as e:
        print(f"✗ {e}")
        return 1
    for w in df.attrs.get("problems", []):
        print(f"  ! {w}")
    print(f"✓ {len(df)} events valid")
    return 0


def main(argv: list[str] | None = None) -> int:
    # Windows consoles default to a legacy code page (e.g. cp1254). Print UTF-8 whatever the console.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    load_dotenv(ROOT / ".env")
    ensure_dirs()
    p = argparse.ArgumentParser(prog="python -m pipeline", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", choices=["fetch", "build", "report", "events", "train", "all", "check-events"])
    p.add_argument("--strict", action="store_true", help="fail if any quality check fails")
    args = p.parse_args(argv)

    if args.command == "check-events":
        return check_events()

    if args.command in ("fetch", "all"):
        fetch()
    if args.command in ("build", "all"):
        from .build import build
        _step("build tables", build)
    if args.command in ("report", "all"):
        from .quality import report
        _, passed = _step("quality report → docs/DATA_QUALITY.md", report)
        print("  all checks passed" if passed else "  ! some checks FAILED (see docs/DATA_QUALITY.md)")
        if args.strict and not passed:
            return 1
    if args.command in ("events", "all"):
        from .events_report import run
        imp = _step("event log + impact study → docs/EVENTS.md", run)
        ok = int((imp["status"] == "ok").sum()) if "status" in imp else 0
        print(f"  {ok} estimated impacts, {len(imp) - ok} without data")
    if args.command in ("train", "all"):
        from models.train import run as train
        r = _step("train models → data/exports/predictions.json, docs/MODEL_CARD.md", train)
        print(f"  {len(r['ui'])} current models scored; usage data {'loaded' if r['has_usage'] else 'MISSING'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
