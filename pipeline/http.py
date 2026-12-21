"""Shared HTTP client: polite user agent, timeouts and simple retries with backoff."""
from __future__ import annotations

import time
from pathlib import Path

import httpx

USER_AGENT = "frontier-pulse-data-pipeline/0.1 (open-source research project)"
_RETRY_STATUS = {429, 500, 502, 503, 504}


def client(headers: dict[str, str] | None = None) -> httpx.Client:
    return httpx.Client(
        headers={"User-Agent": USER_AGENT, **(headers or {})},
        timeout=httpx.Timeout(60.0, connect=15.0),
        follow_redirects=True,
    )


def get(c: httpx.Client, url: str, *, params: dict | None = None, tries: int = 4) -> httpx.Response:
    """GET with exponential backoff on rate limits and transient server errors."""
    for attempt in range(tries):
        r = c.get(url, params=params)
        if r.status_code not in _RETRY_STATUS or attempt == tries - 1:
            r.raise_for_status()
            return r
        wait = float(r.headers.get("Retry-After", 2 ** (attempt + 1)))
        time.sleep(min(wait, 60))
    raise RuntimeError("unreachable")


def download(c: httpx.Client, url: str, dest: Path) -> Path:
    """Stream a file to disk (atomic rename, so a failed download never leaves a partial file)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    with c.stream("GET", url) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            f.writelines(r.iter_bytes(1 << 20))
    tmp.replace(dest)
    return dest
