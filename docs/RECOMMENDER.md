# Recommendation engine

[`web/src/lib/recommender/`](../web/src/lib/recommender/) ranks today's models for a user's needs
and explains each pick. It is a pure TypeScript function over `data/exports/predictions.json`, with
no server, no I/O and no randomness, so the app re-runs it on every slider move.

```ts
import { recommend } from "$lib/recommender";
const result = recommend(predictions, {
  useCases: { coding: 3, agents: 2 },   // relative importance
  maxPrice: 5,                          // $ per million tokens, blended 3:1 input:output
  needTools: true,
  costWeight: 0.3,                      // 0 = ignore price … 1 = price matters as much as quality
  riskWeight: 0,                        // 0 = ignore provider track record … 1 = weigh it fully
  uncertaintyWeight: 0.5,               // 0 = trust predictions … 1 = strongly prefer measured scores
});
```

## How a model is scored

1. **Hard filters:** budget, minimum context, open weights only, tool calling, image input,
   reasoning mode, and excluded providers. Retired models are dropped; a retirement is taken from
   the event log or OpenRouter's `expiration_date`. Dated snapshots (`…-0813`) are hidden when their
   main model is listed.
2. **Components (0–1):**
   - **Quality:** the weighted mean of the chosen use-case percentiles. Use cases combine observed
     and imputed task scores from the capability model.
   - **Usability:** the Usability Index (adoption + human preference).
   - **Value:** the cheapness percentile among the remaining candidates.
3. **Score (0–100):**
   `(quality + 0.35·usability + costWeight·value) / (1.35 + costWeight)`
   − `riskWeight × 15 × provider risk`
   − `uncertaintyWeight × 20 × (1 − confidence)`
4. **Confidence:** 0.7 × the share of the chosen use cases' tasks that were *measured* rather than
   imputed, plus 0.3 if the Arena rating is observed. Labels: *measured* (≥ 0.5),
   *partly predicted* (≥ 0.25) and *mostly predicted*.

## Picks

| Pick | Rule |
|------|------|
| **Best** | Highest score |
| **Safe** | Highest score with confidence ≥ 0.5 |
| **High potential** | Highest score *before* the uncertainty penalty, among low-confidence models, if it beats the safe pick |
| **Budget** | Highest score at ≤ ¼ of the median candidate price |
| **Pareto frontier** | Models that no cheaper model beats on quality |

Every result carries up to three strengths and three caveats, generated from the data. Examples:
"Top 2% in coding", "4× cheaper than the median candidate", "Not rated on Arena yet: preference
predicted (±124 Elo, 90%)", "Scheduled retirement: 2027-01-28", or a provider's latest relevant
event from the log.

## Provider risk

The risk comes from [`models/org_signals.py`](../models/org_signals.py). Each negative event in the
log adds `severity × confidence factor × 0.5^(age / 180 days)` to its company, separately per
surface (API, subscription, consumer app, open weights), and the sum maps to a 0–1 risk. It is a
transparent heuristic, not a trained model, and it is **off by default**.

Two known biases:
- **Coverage.** The log covers 7 companies so far. A company with no logged events gets the
  *median* risk of the covered ones, because "not covered" is not evidence of a clean record.
- **Attention.** Companies whose decisions get more press coverage have more events logged. With
  risk on, this tilts the ranking toward companies that get less coverage (today: Meta and Xiaomi
  for the API). The app shows the events behind every risk caveat so users can judge for themselves.

## Tests

`cd web && npm test` runs [`web/tests/recommender.test.ts`](../web/tests/recommender.test.ts):
- Filters, scoring and picks on a toy dataset.
- Monotonicity: raising the cost weight never lowers a cheaper model's rank.
- Determinism.
- Five personas on the real export: a frontier coder, a startup on a budget, a self-hosting team,
  a long-document analyst and a risk-averse enterprise. Each is checked against its own
  constraints, and the risk-averse persona must get measured models first.

## Not covered yet

- **Speed and latency.** No free public source with a redistributable licence was found (see
  [DATA_SOURCES.md](DATA_SOURCES.md)).
- **Usage-based adoption.** While the OpenRouter key is missing, the Usability Index is
  preference-only and marked *provisional*.
