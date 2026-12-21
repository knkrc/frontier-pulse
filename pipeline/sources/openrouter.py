"""OpenRouter: model catalog (no key) and daily usage rankings (Data API, free key, CC BY 4.0).

Docs: https://openrouter.ai/docs/cookbook/administration/data-api
Attribution: "Source: OpenRouter (openrouter.ai/rankings), as of <meta.as_of>. Licensed under CC BY 4.0."

We use only documented API endpoints. Scraping openrouter.ai pages is forbidden by its Terms.
"""
from __future__ import annotations

import json
import os
from datetime import UTC, date, datetime, timedelta

import pandas as pd

from .. import http
from ..paths import RAW, SNAPSHOTS

BASE = "https://openrouter.ai/api/v1"
RANKINGS_START = date(2025, 1, 1)   # the Data API holds no earlier data
MAX_SPAN_DAYS = 366                 # the API rejects wider windows

RAW_DIR = RAW / "openrouter"
SNAP_DIR = SNAPSHOTS / "openrouter_models"


class MissingKey(RuntimeError):
    pass


def _api_key() -> str:
    key = os.environ.get("OPENROUTER_API_KEY", "").strip()
    if not key:
        raise MissingKey(
            "OPENROUTER_API_KEY is not set. Create a free key at https://openrouter.ai/settings/keys "
            "and put it in .env (see .env.example). Usage data is skipped until then."
        )
    return key


# --------------------------------------------------------------------------- catalog

def _per_million(v) -> float | None:
    """OpenRouter prices are USD per token as strings; '-1' marks variable-price routers."""
    try:
        x = float(v)
    except (TypeError, ValueError):
        return None
    return None if x < 0 else round(x * 1_000_000, 6)


def fetch_models(today: date | None = None) -> pd.DataFrame:
    """Fetch the live catalog, keep the raw JSON, and write a compact dated snapshot (committed)."""
    today = today or datetime.now(UTC).date()
    with http.client() as c:
        payload = http.get(c, f"{BASE}/models").json()
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / "models_latest.json").write_text(json.dumps(payload), encoding="utf-8")

    df = parse_models(payload["data"], snapshot_date=today)
    SNAP_DIR.mkdir(parents=True, exist_ok=True)
    df.to_parquet(SNAP_DIR / f"{today.isoformat()}.parquet", index=False)
    return df


def parse_models(items: list[dict], snapshot_date: date) -> pd.DataFrame:
    rows = []
    for m in items:
        arch = m.get("architecture") or {}
        price = m.get("pricing") or {}
        top = m.get("top_provider") or {}
        reasoning = m.get("reasoning") or {}
        rows.append(
            {
                "snapshot_date": snapshot_date.isoformat(),
                "or_id": m["id"],
                "or_canonical_slug": m.get("canonical_slug"),
                "name": m.get("name"),
                "hugging_face_id": m.get("hugging_face_id") or None,
                "is_open_weight": m.get("is_open_weight"),
                "created": datetime.fromtimestamp(m["created"], UTC).date().isoformat()
                if m.get("created") else None,
                "context_length": m.get("context_length"),
                "max_completion_tokens": top.get("max_completion_tokens"),
                "input_modalities": ",".join(arch.get("input_modalities") or []),
                "output_modalities": ",".join(arch.get("output_modalities") or []),
                "price_in_per_mtok": _per_million(price.get("prompt")),
                "price_out_per_mtok": _per_million(price.get("completion")),
                "price_cache_read_per_mtok": _per_million(price.get("input_cache_read")),
                "reasoning_mandatory": reasoning.get("mandatory"),
                "reasoning_efforts": ",".join(reasoning.get("supported_efforts") or []),
                "supports_tools": "tools" in (m.get("supported_parameters") or []),
                "knowledge_cutoff": m.get("knowledge_cutoff"),
                "expiration_date": m.get("expiration_date"),
            }
        )
    return pd.DataFrame(rows)


def load_model_snapshots() -> pd.DataFrame:
    files = sorted(SNAP_DIR.glob("*.parquet"))
    if not files:
        return pd.DataFrame()
    return pd.concat([pd.read_parquet(f) for f in files], ignore_index=True)


# --------------------------------------------------------------------------- usage rankings

def _windows(start: date, end: date):
    cur = start
    while cur <= end:
        stop = min(cur + timedelta(days=MAX_SPAN_DAYS - 1), end)
        yield cur, stop
        cur = stop + timedelta(days=1)


def fetch_rankings_daily(end: date | None = None) -> pd.DataFrame:
    """Daily token totals for the top-50 public models (+ an aggregated 'other' row), full history."""
    key = _api_key()
    end = end or (datetime.now(UTC).date() - timedelta(days=1))  # last completed UTC day
    rows, metas = [], []
    with http.client({"Authorization": f"Bearer {key}"}) as c:
        for a, b in _windows(RANKINGS_START, end):
            body = http.get(
                c, f"{BASE}/datasets/rankings-daily",
                params={"start_date": a.isoformat(), "end_date": b.isoformat()},
            ).json()
            rows.extend(body.get("data", []))
            metas.append(body.get("meta", {}))
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    (RAW_DIR / "rankings_daily.json").write_text(
        json.dumps({"data": rows, "meta": metas}), encoding="utf-8"
    )
    return parse_rankings(rows, metas)


def parse_rankings(rows: list[dict], metas: list[dict]) -> pd.DataFrame:
    df = pd.DataFrame(rows)
    if df.empty:
        return pd.DataFrame(columns=["date", "model_permaslug", "variant", "total_tokens", "as_of"])
    df["total_tokens"] = pd.to_numeric(df["total_tokens"], errors="coerce").astype("float64")
    if "variant" not in df:
        df["variant"] = None
    df["as_of"] = max((m.get("as_of") or "" for m in metas), default=None) or None
    df = df.drop_duplicates(subset=["date", "model_permaslug", "variant"], keep="last")
    return df[["date", "model_permaslug", "variant", "total_tokens", "as_of"]]


def load_raw_rankings() -> pd.DataFrame | None:
    p = RAW_DIR / "rankings_daily.json"
    if not p.exists():
        return None
    body = json.loads(p.read_text(encoding="utf-8"))
    return parse_rankings(body["data"], body["meta"])
