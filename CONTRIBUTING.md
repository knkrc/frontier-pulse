# Contributing

Thanks for helping. The most useful contributions are corrections: a missing or wrong event,
two names for the same model that were not merged, or a number that looks off.

## Report an AI-company decision

Open an issue with the **Event report** template, or add it yourself:

1. Add an entry to `events/<year>.yaml`. The schema and editorial rules are in
   [events/README.md](events/README.md). Every entry needs at least one public source, a
   neutral one-sentence title, and a short factual summary. No opinions, no speculation.
2. Validate it offline (no downloads, a few seconds):
   ```bash
   uv run python -m pipeline check-events
   ```
3. Open a pull request. CI runs the same check.

Severity and confidence are judgement calls. Pick the lower one when unsure; reviewers may adjust.

## Fix a model-name merge

Sources name the same model differently. If two rows are one model (or one row is two), edit
[data/registry/aliases.yaml](data/registry/aliases.yaml). The rules are in
[data/README.md](data/README.md).

## Code

```bash
uv sync                               # Python ≥ 3.12, https://docs.astral.sh/uv/
uv run python -m pipeline all         # ~2 min; set OPENROUTER_API_KEY in .env for usage data
uv run ruff check pipeline models tests
uv run pytest

cd web && npm install                 # Node ≥ 22.17
npm run dev                           # http://localhost:5173
npm run check && npm test
```

- Keep changes small and focused, with a test where it makes sense.
- Models must beat a simple baseline on held-out data before they reach the app. Report the
  numbers in the pull request.
- The app is static. Nothing may call a server at runtime, and no third-party requests (fonts
  and scripts are self-hosted).
- UI copy is plain English, sentence case.

## Data and licences

Only public data with a licence that allows redistribution. Never scrape a site whose terms
forbid it: OpenRouter data comes from its official Data API only. Contributions are released
under the [MIT licence](LICENSE); event entries and exported data under CC BY 4.0, like the
sources they build on.
