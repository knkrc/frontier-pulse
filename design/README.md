# Design directions (Phase 6)

Three sample pages, each built on the same real data (`data.js`, exported from
`data/exports/predictions.json`, `events.json` and the Arena history) and the real
recommender (`recommender.js`, bundled from `web/src/lib/recommender`). They are
design studies, not the app.

**Chosen direction: A · Forecast Office.** Phase 7 builds the app in this style; B and C are kept for reference.

| Page | Idea | Signature moment |
|------|------|------------------|
| [a-forecast-office.html](a-forecast-office.html) | A weather service for AI: outlooks, current conditions, advisories | A weather-front line splits observed data from forecast; outlook odds for the next #1 model |
| [b-telemetry.html](b-telemetry.html) | A patient monitor: vital signs, channels, alarms | An ECG strip drawn once from three years of real #1-model changes; spike height = Elo gained |
| [c-night-sky.html](c-night-sky.html) | A star map: every model is a star | Price × quality sky that re-arranges per use case; brightness = Usability Index; the frontier as a dotted line |

## Viewing

Browsers block local scripts on `file://` pages in some setups, so serve the folder:

```bash
uv run python -m http.server 5178 --directory design
```

Then open http://localhost:5178/a-forecast-office.html (or `b-…`, `c-…`).

## Rebuilding the sample data

```bash
cd web && npx esbuild src/lib/recommender/index.ts --bundle --format=iife --global-name=FPRec --outfile=../design/recommender.js
```

`data.js` is a snapshot; Phase 7 replaces it with the live exports.
