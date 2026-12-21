# Roadmap

Development runs in phases. Each phase ends with a short report and a review before the next one
starts. The README is updated at the end of every phase.

Legend: ✅ done · 🔄 in progress · ⏳ planned

## ✅ Phase 1 — Foundation & data-source audit
- Verified every candidate public data source: access, cost, history depth, license ([DATA_SOURCES.md](DATA_SOURCES.md)).
- Chose the architecture (below), project skeleton, MIT license, README.

## ✅ Phase 2 — Data pipeline
- `python -m pipeline {fetch|build|report|all}`: about 20 s end to end, 23 unit tests.
- Ingesters: OpenRouter catalog (dated snapshots kept in git), OpenRouter Data API daily usage
  (2025-01-01 →), LMArena full history for 6 arenas (text, webdev, vision, search, document, agent;
  1.4 M ratings since 2023), Epoch AI (71 benchmarks, ECI, model metadata).
- **Entity resolution** (`pipeline/resolve.py`) links ~5,000 source spellings to canonical models
  that anchor on OpenRouter IDs. 24 of the arena top 25 are anchored to a callable model. The
  curated aliases are in `data/registry/aliases.yaml`.
- Tidy tables ([data/README.md](../data/README.md)), a JSON export for the app, and an automated
  [data-quality report](DATA_QUALITY.md) whose checks can gate CI.

## ✅ Phase 3 — Event log & impact analysis ("absurd decisions")
- [`events/`](../events/): 35 curated, source-linked events (2025-05 → 2026-12) across 7
  companies and 11 types, with a schema validator and neutral-wording editorial rules.
- `pipeline/detect.py`: machine-detected price changes between catalog snapshots, and announced
  retirements.
- `pipeline/impact.py`: an event study (own-trend counterfactual, placebo-date inference,
  confounder flags). It is checked on simulated data: unbiased, SD 0.03 log points at 5% daily noise.
- First result, arena outcome only: during Anthropic's Aug–Sep 2025 infrastructure bugs, Sonnet 4
  (the most affected model) dropped about 3 Elo (p = 0.01). Opus 4 shows no significant change. The
  result is flagged: Opus 4.1 launched the same day the bug started.
- **Open items:** usage-based impacts need the OpenRouter key. The log is weighted toward Anthropic
  (14 of 35 events), partly because Anthropic's decisions get the most coverage. More Google, xAI,
  Mistral and Chinese-lab events are needed before training the event model.

## ✅ Phase 4 — Prediction models
Code in [`models/`](../models/), trained by `python -m pipeline train`. Results are in the [model card](MODEL_CARD.md).

| Model | Method | Validation |
|-------|--------|------------|
| **Capability imputation** | ALS matrix completion with a per-model bias over 578 models × 80 tasks (benchmarks in logit space, Arena ratings) | 5-fold CV and a "new model reveals 3 scores" test; beats row- and column-mean baselines |
| **Usability Index** | Mean of adoption percentile and Arena expected win rate. Imputed preference carries its measured error (±75 Elo from benchmarks alone) | Observed and predicted models are ranked separately |
| **Trend forecast** | Last value + age-aware drift, with split-conformal intervals. Plus frontier pace and a "who leads in 90 days" outlook that includes unreleased models | Out-of-time backtest. The damped linear trend lost to naive, so it was dropped |
| **Adoption forecast** | Ridge on launch-time features (capability, price, org track record…) | Time-split test against org-prior and global-mean baselines |
| **Event impact** | Random-effects pooling of event-study effects per type, empirical-Bayes shrinkage, substitution analysis | Recovers planted effects on synthetic data |

- **Open item:** adoption and event impact train only once OpenRouter usage data is loaded
  (`OPENROUTER_API_KEY` in `.env`). Until then the Usability Index is marked *provisional*.
- **Finding:** individual Arena ratings barely move (90-day MAE about 1.4 Elo). The leaderboard
  changes through new releases: in 78% of past windows, the #1 model 90 days later had not yet
  been released.

## ✅ Phase 5 — Recommendation engine
- [`web/src/lib/recommender/`](../web/src/lib/recommender/) is a pure TypeScript ranking function that runs in the browser.
  See [RECOMMENDER.md](RECOMMENDER.md).
- **Inputs:** use-case weights, budget, context length, open weights, tools, vision, reasoning,
  excluded providers, and weights for cost, provider risk and prediction uncertainty.
- **Outputs:** a ranked list with strengths and caveats, *best / safe / high-potential / budget*
  picks, the Pareto frontier, and the reason each excluded model was dropped.
- Provider risk comes from the event log (`models/org_signals.py`): time-decayed, per surface, and
  off by default. Companies the log does not cover get a median prior, not zero.
- Tested with Vitest: filters, monotonicity, determinism, and five personas on the real export.

## ✅ Phase 6 — Design direction
- Three working sample pages in [`design/`](../design/README.md), all on the real exported data and
  the real recommender: **A · Forecast Office** (weather bulletin), **B · Telemetry** (patient
  monitor / ECG strip), **C · Night Sky** (price × quality star map).
- All three: one orchestrated motion moment, everything else still; animations off under
  `prefers-reduced-motion`; text contrast ≥ 4.5:1; responsive to 375 px; no console errors.
- **Chosen: A · Forecast Office.** Phase 7 builds the app in this direction. B and C stay in
  `design/` for reference.

## ✅ Phase 7 — Web application
- SvelteKit 3 with `adapter-static`: 176 prerendered pages (7 views + one per model), no server.
  `web/scripts/sync-data.mjs` copies the pipeline exports into the app before every dev run and build.
- Pages: Outlook (90-day leader odds, lab chart, conditions, advisories, quick recommender), Models
  (search, filters, sortable columns), Model detail (rating history + forecast cone, use-case
  percentiles with measured share, events, track record, alternatives), Advisories (event log,
  scheduled changes, provider risk table), Recommend (all recommender options, value map, exclusions),
  Simulator (hypothetical event → provider risk, ranking change, usage effect when trained), Methods.
- `models/app_export.py` writes `data/exports/history.json`: weekly frontier, best rating per lab and
  each current model's rating since 2024. Model histories load on demand, only on model pages.
- The simulator ports the provider-risk formula to TypeScript; a test checks it reproduces the
  pipeline's exported risk for every company. Companies the log doesn't cover start from the median prior.
- Fonts are self-hosted (Fontsource); no third-party requests. Keyboard-operable charts, skip link,
  `aria-sort` on sortable tables, reduced motion respected, responsive to 375 px.

## ✅ Phase 8 — Automation & release
- `ci.yml`: ruff, offline event-log validation (`python -m pipeline check-events`), pytest,
  svelte-check, Vitest and a production build on every push and pull request. No secrets needed.
- `refresh.yml`: weekly (Mondays 06:17 UTC) and on demand. Runs `pipeline all --strict`, so a failed
  data-quality check stops the run before anything is published. Then tests on the new data, commits
  `data/exports`, `data/snapshots` (the catalog history needed for price-change detection) and the
  generated reports, and calls the deploy workflow on that commit.
- `deploy.yml`: builds the site with the repository name as base path and publishes it with the
  official Pages actions. Also runs on pushes that touch `web/` or `data/exports/`.
- `OPENROUTER_API_KEY` is read from a repository secret; the pipeline still runs without it.
- `CONTRIBUTING.md`, issue forms for event reports and data corrections, a pull-request checklist,
  and Dependabot for action versions.

## ✅ Phase 9 — Polish & launch
- Public repo and live site: https://knkrc.github.io/frontier-pulse/
- Lighthouse pass: accessibility issues fixed (labels on the price slider and simulator selects,
  heading order). Performance: stylesheets inlined, the two above-the-fold fonts preloaded, the
  display face cut to the weights and widths in use (90 → 42 KB), exported numbers rounded to five
  significant digits (predictions bundle −32%).
- Styled error page, Open Graph / Twitter share image (`web/static/og.png`, source `design/og.html`),
  canonical links.
- README with live link, GIF and screenshots (`docs/img/`).

## Later
- Connect `OPENROUTER_API_KEY` so the adoption and event-impact models train and the Usability Index
  stops being provisional.
- Broaden the event log beyond the largest labs (it is currently biased toward them).
- Optional Tauri desktop build wrapping the same static site.

## Architecture

```
 public sources ──► pipeline/ (Python)  ──► data/ (Parquet, versioned)
                     ingest · resolve · features
                              │
                              ▼
                     models/ (Python: train + backtest)
                              │  export compact JSON (coefficients, trees, forecasts)
                              ▼
                     web/ (static app, in-browser inference) ──► GitHub Pages  (+ optional Tauri desktop)
                              ▲
          GitHub Actions (weekly cron, free for public repos) drives the whole loop
```

**Zero cost:** every data source is free, compute runs on free GitHub Actions runners, and hosting
is GitHub Pages.
