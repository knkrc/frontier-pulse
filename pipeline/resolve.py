"""Entity resolution: map every source's spelling of a model to one canonical model ID.

The same model appears as, for example:
    OpenRouter   anthropic/claude-opus-5.5:batch     deepseek/deepseek-v4.1-flash-1214
    LMArena      Claude Opus 5.5 (High)              Grok 4.20 Beta (Reasoning, 0309)
    Epoch        claude-opus-4-5-20251101_48K        gpt-5.4-mini-2026-03-17_unknown

`parse_name` splits each spelling into an organization, a model **key**, a **variant** (reasoning
effort, thinking budget, :batch/:free…) and an optional pinned date. Variants and dated snapshots of
one model share a canonical ID; different sizes or tiers (mini, pro, flash…) do not.

Linking is deterministic and auditable. Fuzzy matches are only suggested in the data-quality
report, never applied automatically. Reviewed suggestions go into `data/registry/aliases.yaml`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd
import yaml
from rapidfuzz import fuzz, process

from .paths import REGISTRY

# ----------------------------------------------------------------------------- organizations

ORG_ALIASES = {
    "anthropic": "anthropic",
    "openai": "openai",
    "google": "google", "google deepmind": "google", "deepmind": "google", "google research": "google",
    "meta": "meta", "meta ai": "meta", "meta-llama": "meta", "facebook": "meta",
    "x-ai": "xai", "xai": "xai",
    "deepseek": "deepseek", "deepseek-ai": "deepseek",
    "qwen": "qwen", "alibaba": "qwen", "alibaba cloud": "qwen",
    "mistral": "mistral", "mistralai": "mistral", "mistral ai": "mistral",
    "moonshot": "moonshot", "moonshotai": "moonshot",
    "z-ai": "zai", "zai": "zai", "z.ai (zhipu ai)": "zai", "zhipu ai": "zai", "thudm": "zai", "zai-org": "zai",
    "minimax": "minimax",
    "xiaomi": "xiaomi", "xiaomi corp": "xiaomi",
    "amazon": "amazon",
    "microsoft": "microsoft", "microsoft research": "microsoft",
    "nvidia": "nvidia",
    "cohere": "cohere", "cohere labs (formerly cohere for ai)": "cohere",
    "tencent": "tencent", "baidu": "baidu",
    "bytedance": "bytedance", "bytedance-seed": "bytedance",
    "ibm": "ibm", "ibm-granite": "ibm",
    "stepfun": "stepfun", "reflection": "reflection",
    "thinking machines": "thinking-machines", "thinkingmachines": "thinking-machines", "thinky": "thinking-machines",
    "prime intellect": "prime-intellect", "prime-intellect": "prime-intellect",
    "01.ai": "01-ai", "zeroone-ai": "01-ai",
    "reka-ai": "reka", "rekaai": "reka", "reka ai": "reka",
    "ai21-labs": "ai21", "ai21": "ai21", "ai21 labs": "ai21",
    "nousresearch": "nous", "nous research": "nous",
    "upstage": "upstage", "inception-ai": "inception", "inception": "inception",
    "allenai": "ai2", "allen institute for ai": "ai2",
}

# Things OpenRouter lists that are routers or aliases rather than models.
NON_MODEL_PREFIXES = ("openrouter/", "~")


def norm_org(org: str | None) -> str | None:
    if org is None or (isinstance(org, float) and pd.isna(org)):
        return None
    o = str(org).split(",")[0].strip().lower()   # Epoch lists co-developers: "Mistral AI,Nvidia"
    if not o:
        return None
    return ORG_ALIASES.get(o, re.sub(r"[^a-z0-9]+", "-", o).strip("-"))


# ----------------------------------------------------------------------------- names

EFFORTS = {
    "none", "minimal", "low", "medium", "high", "xhigh", "max", "unknown", "default",
    "thinking", "no-thinking", "nothinking", "reasoning", "non-reasoning", "instant",
}
OR_VARIANTS = {"batch", "tee", "free", "thinking", "nitro", "floor", "online", "extended", "beta", "exacto"}

_DATE8 = r"20\d{2}(?:0[1-9]|1[0-2])(?:[0-2]\d|3[01])"           # 20251101
_DATE_ISO = r"20\d{2}-\d{2}-\d{2}"                               # 2026-03-17
_DATE_SHORT = r"\d{2}-\d{2}-\d{2}"                               # 26-02-10
_MMDD_YYMM = r"(?:0[1-9]|1[0-2])(?:[0-2]\d|3[01])|2[3-9](?:0[1-9]|1[0-2])"   # 1214, 0309, 2512
# Words that mark a release stage of one model rather than a different model.
STAGE_WORDS = {"preview", "beta", "exp", "experimental", "latest", "chat", "instruct", "it"}


@dataclass(frozen=True)
class Parsed:
    org: str | None
    key: str          # identity used for exact linking (keeps stage words and short release tags)
    base: str         # looser identity: dates and stage words removed, used as the fallback link
    variant: str | None
    date_tag: str | None


def _slug(s: str) -> str:
    s = s.lower().replace("_", "-")
    s = re.sub(r"[\s/]+", "-", s)
    s = re.sub(r"[^a-z0-9.\-]+", "", s)
    s = re.sub(r"-{2,}", "-", s).strip("-.")
    # "claude-opus-4-5" → "claude-opus-4.5", but not "llama-3-70b" or "qwen3-8b"
    s = re.sub(r"(?<=[a-z-]\d)-(?=\d(?:-|$))", ".", s)
    s = re.sub(r"(?<=\d)p(?=\d)", ".", s)         # Fireworks style: "v3p2" → "v3.2"
    return s


def squash(key: str) -> str:
    """Spacing-insensitive form: "qwen-3.8-27b", "qwen3.8-27b" and "qwen38-27b" all become "qwen3827b"."""
    return re.sub(r"[-.]", "", key)


def parse_name(raw: str, org: str | None = None) -> Parsed:
    name = str(raw).strip()
    if org is not None and not isinstance(org, str):   # pandas NaN is truthy: normalise it
        org = None
    variants: list[str] = []
    date_tag = None

    # OpenRouter-style ids: "org/model:variant". Epoch sometimes has "deepinfra/Model".
    if ":" in name and "/" in name.split(":")[0]:
        name, v = name.split(":", 1)
        if v.lower() in OR_VARIANTS:
            variants.append(v.lower())
    if "/" in name:
        prefix, name = name.split("/", 1)
        org = org or prefix
    # "Anthropic: Claude Fable 5.2" (OpenRouter display names)
    m = re.match(r"^([A-Za-z0-9 .\-]+):\s+(.+)$", name)
    if m:
        org = org or m.group(1)
        name = m.group(2)

    # Parentheticals: "(High)", "(Reasoning, 0309)", "(20251101)", "(26-02-10)"
    for inner in re.findall(r"\(([^)]*)\)", name):
        for part in (p.strip() for p in inner.split(",")):
            if re.fullmatch(rf"{_DATE8}|{_DATE_ISO}|{_DATE_SHORT}|{_MMDD_YYMM}", part):
                date_tag = part
            elif part:
                variants.append(_slug(part))
    name = re.sub(r"\([^)]*\)", " ", name)

    # Epoch-style "_xhigh" / "_48K" / "_no-thinking" suffixes. Only the underscore form counts:
    # "max" and "medium" are real name parts in "Qwen3.8-Max" and "Mistral Medium".
    m = re.search(r"_([A-Za-z0-9\-]+)$", name)
    while m and (m.group(1).lower() in EFFORTS or re.fullmatch(r"\d+[kK]", m.group(1))):
        variants.append(m.group(1).lower())
        name = name[: m.start()]
        m = re.search(r"_([A-Za-z0-9\-]+)$", name)

    s = _slug(name)

    # Pinned snapshot dates that always mean "same model": 8-digit and ISO dates. Old Arena names
    # put settings after the date ("claude-opus-4-1-20250805-thinking-16k"), and those become variants.
    m = re.search(rf"-({_DATE8}|{_DATE_ISO})(?:-([a-z0-9\-]+))?$", s)
    if m:
        date_tag = date_tag or m.group(1)
        if m.group(2):
            variants.append(m.group(2))
        s = s[: m.start()]
    # Gemini-style dated previews: "gemini-2.5-flash-preview-05-20" → key keeps "-preview" only
    m = re.search(r"-(preview|exp)-((?:0[1-9]|1[0-2])-(?:[0-2]\d|3[01])|\d{2}-20\d{2})$", s)
    if m:
        date_tag = date_tag or m.group(2)
        s = s[: m.start()] + f"-{m.group(1)}"
    key = s

    # Looser base: also drop short release tags (-1214, -2512) and stage words.
    base = key
    changed = True
    while changed:
        changed = False
        m = re.search(rf"-({_MMDD_YYMM})$", base)
        if m:
            base, changed = base[: m.start()], True
        m = re.search(r"-([a-z]+)$", base)
        if m and m.group(1) in STAGE_WORDS:
            base, changed = base[: m.start()], True
    # "muse-ember-1.0" is "muse-ember"; "mistral-large-4.0" is "mistral-large-4"
    base = re.sub(r"-1\.0$", "", base)
    base = re.sub(r"(?<=\d)\.0$", "", base)
    # Repeated org prefix: "nvidia-nemotron-3-ultra" (Arena) vs "nemotron-3-ultra" (OpenRouter)
    org_n = norm_org(org)
    if org_n and base.startswith(org_n + "-") and len(base) > len(org_n) + 1:
        base = base[len(org_n) + 1:]

    return Parsed(org_n, key, base, ",".join(sorted(set(variants))) or None, date_tag)


# ----------------------------------------------------------------------------- linking

def load_aliases() -> dict[tuple[str, str], str]:
    """Hand-curated links: {(source, raw_name): canonical_id}. A null target means 'not a model'."""
    p = REGISTRY / "aliases.yaml"
    if not p.exists():
        return {}
    doc = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    out = {}
    for canonical, entries in (doc.get("aliases") or {}).items():
        for e in entries or []:
            out[(e["source"], e["name"])] = canonical
    for e in doc.get("ignore") or []:
        out[(e["source"], e["name"])] = None
    return out


# Labs where "-thinking"/"-reasoning" names a mode of one model. Elsewhere (Qwen, Moonshot,
# DeepSeek…) a "-thinking" model is usually a separate release, so it is not merged.
MODE_ORGS = {"anthropic", "google", "xai", "openai"}
_EFFORT_SUFFIX = re.compile(r"-(minimal|low|medium|high|xhigh|max)$")
_MODE_SUFFIX = re.compile(r"-(thinking(?:-\d+k)?|reasoning|non-reasoning|nothinking|no-thinking)$")


def _mode_suffix(key: str, org: str) -> tuple[str, str] | None:
    m = _EFFORT_SUFFIX.search(key)
    if m is None and org in MODE_ORGS:
        m = _MODE_SUFFIX.search(key)
    return (key[: m.start()], m.group(1)) if m else None


def _anchor_for(org, key, anchor_ids, squash_map, base_map) -> str | None:
    eid = f"{org}/{key}"
    if eid in anchor_ids:
        return eid
    return squash_map.get(f"{org}/{squash(key)}") or base_map.get(eid)


def resolve(names: pd.DataFrame) -> pd.DataFrame:
    """Resolve a table of (source, raw_name, org) rows.

    Returns one row per input with: org, key, base, variant, date_tag, canonical_id, method.
    The OpenRouter catalog is the anchor: if a model can be called through the API, its canonical
    ID is the OpenRouter-derived key, so every other source attaches to something usable.
    """
    names = names.drop_duplicates(subset=["source", "raw_name"]).reset_index(drop=True)
    parsed = [parse_name(r.raw_name, r.org) for r in names.itertuples(index=False)]
    df = names.assign(
        org=[p.org for p in parsed], key=[p.key for p in parsed], base=[p.base for p in parsed],
        variant=[p.variant for p in parsed], date_tag=[p.date_tag for p in parsed],
    )
    df["exact_id"] = df["org"].fillna("unknown") + "/" + df["key"]

    anchors = df[df["source"] == "openrouter"]
    anchor_ids = set(anchors["exact_id"])
    # base → anchor id, only when unambiguous within the org
    groups: dict[str, set[str]] = {}
    for org, base, eid in zip(anchors["org"].fillna("unknown"), anchors["base"], anchors["exact_id"]):
        groups.setdefault(f"{org}/{base}", set()).add(eid)
    # Prefer the undated anchor ("deepseek-v4.1-flash") when dated snapshots share its base.
    base_map = {}
    for b, ids in groups.items():
        if b in ids:
            base_map[b] = b
        elif len(ids) == 1:
            base_map[b] = next(iter(ids))

    squash_map = _unique_map(anchors, lambda r: f"{r.org or 'unknown'}/{squash(r.key)}")
    squash_base_map = _unique_map(anchors, lambda r: f"{r.org or 'unknown'}/{squash(r.base)}")

    # Models that are not on OpenRouter still need one ID across sources. The first spelling seen
    # per (org, squashed key) wins. Rows are ordered so Arena and ECI spellings come first.
    order = {"lmarena": 0, "epoch_eci": 1, "epoch": 2, "epoch_db": 3, "openrouter_usage": 4}
    loose_rep: dict[str, str] = {}
    for r in df.assign(_o=df["source"].map(order).fillna(9)).sort_values("_o").itertuples(index=False):
        loose_rep.setdefault(f"{r.org or 'unknown'}/{squash(r.key)}", r.exact_id)

    aliases = load_aliases()
    cids, methods = [], []
    for r in df.itertuples(index=False):
        org = r.org or "unknown"
        if (r.source, r.raw_name) in aliases:
            cid, how = aliases[(r.source, r.raw_name)], "alias"
        elif r.exact_id in anchor_ids or r.source == "openrouter":
            cid, how = r.exact_id, "exact"
        elif f"{org}/{squash(r.key)}" in squash_map:
            cid, how = squash_map[f"{org}/{squash(r.key)}"], "exact"
        elif f"{org}/{r.base}" in base_map:
            cid, how = base_map[f"{org}/{r.base}"], "base"
        elif f"{org}/{squash(r.base)}" in squash_base_map:
            cid, how = squash_base_map[f"{org}/{squash(r.base)}"], "base"
        elif (m := _mode_suffix(r.key, org)) and _anchor_for(org, m[0], anchor_ids, squash_map, base_map):
            # "claude-opus-4.6-thinking", "grok-4.1-fast-reasoning", "claude-opus-5-high": a setting
            # of an API model, not a separate release.
            cid, how = _anchor_for(org, m[0], anchor_ids, squash_map, base_map), "mode"
        else:
            cid, how = loose_rep[f"{org}/{squash(r.key)}"], "unanchored"   # not (or no longer) on OpenRouter
        cids.append(cid)
        methods.append(how)
    df["canonical_id"] = cids
    df["method"] = methods
    return df.drop(columns=["exact_id"])


def _unique_map(anchors: pd.DataFrame, keyfn) -> dict[str, str]:
    groups: dict[str, set[str]] = {}
    for r in anchors.itertuples(index=False):
        groups.setdefault(keyfn(r), set()).add(r.exact_id)
    return {k: next(iter(v)) for k, v in groups.items() if len(v) == 1}


def fuzzy_suggestions(resolved: pd.DataFrame, min_score: int = 88, limit: int = 60) -> pd.DataFrame:
    """For unanchored names, propose the closest OpenRouter model in the same org (for review only)."""
    anchors = resolved[resolved["source"] == "openrouter"]
    by_org = anchors.groupby(anchors["org"].fillna("unknown"))["canonical_id"].apply(
        lambda s: sorted(set(s))
    )
    rows = []
    loose = resolved[(resolved["method"] == "unanchored")].drop_duplicates("canonical_id")
    for r in loose.itertuples(index=False):
        cands = by_org.get(r.org or "unknown", [])
        if not cands:
            continue
        hit = process.extractOne(r.canonical_id, cands, scorer=fuzz.ratio)
        if hit and hit[1] >= min_score:
            rows.append({"source": r.source, "raw_name": r.raw_name, "unanchored_id": r.canonical_id,
                         "suggested_id": hit[0], "score": round(hit[1], 1)})
    out = pd.DataFrame(rows, columns=["source", "raw_name", "unanchored_id", "suggested_id", "score"])
    return out.sort_values("score", ascending=False).head(limit)
