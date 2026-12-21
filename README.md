<div align="center">

# Frontier Pulse

**A data-driven usability index, forecaster and recommender for frontier LLMs.**

Which model should you actually use today, and how is that likely to change?

**[Open the live site → knkrc.github.io/frontier-pulse](https://knkrc.github.io/frontier-pulse/)**

[![CI](https://github.com/knkrc/frontier-pulse/actions/workflows/ci.yml/badge.svg)](https://github.com/knkrc/frontier-pulse/actions/workflows/ci.yml)
[![Weekly refresh](https://github.com/knkrc/frontier-pulse/actions/workflows/refresh.yml/badge.svg)](https://github.com/knkrc/frontier-pulse/actions/workflows/refresh.yml)
![status](https://img.shields.io/badge/status-beta-blue)
![license](https://img.shields.io/badge/license-MIT-blue)
![cost](https://img.shields.io/badge/running%20cost-%240-brightgreen)

<img src="docs/img/recommend.gif" alt="The recommender: picking writing and non-English, then open weights only, re-ranks today's models with reasons for each pick" width="900">

</div>

> **Beta.** Everything runs and refreshes weekly. Until OpenRouter usage data is connected, the
> Usability Index uses human preference only and is marked *provisional*; the adoption and
> event-impact models train once it is. Details: [model card](docs/MODEL_CARD.md),
> [roadmap](docs/ROADMAP.md).

## What it does

Leaderboards tell you which model wins a benchmark. Frontier Pulse tries to tell you which model is
**usable**: good enough, affordable, fast, available, and actually chosen by people.

- **Usability Index.** One score per model. It is learned from two kinds of ground truth: **real usage
  share** (what developers actually route traffic to) and **human preference** (blind side-by-side
  votes). Quality, price, speed and context length are its inputs.
- **Predictions**
  - *Capability imputation*: estimated performance on tasks a model was never tested on.
  - *Adoption forecast*: whether a newly released model will catch on.
  - *Trend forecast*: where usage and ratings are heading, with uncertainty bands.
  - *Event impact*: what happens when an AI company makes a controversial call, such as a sudden price
    hike, a rate-limit cut, a surprise deprecation or a silent quality regression.
- **Recommendations.** Describe your use case and constraints, and get a ranked shortlist with
  reasons and trade-offs.

Frontier models come first. Open-weight models are included too.

## How it works

```
public data ─► Python pipeline ─► trained models ─► compact JSON ─► static web app (in-browser inference)
                         ▲
          weekly GitHub Actions refresh: $0 to run
```

Details: [docs/ROADMAP.md](docs/ROADMAP.md#architecture)

## Quick start (data pipeline)

Requires Python ≥ 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
uv sync                          # create .venv and install dependencies
cp .env.example .env             # optional: add a free OpenRouter key for usage data
uv run python -m pipeline all    # fetch → build → quality report → event study → train (~2 min)
uv run pytest                    # tests
```

| Command | What it does |
|---------|--------------|
| `python -m pipeline fetch` | Download all sources into `data/raw/`. Usage data is skipped when no key is set. |
| `python -m pipeline build` | Resolve model identities and write tidy tables to `data/processed/` plus `data/exports/models.json`. |
| `python -m pipeline report [--strict]` | Write [docs/DATA_QUALITY.md](docs/DATA_QUALITY.md). With `--strict`, exit 1 if a check fails. |
| `python -m pipeline events` | Validate the [event log](events/), detect price and retirement changes from data, run the event study, and write [docs/EVENTS.md](docs/EVENTS.md). |
| `python -m pipeline train` | Fit and backtest all prediction models, then write `data/exports/predictions.json`, `data/exports/history.json` (weekly rating series for the app) and [docs/MODEL_CARD.md](docs/MODEL_CARD.md). |

Table reference and the entity-resolution rules: [data/README.md](data/README.md).

## Data

Only public, openly licensed data is used. The full audit is in [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md).

| Signal | Source | License |
|--------|--------|---------|
| Real usage (daily tokens per model) | [OpenRouter Data API](https://openrouter.ai/docs/cookbook/administration/data-api) | CC BY 4.0 |
| Pricing, context, modalities, lifecycle | [OpenRouter Models API](https://openrouter.ai/docs) | Public API |
| Human preference ratings | [LMArena leaderboard dataset](https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset) | CC BY 4.0 |
| Benchmarks and model metadata | [Epoch AI](https://epoch.ai/benchmarks) | CC BY 4.0 |
| AI-company decision log (35 events, 2025–2026) | This repo ([`events/`](events/)), each entry source-linked | CC BY 4.0 |

> **Caveat.** OpenRouter usage covers API traffic routed through OpenRouter, not all LLM usage.
> Frontier Pulse treats it as a strong but biased signal and says so in the app.

## Event log: "what happens when an AI company makes a controversial call?"

[`events/`](events/) is a curated, neutral, source-linked log of decisions such as price hikes,
rate-limit cuts, surprise deprecations, policy changes, quality regressions, outages and access
restrictions. Each entry cites public sources. Corrections are welcome via pull request.

An event study measures how usage and ratings moved around each event. It compares each series with
its own pre-event trend and judges significance against placebo dates from the same series. Results
are in [docs/EVENTS.md](docs/EVENTS.md). They are associations, not proven causal effects, and they
flag confounders such as same-company launches.

## Prediction models

| Model | Question | Status |
|-------|----------|--------|
| **Capability imputation** | How would model X score on a benchmark it was never tested on? | ✅ beats baselines (new-model RMSE 0.51 vs 0.54 row mean, 1.05 column mean) |
| **Usability Index** | How usable is each model today (adoption + human preference)? | ✅ preference part live; adoption part waits for usage data |
| **Trend forecast** | Where are ratings heading, and who leads in 90 days? | ✅ backtested out of time |
| **Adoption forecast** | What share will a new model reach after 4 and 12 weeks? | ⏳ code + synthetic tests; trains once usage data is loaded |
| **Event impact** | If company C does D, how much usage moves, and to whom? | ⏳ code + synthetic tests; trains once usage data is loaded |

Every number is checked against simple baselines on held-out data, and imputed values always carry
their measured error. Details and current results are in the [model card](docs/MODEL_CARD.md).

## Recommendation engine

Tell it what you need: use cases, budget, context length, open weights, tool calling, and how much
price, provider track record and prediction uncertainty should count. It returns ranked models with
plain-language reasons and caveats, plus a *safe* pick, a *high-potential* pick, a *budget* pick
and the price–quality Pareto frontier. It runs fully in the browser. See
[docs/RECOMMENDER.md](docs/RECOMMENDER.md).

## Web app

A static [SvelteKit](https://svelte.dev/docs/kit) site in [`web/`](web/). Every page is prerendered,
and the recommender and simulator run in the browser, so it needs no server and hosts free on
GitHub Pages.

| | |
|---|---|
| ![Outlook: odds of who leads in 90 days, and the best Arena rating per lab](docs/img/outlook.png) | ![Model page: Usability Index, rating history with a 90-day forecast cone, and use-case strengths](docs/img/model.png) |
| ![Recommender: needs and limits on the left, three picks with reasons on the right](docs/img/recommend.png) | ![Simulator: what changes if a company raised prices today](docs/img/simulator.png) |

| Page | What it shows |
|------|---------------|
| **Outlook** | Who is likely to hold #1 on Arena in 90 days, the best rating per lab with the frontier's pace, current conditions and recent advisories |
| **Models** | Every current model: search, filter by company, use case and open weights, sort by any column |
| **Model detail** | Rating history with a 30/60/90-day forecast cone, use-case percentiles (measured vs. filled in), events, company track record, alternatives |
| **Advisories** | The event log with filters, scheduled changes, and provider risk per company and surface |
| **Recommend** | The full recommender: needs, limits, priorities, ranked picks with reasons, and the price–quality frontier |
| **Simulator** | "What if company X did Y today?": the change in provider risk, in recommendations, and (with usage data) in usage share |
| **Methods** | How every number is made, and its limits |

```bash
cd web
npm install
npm run dev        # copies data/exports into the app, then serves http://localhost:5173
npm test           # recommender, simulator and data tests
npm run check      # type-check Svelte and TypeScript
npm run build      # static site in web/build/ (set BASE_PATH=/frontier-pulse for GitHub Pages)
```

Design: the "Forecast Office" direction from [Phase 6](design/README.md). A weather service for AI:
observed data on the cold side of the front, forecasts on the warm side. Motion is limited to one
drawing moment per chart and switches off with `prefers-reduced-motion`.

## Automation

Three GitHub Actions workflows keep the site current at no cost:

| Workflow | When | What it does |
|----------|------|--------------|
| [CI](.github/workflows/ci.yml) | every push and pull request | lint, validate the event log, Python and web tests, type-check, build |
| [Weekly refresh](.github/workflows/refresh.yml) | Mondays 06:17 UTC, or by hand | fetch all sources → rebuild → quality checks (`--strict`: bad data stops the run) → event study → retrain and backtest → tests → commit `data/exports`, snapshots and reports → deploy |
| [Deploy site](.github/workflows/deploy.yml) | when `web/` or `data/exports/` change on `main`, or by hand | build the static site and publish it to GitHub Pages |

To run it in your own fork:

1. **Settings → Pages → Source: GitHub Actions.**
2. Optional, for usage data: **Settings → Secrets and variables → Actions → New repository secret**
   named `OPENROUTER_API_KEY` ([free key](https://openrouter.ai/settings/keys)). Without it the
   pipeline runs on preference data only and the app says so.
3. **Actions → Weekly refresh → Run workflow** for the first run.

## Contributing

Corrections to the event log and model-name merges are the most useful help. See
[CONTRIBUTING.md](CONTRIBUTING.md); `uv run python -m pipeline check-events` validates the log
offline in seconds.

## Project status

| Phase | Status |
|-------|--------|
| 1. Foundation & data-source audit | ✅ |
| 2. Data pipeline | ✅ |
| 3. Event log & impact analysis | ✅ |
| 4. Prediction models | ✅ |
| 5. Recommendation engine | ✅ |
| 6. Design direction | ✅ Forecast Office ([samples](design/README.md)) |
| 7. Web application | ✅ |
| 8. Automation & release | ✅ |
| 9. Polish & launch | ✅ [live](https://knkrc.github.io/frontier-pulse/) |

## License

Code: [MIT](LICENSE). Data from third parties keeps its original license. See [docs/DATA_SOURCES.md](docs/DATA_SOURCES.md#attribution).

Frontier Pulse is an independent project. It is not affiliated with OpenRouter, LMArena, Epoch AI or any model provider.
