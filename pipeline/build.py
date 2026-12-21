"""Build tidy, canonical tables in data/processed/ from raw downloads and snapshots.

Tables (one row per …):
    model_aliases     source spelling → canonical_id (with method, for auditing)
    models            canonical model (master table: org, name, open weights, dates, coverage, latest price)
    catalog           OpenRouter catalog snapshot × model (price, context, modalities, lifecycle)
    usage_daily       day × canonical model (tokens, share of all OpenRouter tokens that day)
    arena_ratings     leaderboard date × arena × category × model variant (Elo with CI and votes)
    benchmarks        model variant × benchmark (normalised 0–1 score)
    eci               model (Epoch Capabilities Index)
"""
from __future__ import annotations

import json
from datetime import UTC, datetime

import pandas as pd

from . import resolve as rs
from .paths import EXPORTS, PROCESSED, ensure_dirs
from .sources import epoch, lmarena, openrouter


def _names(source: str, raw, org=None) -> pd.DataFrame:
    raw = pd.Series(raw, dtype="object").reset_index(drop=True)
    org = pd.Series(org if org is not None else [None] * len(raw), dtype="object").reset_index(drop=True)
    return pd.DataFrame({"source": source, "raw_name": raw, "org": org})


def build() -> dict[str, pd.DataFrame]:
    ensure_dirs()
    catalog = openrouter.load_model_snapshots()
    if catalog.empty:
        raise SystemExit("No OpenRouter catalog snapshot. Run `python -m pipeline fetch` first.")
    catalog = catalog[~catalog["or_id"].str.startswith(rs.NON_MODEL_PREFIXES)]
    usage_raw = openrouter.load_raw_rankings()
    arena = lmarena.load()
    scores = epoch.load_scores()
    eci = epoch.load_eci()
    epoch_models = epoch.load_models()

    # ---- resolve every spelling in one pass, so the OpenRouter anchors apply to all sources
    arena_names = arena[["model_name", "organization"]].drop_duplicates()
    score_names = scores[["model_version", "organization"]].drop_duplicates()
    parts = [
        _names("openrouter", catalog["or_id"].unique()),
        _names("lmarena", arena_names["model_name"], arena_names["organization"]),
        _names("epoch", score_names["model_version"], score_names["organization"]),
        _names("epoch_eci", eci["model"], eci["organization"]),
        _names("epoch_db", epoch_models["model"], epoch_models["organization"]),
    ]
    # Usage permaslugs carry a pinned date ("anthropic/claude-fable-5.2-20261109"). Map them through
    # the catalog's canonical_slug first. Only slugs not in the catalog go through the resolver.
    slug_to_or = dict(zip(catalog["or_canonical_slug"], catalog["or_id"]))
    if usage_raw is not None and not usage_raw.empty:
        unknown = sorted(set(usage_raw["model_permaslug"]) - set(slug_to_or) - {"other"})
        parts.append(_names("openrouter_usage", unknown))
    aliases = rs.resolve(pd.concat(parts, ignore_index=True))
    lookup = {(s, n): c for s, n, c in zip(aliases["source"], aliases["raw_name"], aliases["canonical_id"])}
    variant = {(s, n): v for s, n, v in zip(aliases["source"], aliases["raw_name"], aliases["variant"])}

    def cid(source, s):
        return s.map(lambda n: lookup.get((source, n)))

    # ---- catalog
    catalog = catalog.assign(canonical_id=cid("openrouter", catalog["or_id"]),
                             or_variant=catalog["or_id"].map(lambda n: variant.get(("openrouter", n))))

    # ---- usage
    if usage_raw is not None and not usage_raw.empty:
        u = usage_raw.copy()
        or_ids = u["model_permaslug"].map(slug_to_or)
        u["canonical_id"] = cid("openrouter", or_ids)
        miss = u["canonical_id"].isna() & (u["model_permaslug"] != "other")
        u.loc[miss, "canonical_id"] = cid("openrouter_usage", u.loc[miss, "model_permaslug"])
        u.loc[u["model_permaslug"] == "other", "canonical_id"] = "__other__"
        day_total = u.groupby("date")["total_tokens"].transform("sum")
        u["share"] = u["total_tokens"] / day_total
        usage = (u.groupby(["date", "canonical_id"], as_index=False)
                  .agg(tokens=("total_tokens", "sum"), share=("share", "sum"), as_of=("as_of", "max")))
    else:
        usage = pd.DataFrame(columns=["date", "canonical_id", "tokens", "share", "as_of"])

    # ---- arena
    arena = arena.assign(
        canonical_id=cid("lmarena", arena["model_name"]),
        variant=arena["model_name"].map(lambda n: variant.get(("lmarena", n))),
    )

    # ---- benchmarks & ECI
    scores = scores.assign(
        canonical_id=cid("epoch", scores["model_version"]),
        variant=scores["model_version"].map(lambda n: variant.get(("epoch", n))),
    )
    eci = eci.assign(canonical_id=cid("epoch_eci", eci["model"]))
    epoch_models = epoch_models.assign(canonical_id=cid("epoch_db", epoch_models["model"]))

    models = _master(aliases, catalog, usage, arena, scores, eci, epoch_models)

    tables = {
        "model_aliases": aliases, "models": models, "catalog": catalog, "usage_daily": usage,
        "arena_ratings": arena, "benchmarks": scores, "eci": eci,
    }
    for name, df in tables.items():
        df.to_parquet(PROCESSED / f"{name}.parquet", index=False)
    _export(models, usage)
    return tables


def _master(aliases, catalog, usage, arena, scores, eci, epoch_models) -> pd.DataFrame:
    latest_snap = catalog["snapshot_date"].max()
    live = catalog[(catalog["snapshot_date"] == latest_snap) & catalog["or_variant"].isna()]
    live = live.sort_values("created").drop_duplicates("canonical_id", keep="last").set_index("canonical_id")

    # Latest text-arena overall rating per model: best variant with a reasonable vote count.
    a = arena[(arena["arena"] == "text") & (arena["category"] == "overall")]
    a = a[a["date"] == a["date"].max()]
    a = a.sort_values(["vote_count", "rating"], ascending=False)
    a = a[a["vote_count"] >= 1000].sort_values("rating", ascending=False).drop_duplicates("canonical_id")
    a = a.set_index("canonical_id")

    first_seen = pd.concat([
        catalog.groupby("canonical_id")["created"].min(),
        arena.groupby("canonical_id")["date"].min(),
    ]).groupby(level=0).min()

    ids = sorted(set(aliases["canonical_id"].dropna()))
    m = pd.DataFrame({"canonical_id": ids})
    m["org"] = m["canonical_id"].str.split("/").str[0]

    # Display name: Epoch ECI > Arena (variant removed) > OpenRouter > id
    def first_name(source, col_clean):
        s = aliases[aliases["source"] == source].dropna(subset=["canonical_id"])
        return s.drop_duplicates("canonical_id").set_index("canonical_id")["raw_name"].map(col_clean)
    eci_names = eci.dropna(subset=["canonical_id"]).drop_duplicates("canonical_id").set_index("canonical_id")["display_name"]
    arena_names = first_name("lmarena", lambda n: n.split(" (")[0])
    or_names = live["name"].map(lambda n: n.split(": ", 1)[-1] if isinstance(n, str) else n)
    m["name"] = (m["canonical_id"].map(eci_names).fillna(m["canonical_id"].map(arena_names))
                 .fillna(m["canonical_id"].map(or_names)).fillna(m["canonical_id"].str.split("/").str[1]))

    m["on_openrouter"] = m["canonical_id"].isin(live.index)
    for col in ["or_id", "is_open_weight", "created", "context_length", "price_in_per_mtok",
                "price_out_per_mtok", "input_modalities", "reasoning_efforts", "supports_tools",
                "expiration_date"]:
        m[col] = m["canonical_id"].map(live[col])
    ow_epoch = (epoch_models.dropna(subset=["canonical_id"]).drop_duplicates("canonical_id")
                .set_index("canonical_id")["open_weights"])
    m["is_open_weight"] = m["is_open_weight"].fillna(
        m["canonical_id"].map(ow_epoch).map(lambda v: None if pd.isna(v) else str(v).lower().startswith("open"))
    )
    m["first_seen"] = m["canonical_id"].map(first_seen)
    m["arena_text_rating"] = m["canonical_id"].map(a["rating"])
    m["arena_text_votes"] = m["canonical_id"].map(a["vote_count"])
    m["eci"] = m["canonical_id"].map(eci.dropna(subset=["canonical_id"]).groupby("canonical_id")["eci"].max())
    m["n_benchmarks"] = m["canonical_id"].map(scores.groupby("canonical_id")["benchmark"].nunique()).fillna(0).astype(int)
    if not usage.empty:
        recent = usage[usage["date"] >= (pd.to_datetime(usage["date"].max()) - pd.Timedelta(days=27)).date().isoformat()]
        m["usage_share_28d"] = m["canonical_id"].map(recent.groupby("canonical_id")["share"].mean())
    else:
        m["usage_share_28d"] = None
    m["coverage"] = (m[["on_openrouter"]].astype(int).sum(axis=1)
                     + m["arena_text_rating"].notna().astype(int)
                     + (m["n_benchmarks"] > 0).astype(int)
                     + m["usage_share_28d"].notna().astype(int))
    return m.sort_values(["coverage", "arena_text_rating"], ascending=False).reset_index(drop=True)


def _export(models: pd.DataFrame, usage: pd.DataFrame) -> None:
    """Small JSON for the web app. Only models with at least two signals make the cut."""
    keep = models[models["coverage"] >= 2]
    cols = ["canonical_id", "name", "org", "is_open_weight", "on_openrouter", "context_length",
            "price_in_per_mtok", "price_out_per_mtok", "arena_text_rating", "eci", "usage_share_28d",
            "first_seen"]
    payload = {
        "generated_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "usage_as_of": None if usage.empty else str(usage["as_of"].max()),
        "attribution": [
            "Source: OpenRouter (openrouter.ai/rankings). Licensed under CC BY 4.0.",
            "Source: LMArena (lmarena.ai), lmarena-ai/leaderboard-dataset. Licensed under CC BY 4.0.",
            "Epoch AI, 'Capabilities & benchmarking' and 'AI Models', epoch.ai. Licensed under CC BY 4.0.",
        ],
        "models": json.loads(keep[cols].to_json(orient="records")),
    }
    (EXPORTS / "models.json").write_text(json.dumps(payload, indent=1), encoding="utf-8")
