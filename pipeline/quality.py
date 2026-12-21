"""Data-quality report: freshness, coverage, resolution stats and integrity checks → docs/DATA_QUALITY.md.

Checks marked FAIL make `python -m pipeline report --strict` exit non-zero, so CI can stop a broken
refresh before it reaches the app.
"""
from __future__ import annotations

import zipfile
from datetime import UTC, datetime

import pandas as pd

from .paths import DOCS, PROCESSED
from .resolve import fuzzy_suggestions
from .sources import epoch


def _t(name: str) -> pd.DataFrame:
    return pd.read_parquet(PROCESSED / f"{name}.parquet")


def _md(df: pd.DataFrame, floatfmt: str = "{:.4g}") -> str:
    if df.empty:
        return "_none_\n"
    d = df.copy()
    for c in d.columns:
        if pd.api.types.is_float_dtype(d[c]):
            d[c] = d[c].map(lambda v: "" if pd.isna(v) else floatfmt.format(v))
    d = d.map(lambda v: "" if v is None or (not isinstance(v, str) and pd.isna(v)) else str(v))
    head = "| " + " | ".join(d.columns) + " |\n|" + "---|" * len(d.columns) + "\n"
    return head + "".join("| " + " | ".join(r) + " |\n" for r in d.values)


def checks(t: dict[str, pd.DataFrame]) -> list[tuple[str, bool, str]]:
    out = []
    m, a, u, ar = t["models"], t["model_aliases"], t["usage_daily"], t["arena_ratings"]
    out.append(("canonical IDs are unique", m["canonical_id"].is_unique, f"{len(m)} models"))
    out.append(("every source spelling resolved", a["canonical_id"].notna().all(),
                f"{a['canonical_id'].isna().sum()} unresolved"))
    # Bootstrap CIs on a handful of votes can exclude the point estimate. That is a known quirk of
    # the source (2024 per-language boards), so the check only covers ratings with ≥ 100 votes.
    solid = ar[ar["vote_count"] >= 100]
    ok = solid["rating"].between(solid["rating_lower"] - 1e-6, solid["rating_upper"] + 1e-6) | solid["rating_lower"].isna()
    out.append(("arena ratings (≥ 100 votes) lie inside their CIs", bool(ok.all()),
                f"{(~ok).sum()} violations; {len(ar) - len(solid)} low-vote rows not checked"))
    bad_scores = t["benchmarks"]["score"].lt(-0.01) | t["benchmarks"]["score"].gt(1.5)
    out.append(("benchmark scores roughly in [0, 1]", not bad_scores.any(), f"{bad_scores.sum()} outliers"))
    if not u.empty:
        s = u.groupby("date")["share"].sum()
        out.append(("usage shares sum to 1 per day", bool(((s - 1).abs() < 1e-6).all()),
                    f"max deviation {float((s - 1).abs().max()):.2e}"))
        days = pd.to_datetime(u["date"].unique())
        gaps = pd.date_range(days.min(), days.max()).difference(days)
        out.append(("usage has no missing days", len(gaps) == 0, f"{len(gaps)} gaps"))
    frontier = m[m["arena_text_rating"].rank(ascending=False) <= 25]
    anchored = frontier["on_openrouter"].mean() if len(frontier) else 0
    out.append(("≥ 60 % of the arena top-25 are callable on OpenRouter", anchored >= 0.6,
                f"{anchored:.0%}"))
    return out


def report() -> tuple[str, bool]:
    names = ["models", "model_aliases", "catalog", "usage_daily", "arena_ratings", "benchmarks", "eci"]
    t = {n: _t(n) for n in names}
    m, a, ar, b = t["models"], t["model_aliases"], t["arena_ratings"], t["benchmarks"]
    res = checks(t)
    passed = all(ok for _, ok, _ in res)

    lines = [
        "# Data Quality Report",
        "",
        (f"_Generated {datetime.now(UTC):%Y-%m-%d %H:%M} UTC by `python -m pipeline report`. "
        "Do not edit by hand._"),
        "",
        "## Checks",
        "",
        _md(pd.DataFrame([(("✅" if ok else "❌"), name, detail) for name, ok, detail in res],
                         columns=["", "check", "detail"])),
        "## Freshness",
        "",
    ]
    fresh = [
        ("OpenRouter catalog", t["catalog"]["snapshot_date"].max(), t["catalog"]["snapshot_date"].nunique(), "snapshots"),
        ("OpenRouter usage", t["usage_daily"]["date"].max() if len(t["usage_daily"]) else "— (no API key yet)",
         t["usage_daily"]["date"].nunique(), "days"),
    ]
    for arena_name, g in ar.groupby("arena", observed=True):
        fresh.append((f"LMArena · {arena_name}", g["date"].max(), g["date"].nunique(), "leaderboards"))
    fresh.append(("Epoch ECI", t["eci"]["date"].max(), len(t["eci"]), "models"))
    lines += [_md(pd.DataFrame(fresh, columns=["source", "latest", "count", "unit"])), ""]

    lines += ["## Tables", ""]
    lines.append(_md(pd.DataFrame([(n, len(t[n]), len(t[n].columns)) for n in names],
                                  columns=["table", "rows", "columns"])))

    lines += ["## Entity resolution", "",
              ("How each source spelling was linked to a canonical model. `exact`: same key as an "
              "OpenRouter model (after normalisation). `base`: same model once release tags and stage "
              "words are dropped. `alias`: curated in `data/registry/aliases.yaml`. `unanchored`: no "
              "OpenRouter counterpart (mostly retired or never-listed models)."), ""]
    lines.append(_md(a.groupby(["source", "method"]).size().unstack(fill_value=0).reset_index()))

    lines += ["", "## Frontier coverage", "",
              "The 40 highest-rated models in the text arena and the signals available for each.", ""]
    top = m.dropna(subset=["arena_text_rating"]).nlargest(40, "arena_text_rating")
    top = top.assign(
        price=top["price_out_per_mtok"].map(lambda v: "" if pd.isna(v) else f"${v:g}"),
        open=top["is_open_weight"].map({True: "open", False: "closed"}),
    )
    top["usage"] = top["usage_share_28d"].map(lambda v: "" if pd.isna(v) else f"{v:.2%}")
    lines.append(_md(top[["name", "canonical_id", "open", "arena_text_rating", "eci", "n_benchmarks",
                          "price", "usage"]].rename(columns={"arena_text_rating": "arena"}),
                     floatfmt="{:.1f}"))

    # Benchmarks Epoch documents but whose file or score column we could not read
    with zipfile.ZipFile(epoch.RAW_DIR / "benchmark_data.zip") as z:
        meta = pd.read_csv(z.open("benchmark_metadata.csv"))
    missing = meta[~meta["benchmark"].isin(b["benchmark"].unique())][["benchmark", "source_file", "score_column"]]
    lines += ["", f"## Epoch benchmarks not parsed ({len(missing)} of {len(meta)})", "",
              ("These are listed in `benchmark_metadata.csv`, but the file or score column is missing "
              "from the archive. Most are superseded versions."), ""]
    lines.append(_md(missing.head(40)))

    sug = fuzzy_suggestions(a)
    lines += ["", "## Fuzzy suggestions (review only)", "",
              ("Unanchored names with a close OpenRouter match in the same org. Many are different "
              "models (e.g. 1B and 12B sizes). Add true matches to `data/registry/aliases.yaml`."), ""]
    lines.append(_md(sug.head(40), floatfmt="{:.1f}"))

    text = "\n".join(lines) + "\n"
    (DOCS / "DATA_QUALITY.md").write_text(text, encoding="utf-8")
    return text, passed
