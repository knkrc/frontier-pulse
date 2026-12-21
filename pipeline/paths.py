"""Filesystem layout. Everything is relative to the repository root."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
RAW = DATA / "raw"                # re-fetchable downloads (git-ignored)
PROCESSED = DATA / "processed"    # tidy Parquet tables (git-ignored, rebuilt by `build`)
SNAPSHOTS = DATA / "snapshots"    # history that sources do not keep for us (committed)
REGISTRY = DATA / "registry"      # hand-curated model aliases (committed)
EXPORTS = DATA / "exports"        # compact JSON for the web app (committed)
DOCS = ROOT / "docs"


def ensure_dirs() -> None:
    for p in (RAW, PROCESSED, SNAPSHOTS, REGISTRY, EXPORTS):
        p.mkdir(parents=True, exist_ok=True)
