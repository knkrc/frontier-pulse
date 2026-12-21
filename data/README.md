# data/

| Folder | Committed | Contents |
|--------|-----------|----------|
| `raw/` | no | Source downloads (~80 MB). Re-fetch with `python -m pipeline fetch`. |
| `processed/` | no | Tidy Parquet tables (~40 MB). Rebuild with `python -m pipeline build`. |
| `snapshots/` | **yes** | History the sources don't keep for us: one OpenRouter catalog snapshot per run (prices and context change over time). |
| `registry/` | **yes** | `aliases.yaml`: hand-curated model-name links the resolver can't make safely. |
| `exports/` | **yes** | Small JSON for the web app. |

## Processed tables

All tables key models by **`canonical_id`** (`org/model-key`, e.g. `anthropic/claude-opus-5.5`). When a
model can be called through OpenRouter, its canonical ID follows the OpenRouter ID, so every signal
attaches to something usable.

| Table | Grain | Key columns |
|-------|-------|-------------|
| `models` | canonical model | `name`, `org`, `is_open_weight`, `on_openrouter`, `first_seen`, latest `price_*_per_mtok`, `context_length`, `arena_text_rating`, `eci`, `n_benchmarks`, `usage_share_28d`, `coverage` (number of signals present, 0–4) |
| `model_aliases` | source spelling | `source`, `raw_name` → `canonical_id`, `variant`, `method` (exact / base / alias / unanchored) |
| `catalog` | snapshot × OpenRouter id | prices (USD per 1M tokens), context, modalities, reasoning efforts, tools, `expiration_date` |
| `usage_daily` | day × model | `tokens`, `share` (of all OpenRouter tokens that day; `__other__` = outside the top 50) |
| `arena_ratings` | leaderboard date × arena × category × model variant | `rating`, `rating_lower/upper` (95 % CI), `vote_count`, `rank` |
| `benchmarks` | model variant × benchmark | `score` normalised to 0–1, `random_baseline`, `score_ceiling`, `in_eci` |
| `eci` | model | Epoch Capabilities Index with CI |

### Variants

Reasoning effort (`high`, `max`, `xhigh` …), thinking budgets (`48k`) and OpenRouter route suffixes
(`:batch`, `:free`) are **variants** of one model. They share its `canonical_id` and keep their label
in `variant`. Different tiers or sizes (`mini`, `flash`, `pro`, `27b`) are different models.

`models.arena_text_rating` uses the best-rated variant with at least 1,000 votes on the latest
text leaderboard. That is the rating of the model "as you'd use it at its best setting".

## Entity resolution, in short

1. Parse each spelling into org, key, variant and pinned date (`pipeline/resolve.py`).
2. Link it to an OpenRouter model, trying these in order: a curated alias, the exact key, a
   spacing-insensitive key, then the "base" key with release tags and stage words (`preview`,
   `-1214`) removed.
3. Models not on OpenRouter are still unified across Arena, Epoch and ECI by their
   spacing-insensitive key.
4. Fuzzy matches are **never** applied automatically. `docs/DATA_QUALITY.md` lists them for review.
