# Data Sources

Frontier Pulse uses **public data only**. Every source below was checked by hand (2026-12-21) for
access method, cost, history depth and license. Each source keeps its own license. When we republish
its data, we keep its attribution, exactly as the [Attribution](#attribution) section shows.

| # | Source | What we take | Access | Cost | History | License |
|---|--------|--------------|--------|------|---------|---------|
| 1 | **OpenRouter Data API** – `/api/v1/datasets/rankings-daily` | Daily token totals for the top 50 public models (+ `other` row). This is the **real-usage signal**. | REST, needs a free OpenRouter API key | Free (30 req/min, 500 req/day) | 2025-01-01 → today, max 366 days per request | CC BY 4.0 |
| 2 | **OpenRouter Models API** – `/api/v1/models` | Catalog: pricing, context length, modalities, open-weight flag, reasoning support, release (`created`), deprecation (`expiration_date`) | REST, no key | Free | Snapshot only, so we store weekly snapshots ourselves | Public API |
| 3 | **LMArena leaderboard dataset** – HF `lmarena-ai/leaderboard-dataset` | Human-preference Elo ratings with CIs and vote counts, per arena (text, webdev, vision, search, document, agent…) and category (coding, math, creative writing…). This is the **human-preference signal**. | Parquet on Hugging Face (`latest` + `full` history splits) | Free | Full leaderboard history | CC BY 4.0 |
| 4 | **Epoch AI Benchmarking Hub** – `epoch.ai/data/benchmark_data.zip` | Per-model scores on ~70 benchmarks (GPQA Diamond, SWE-bench Verified, FrontierMath, METR time horizons, Terminal-Bench, SimpleQA…) | CSV zip, no key | Free | Full | CC BY 4.0 |
| 5 | **Epoch AI – AI Models database** – `epoch.ai/data/all_ai_models.csv` | Organization, release date, parameters, training compute, open/closed status | CSV, no key | Free | Full | CC BY 4.0 |
| 6 | **Curated event log** (this repo, [`events/`](../events/)) | AI-company decisions (price changes, rate-limit cuts, deprecations, policy/ToS changes, quality regressions, outages…), with public source links | Hand-curated YAML, each entry cites ≥1 public source; validated by `python -m pipeline events` | Free | 2025-05 → today | CC BY 4.0 (ours) |

## Evaluated and rejected

| Source | Reason |
|--------|--------|
| Scraping `openrouter.ai/rankings` HTML | The OpenRouter Terms forbid scraping the site. The official Data API (#1) provides the same numbers under CC BY 4.0. |
| Artificial Analysis API | The legacy endpoints were retired (410 Gone, 2026-11-04). The new V2 free tier needs a key, and redistributing its data needs separate permission. We may later read AA scores through OpenRouter's `/api/v1/benchmarks`, which carries the citation, if its terms allow. |
| LiveBench HF datasets | Not updated since 2025-04, so too stale for "current state". |

## Attribution

Shown in the app footer and on the data pages:

- Source: OpenRouter (openrouter.ai/rankings), as of `<meta.as_of>`. Licensed under CC BY 4.0.
- Source: LMArena (lmarena.ai), `lmarena-ai/leaderboard-dataset`. Licensed under CC BY 4.0.
- Epoch AI, ‘Capabilities & benchmarking’ and ‘AI Models’. Published online at epoch.ai. Licensed under CC BY 4.0.

## Notes

- OpenRouter usage reflects **developers routing through OpenRouter**, not all LLM traffic. Direct
  first-party API and consumer-app usage (ChatGPT, Claude.ai, Gemini app) is not visible there. The
  model treats usage share as a strong but biased signal. The UI says so.
- OpenRouter restates its figures at times. We store the `meta` block (`as_of`, `version`) with
  every pull.
- No key or secret is ever committed. Locally the OpenRouter key is read from `OPENROUTER_API_KEY`;
  in CI it is a GitHub Actions secret.
