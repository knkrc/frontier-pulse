# Model Card

_Generated 2026-12-21 12:10 UTC by `python -m pipeline train` (data as of 2026-12-18). Do not edit by hand._

Frontier Pulse trains five models. Each is checked against simple baselines on data it did not see. Where a model needs OpenRouter usage data that is not loaded yet, this card says so instead of reporting numbers.

> ⚠️ **Usage data not loaded** (no `OPENROUTER_API_KEY`). The adoption and event-impact models are untrained, and the Usability Index uses human preference only (marked *provisional*). Both models are verified on synthetic data in `tests/test_models.py`.

## 1. Capability imputation

Low-rank matrix completion (ALS with a per-model bias) over 578 models × 80 tasks (9,272 observed scores, 20% dense). Benchmarks are rescaled between their random baseline and ceiling, then logit-transformed. Arena ratings are used as they are. Each column is z-scored.

| Evaluation | Model | Row mean | Column mean |
|---|---|---|---|
| 5-fold CV over observed scores (RMSE, z units) | **0.378** (rank 3, λ=3.0) | 0.614 | 1.005 |
| New-model test: 151 recent models reveal 3 scores, predict the other 2712 | **0.506** (Spearman 0.85) | 0.541 | 1.049 |

Use-case scores (coding, math, writing…) average a model's observed or imputed z-scores over the tasks listed in `models/capability.py`.

**Arena rating from benchmarks alone** (a model not on Arena yet; 174 models, 5-fold): RMSE **75 Elo**, bias -10 Elo, Spearman 0.88. This is the uncertainty the app shows for such models.

Least predictable tasks (held-out RMSE): `bench:DeepSWE` 1.45, `bench:Fiction.LiveBench` 1.13, `bench:GDP.pdf` 1.07, `bench:Lech Mazur Writing` 0.99, `bench:CL-bench` 0.86

## 2. Usability Index

0–100. The mean of **adoption** (percentile of 28-day OpenRouter token share) and **preference** (expected Arena win rate against the median current model). The range reflects imputation error when the Arena rating is predicted.

| status | models |
|---|---|
| provisional (preference only) | 170 |


Top 10 today (Arena rating observed):

| model | usability_index | usability_lo | usability_hi | arena_rating |
|---|---|---|---|---|
| openai/gpt-6.3-astra | 65.9 | 65.9 | 65.9 | 1545.2 |
| google/gemini-4-carbon | 64.9 | 64.9 | 64.9 | 1537.4 |
| google/gemini-4-argon | 64.1 | 64.1 | 64.1 | 1530.9 |
| google/gemini-4-neon | 63.1 | 63.1 | 63.1 | 1523.5 |
| anthropic/claude-opus-5.5 | 61.3 | 61.3 | 61.3 | 1510.8 |
| anthropic/claude-fable-5.1 | 61.3 | 61.3 | 61.3 | 1510.7 |
| anthropic/claude-opus-5 | 60.7 | 60.7 | 60.7 | 1506.3 |
| google/gemini-4-hydrogen | 60.7 | 60.7 | 60.7 | 1506.0 |
| meta/muse-wonder | 60.5 | 60.5 | 60.5 | 1504.8 |
| google/gemini-helium | 60.2 | 60.2 | 60.2 | 1502.8 |


Highest predicted, not yet rated on Arena (wide ranges, shown separately in the app):

| model | usability_index | usability_lo | usability_hi | arena_source |
|---|---|---|---|---|
| qwen/qwen4-max | 67.7 | 50.6 | 81.0 | imputed (benchmarks only) |
| openai/gpt-5.5-pro | 67.4 | 50.4 | 80.8 | imputed (benchmarks only) |
| deepseek/deepseek-v4.1-flash-1017 | 65.8 | 48.6 | 79.7 | imputed (benchmarks only) |
| openai/gpt-5.3-codex | 65.4 | 48.1 | 79.4 | imputed (benchmarks only) |
| openai/gpt-5.4-pro | 62.9 | 45.4 | 77.6 | imputed (benchmarks only) |


## 3. Trend forecast

Arena rating 30/60/90 days ahead. The drift is learned on 2024-06 → 2025-08 forecast origins, and the table is scored on later origins. Intervals are empirical (split-conformal) per horizon and model-age bucket.

| h | damped | drift | naive |
|---|---|---|---|
| 30 | 2.25 | 0.86 | 0.85 |
| 60 | 3.33 | 1.13 | 1.13 |
| 90 | 4.43 | 1.45 | 1.44 |


_MAE in Elo points. The damped linear trend extrapolates vote noise and is not used._

Individual ratings barely move. What changes the leaderboard is **new releases**: in 206 historical origins, the #1 model 90 days later was a model not yet released **78%** of the time. The frontier advances about **3.9 Elo/month**.

Who is #1 in 90 days:

| who | p | kind |
|---|---|---|
| new release: google | 0.248 | new release |
| new release: openai | 0.243 | new release |
| new release: anthropic | 0.201 | new release |
| openai/gpt-6.3-astra | 0.195 | incumbent |
| new release: xai | 0.042 | new release |
| new release: deepseek | 0.037 | new release |
| google/gemini-4-carbon | 0.024 | incumbent |
| new release: other | 0.005 | new release |
| google/gemini-4-argon | 0.003 | incumbent |
| anthropic/claude-opus-4.6 | 0.001 | incumbent |


## 4. Adoption forecast (new models)

_Not trained: needs OpenRouter usage data._

## 5. Event impact

_Not trained: needs OpenRouter usage data. Method: random-effects pooling of event-study effects per event type, with empirical-Bayes shrinkage toward the direction-group mean._

## Limitations

- OpenRouter usage reflects developers routing through OpenRouter, not ChatGPT/Claude.ai/Gemini app users or direct API customers.
- Arena ratings measure preference on Arena prompts, which are not representative of every workload.
- Event effects are associations around dated events, flagged for confounders. They are not proven causal effects.
- Imputed capability scores are estimates. The app always marks observed vs predicted values.

