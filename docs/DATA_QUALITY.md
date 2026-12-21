# Data Quality Report

_Generated 2026-12-21 11:17 UTC by `python -m pipeline report`. Do not edit by hand._

## Checks

|  | check | detail |
|---|---|---|
| ✅ | canonical IDs are unique | 2756 models |
| ✅ | every source spelling resolved | 0 unresolved |
| ✅ | arena ratings (≥ 100 votes) lie inside their CIs | 0 violations; 24962 low-vote rows not checked |
| ✅ | benchmark scores roughly in [0, 1] | 0 outliers |
| ✅ | ≥ 60 % of the arena top-25 are callable on OpenRouter | 96% |

## Freshness

| source | latest | count | unit |
|---|---|---|---|
| OpenRouter catalog | 2026-12-21 | 1 | snapshots |
| OpenRouter usage | — (no API key yet) | 0 | days |
| LMArena · agent | 2026-12-18 | 64 | leaderboards |
| LMArena · document | 2026-11-30 | 22 | leaderboards |
| LMArena · search | 2026-11-19 | 45 | leaderboards |
| LMArena · text | 2026-12-18 | 262 | leaderboards |
| LMArena · vision | 2026-11-25 | 157 | leaderboards |
| LMArena · webdev | 2026-12-18 | 129 | leaderboards |
| Epoch ECI | 2026-12-17 | 273 | models |


## Tables

| table | rows | columns |
|---|---|---|
| models | 2756 | 21 |
| model_aliases | 5051 | 9 |
| catalog | 446 | 21 |
| usage_daily | 0 | 5 |
| arena_ratings | 1438996 | 13 |
| benchmarks | 6048 | 11 |
| eci | 273 | 11 |

## Entity resolution

How each source spelling was linked to a canonical model. `exact`: same key as an OpenRouter model (after normalisation). `base`: same model once release tags and stage words are dropped. `alias`: curated in `data/registry/aliases.yaml`. `unanchored`: no OpenRouter counterpart (mostly retired or never-listed models).

| source | alias | base | exact | mode | unanchored |
|---|---|---|---|---|---|
| epoch | 0 | 39 | 538 | 0 | 475 |
| epoch_db | 0 | 36 | 151 | 0 | 1980 |
| epoch_eci | 0 | 24 | 117 | 0 | 132 |
| lmarena | 2 | 67 | 339 | 60 | 645 |
| openrouter | 0 | 0 | 446 | 0 | 0 |


## Frontier coverage

The 40 highest-rated models in the text arena and the signals available for each.

| name | canonical_id | open | arena | eci | n_benchmarks | price | usage |
|---|---|---|---|---|---|---|---|
| GPT-6.3 Astra | openai/gpt-6.3-astra | closed | 1545.2 | 174.7 | 17 | $40 |  |
| Gemini 4 Carbon | google/gemini-4-carbon | closed | 1537.4 | 169.1 | 25 | $20 |  |
| Gemini 4 Argon | google/gemini-4-argon | closed | 1530.9 | 166.5 | 29 | $20 |  |
| Gemini 4 Neon | google/gemini-4-neon | closed | 1523.5 | 170.5 | 24 | $15 |  |
| Claude Opus 5.5 | anthropic/claude-opus-5.5 | closed | 1510.8 | 168.2 | 30 | $20 |  |
| Claude Fable 5.1 | anthropic/claude-fable-5.1 | closed | 1510.7 | 166.4 | 32 | $50 |  |
| Claude Opus 5 | anthropic/claude-opus-5 | closed | 1506.3 | 164.4 | 29 | $25 |  |
| Gemini 4 Hydrogen | google/gemini-4-hydrogen | closed | 1506.0 | 165.8 | 22 | $7.5 |  |
| Muse Wonder | meta/muse-wonder | closed | 1504.8 | 161.4 | 20 | $20 |  |
| Gemini Helium | google/gemini-helium | closed | 1502.8 |  | 0 | $7.5 |  |
| Claude Opus 4.6 | anthropic/claude-opus-4.6 | closed | 1501.6 | 156.2 | 33 | $25 |  |
| Gemini 3.8 Flash | google/gemini-3.8-flash | closed | 1499.1 | 158.9 | 29 | $4.125 |  |
| Muse Spark 1.3 | meta/muse-spark-1.3 | closed | 1492.4 | 158.3 | 21 | $4.25 |  |
| mimo-v2.6-pro | xiaomi/mimo-v2.6-pro | open | 1491.7 |  | 5 | $0.87 |  |
| Claude Fable 5 | anthropic/claude-fable-5 | closed | 1491.6 | 164.0 | 31 | $50 |  |
| Claude Opus 4.7 | anthropic/claude-opus-4.7 | closed | 1489.9 | 157.4 | 31 | $25 |  |
| Gemini 3.7 Flash | google/gemini-3.7-flash | closed | 1489.7 | 158.3 | 22 | $3.75 |  |
| Qwen3.8 Max (0902) | qwen/qwen3.8-max-0902 | closed | 1486.3 | 156.0 | 19 | $6 |  |
| Muse Spark 1.2 | meta/muse-spark-1.2 | closed | 1484.5 | 155.1 | 13 | $4.25 |  |
| Gemini 3.5 Flash | google/gemini-3.5-flash | closed | 1483.0 | 155.4 | 26 | $9 |  |
| Claude Fable 5.2 | anthropic/claude-fable-5.2 | closed | 1480.9 | 172.5 | 28 | $40 |  |
| Gemini 3.1 Pro | google/gemini-3.1-pro-preview | closed | 1480.2 | 156.2 | 36 | $12 |  |
| Gemini 3 Pro | google/gemini-3-pro | closed | 1479.8 | 153.0 | 0 |  |  |
| Muse Spark 1.1 | meta/muse-spark-1.1 | closed | 1479.4 | 154.8 | 10 | $4.25 |  |
| Gemini 3.6 Flash | google/gemini-3.6-flash | closed | 1479.3 | 155.1 | 21 | $3.75 |  |
| GLM-5.3 | zai/glm-5.3 | open | 1476.1 | 157.1 | 21 | $1.554 |  |
| Kimi K3 | moonshot/kimi-k3 | open | 1475.2 | 158.5 | 27 | $15.9 |  |
| Muse Spark | meta/muse-spark | closed | 1475.0 | 153.1 | 8 |  |  |
| Qwen3.7-Max | qwen/qwen3.7-max | closed | 1474.6 | 154.5 | 16 | $4.425 |  |
| qwen3.5-max-preview | qwen/qwen3.5-max-preview |  | 1471.2 |  | 0 |  |  |
| GPT-5.5 | openai/gpt-5.5 | closed | 1471.2 | 160.1 | 32 | $30 |  |
| Claude Sonnet 5.5 | anthropic/claude-sonnet-5.5 | closed | 1469.6 | 166.0 | 27 | $10 |  |
| GLM-5.2 | zai/glm-5.2 | open | 1469.4 | 153.1 | 24 | $2.42 |  |
| GLM-5.3-Flash | zai/glm-5.3-flash | open | 1469.4 | 153.7 | 18 | $0.184 |  |
| GPT-5.4 | openai/gpt-5.4 | closed | 1469.0 | 157.8 | 33 | $15 |  |
| ernie-5.1 | baidu/ernie-5.1 | closed | 1467.6 |  | 0 |  |  |
| Gemini 3 Flash | google/gemini-3-flash-preview | closed | 1466.1 | 152.3 | 24 | $3 |  |
| Muse Ember | meta/muse-ember | closed | 1464.8 | 158.3 | 14 | $0.5 |  |
| mimo-v2.5-pro | xiaomi/mimo-v2.5-pro | closed | 1463.8 |  | 5 |  |  |
| GLM-5.1 | zai/glm-5.1 | open | 1462.5 | 150.7 | 15 | $3.036 |  |


## Epoch benchmarks not parsed (24 of 95)

These are listed in `benchmark_metadata.csv`, but the file or score column is missing from the archive. Most are superseded versions.

| benchmark | source_file | score_column |
|---|---|---|
| EBR-bench (before practice) |  |  |
| ScienceQA |  |  |
| GBAEval |  |  |
| BoolQ |  |  |
| CSQA2 |  |  |
| METR |  |  |
| VideoMME |  |  |
| FrontierMath-Erdos |  |  |
| WebDev Arena |  |  |
| Blueprint-Bench 2 |  |  |
| MindCube |  |  |
| SpatialViz-Bench |  |  |
| BTF-3 |  |  |
| AlgoTune |  |  |
| ALE-Bench |  |  |
| Vending-Bench 2 |  |  |
| TextQuests |  |  |
| SWE-bench Pro |  |  |
| GraphWalks |  |  |
| Berkeley Function Calling Leaderboard |  |  |
| HealthBench Professional |  |  |
| SpireClimb (Slay the Spire 1, Ascension 20 Heart) |  |  |
| SpireClimb (Slay the Spire 2, Ascension 10) |  |  |
| Precision Chess |  |  |


## Fuzzy suggestions (review only)

Unanchored names with a close OpenRouter match in the same org. Many are different models (e.g. 1B and 12B sizes). Add true matches to `data/registry/aliases.yaml`.

| source | raw_name | unanchored_id | suggested_id | score |
|---|---|---|---|---|
| lmarena | gemma-2-2b-it | google/gemma-2-2b-it | google/gemma-2-27b-it | 97.6 |
| epoch | gemma-3-1b-it | google/gemma-3-1b-it | google/gemma-3-12b-it | 97.6 |
| epoch_db | Solar Pro | upstage/solar-pro | upstage/solar-pro4 | 97.1 |
| epoch | qwen3.5-2b_none | qwen/qwen3.5-2b | qwen/qwen3.5-27b | 96.8 |
| epoch_db | Gemini 3.6 Flash Image (Nano Banana 2.1) | google/gemini-3.6-flash-image | google/gemini-3.1-flash-image | 96.6 |
| epoch_db | Gemini 3.0 Flash-lite | google/gemini-3.0-flash-lite | google/gemini-3.1-flash-lite | 96.4 |
| epoch | gemini-2.0-flash-lite | google/gemini-2.0-flash-lite | google/gemini-2.5-flash-lite | 96.4 |
| lmarena | qwen2.5-vl-32b-instruct | qwen/qwen2.5-vl-32b-instruct | qwen/qwen2.5-vl-72b-instruct | 96.4 |
| epoch | gemini-3-pro-preview | google/gemini-3-pro-preview | google/gemini-3.1-pro-preview | 96.4 |
| lmarena | Qwen-Max (0919) | qwen/qwen-max | qwen/qwen4-max | 96.3 |
| lmarena | intellect-3 | prime-intellect/intellect-3 | prime-intellect/intellect-4 | 96.3 |
| epoch | qwen3-4b | qwen/qwen3-4b | qwen/qwen3-14b | 96.3 |
| epoch_eci | INTELLECT-1 | prime-intellect/intellect-1 | prime-intellect/intellect-4 | 96.3 |
| epoch | Qwen-14B | qwen/qwen-14b | qwen/qwen3-14b | 96.3 |
| lmarena | claude-sonnet-4-20250514 | anthropic/claude-sonnet-4 | anthropic/claude-sonnet-4.5 | 96.2 |
| lmarena | Mistral Medium 3.1 (2508) | mistral/mistral-medium-3.1 | mistral/mistral-medium-3.5 | 96.2 |
| lmarena | llama-3.2-1b-instruct | meta/llama-3.2-1b-instruct | meta/llama-3.2-3b-instruct | 96.2 |
| lmarena | llama-3-70b-instruct | meta/llama-3-70b-instruct | meta/llama-3.1-70b-instruct | 96.2 |
| lmarena | GPT-4 (0314) | openai/gpt-4 | openai/gpt-4o | 96.0 |
| lmarena | Mistral Medium 3 (2505) | mistral/mistral-medium-3 | mistral/mistral-medium-3.5 | 96.0 |
| epoch | qwen2.5-7b-instruct | qwen/qwen2.5-7b-instruct | qwen/qwen-2.5-72b-instruct | 96.0 |
| lmarena | llama-3-8b-instruct | meta/llama-3-8b-instruct | meta/llama-3.1-8b-instruct | 96.0 |
| lmarena | claude-opus-4-20250514 | anthropic/claude-opus-4 | anthropic/claude-opus-4.1 | 95.8 |
| lmarena | Seed-2.2-turbo | bytedance/seed-2.2-turbo | bytedance/seed-2.1-turbo | 95.8 |
| epoch | mistral-5-0-flash_max | mistral/mistral-5.0-flash | mistral/mistral-5-flash | 95.8 |
| epoch | mistral-5-0-nano_max | mistral/mistral-5.0-nano | mistral/mistral-5-nano | 95.7 |
| lmarena | gemini-2.5-flash | google/gemini-2.5-flash | google/gemini-3.5-flash | 95.7 |
| epoch_db | Qwen3.5-Omni-Flash | qwen/qwen3.5-omni-flash | qwen/qwen3.8-omni-flash | 95.7 |
| lmarena | Gemini 1.5 Flash (002) | google/gemini-1.5-flash | google/gemini-3.5-flash | 95.7 |
| lmarena | deepseek-v3.1 | deepseek/deepseek-v3.1 | deepseek/deepseek-v3.2 | 95.5 |
| epoch_db | Qwen3-Omni-Flash | qwen/qwen3-omni-flash | qwen/qwen3.8-omni-flash | 95.5 |
| lmarena | step-3.5-flash | stepfun/step-3.5-flash | stepfun/step-3.7-flash | 95.5 |
| lmarena | deepseek-v3 | deepseek/deepseek-v3 | deepseek/deepseek-v3.2 | 95.2 |
| lmarena | gemma-3n-e4b-it | google/gemma-3n-e4b-it | google/gemma-3-4b-it | 95.2 |
| epoch | DeepSeek-V2 | deepseek/deepseek-v2 | deepseek/deepseek-v3.2 | 95.2 |
| lmarena | mimo-v2-flash (non-thinking) | xiaomi/mimo-v2-flash | xiaomi/mimo-v2.6-flash | 95.2 |
| lmarena | command-r-plus | cohere/command-r-plus | cohere/command-a-plus | 95.2 |
| epoch_db | GPT-5.4-Cyber | openai/gpt-5.4-cyber | openai/gpt-5.6-cyber | 95.0 |
| epoch | MiniMax-M2.1 | minimax/minimax-m2.1 | minimax/minimax-m2.5 | 95.0 |
| lmarena | mimo-v2.5-pro | xiaomi/mimo-v2.5-pro | xiaomi/mimo-v2.6-pro | 95.0 |

