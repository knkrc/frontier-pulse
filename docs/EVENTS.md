# Event Log & Impact Analysis

_Generated 2026-12-21 12:10 UTC by `python -m pipeline events`. Do not edit by hand. The log itself lives in [`events/`](../events/), where the schema and editorial rules are._

## Method

For each event, the outcome series of each affected model (or the org's total for org-wide events) is compared with its own trend fitted over days −56 to −8 before the event. The **abnormal change** is the mean gap between the actual values and that trend over days 0 to 6 (*short*) and days 7 to 27 (*long*). Significance comes from **placebo dates**: the same statistic is computed at a few hundred non-event dates of the same series, and *p* is the share of placebos at least as extreme. Results with a same-org model launch or another event in the window are flagged. These are associations, not proven causal effects.

Outcomes: **usage** = daily share of all OpenRouter tokens (log scale, so the change reads as %). **arena** = text-arena rating, tested only for `quality_regression` events.

> ⚠️ **Usage data not loaded yet** (no `OPENROUTER_API_KEY`). Only arena-rating outcomes are estimated below. Add the key and re-run `python -m pipeline all` then `python -m pipeline events`.

## Summary

| type | events | orgs | mean_severity |
|---|---|---|---|
| access_restriction | 5 | 1 | 1.8 |
| corporate_controversy | 1 | 1 | 3.0 |
| deprecation | 5 | 3 | 2.2 |
| open_weight_release | 1 | 1 | 2.0 |
| outage | 3 | 3 | 2.0 |
| policy_change | 4 | 2 | 1.5 |
| price_decrease | 4 | 3 | 1.8 |
| price_increase | 4 | 2 | 2.5 |
| quality_regression | 3 | 2 | 1.7 |
| rate_limit_cut | 4 | 3 | 2.0 |
| safety_incident | 1 | 1 | 3.0 |


35 curated events · 7 companies · 2025-05-06 → 2026-12-23

## Estimated impacts

| date | event_id | outcome | unit | short | p (short) | long | p (long) | flags |
|---|---|---|---|---|---|---|---|---|
| 2025-09-17 | 2025-09-anthropic-infrastructure-quality-bugs | arena_rating | anthropic/claude-sonnet-4 | -2.4 Elo | **0.01** | -3.5 Elo | **0.01** | same-org launch: anthropic/claude-opus-4.1, anthropic/claude-opus-4-search, anthropic/claude-opus-4.1-search; overlapping event: 2025-08-anthropic-openai-api-access-revoked, 2025-08-anthropic-claude-code-weekly-limits |
| 2025-09-17 | 2025-09-anthropic-infrastructure-quality-bugs | arena_rating | anthropic/claude-opus-4 | +4.1 Elo | 0.07 | +2.8 Elo | 0.17 | same-org launch: anthropic/claude-opus-4.1, anthropic/claude-opus-4-search, anthropic/claude-opus-4.1-search; overlapping event: 2025-08-anthropic-openai-api-access-revoked, 2025-08-anthropic-claude-code-weekly-limits |


<details><summary>35 event × unit pairs without estimable data</summary>

| event_id | outcome | unit | status |
|---|---|---|---|
| 2025-05-google-gemini-2.5-pro-03-25-redirect |  |  | no outcome data |
| 2025-06-anthropic-windsurf-capacity-cut |  |  | no outcome data |
| 2025-06-openai-o3-price-cut |  |  | no outcome data |
| 2025-06-google-gemini-2.5-flash-input-price |  |  | no outcome data |
| 2025-07-xai-grok-antisemitic-posts |  |  | no outcome data |
| 2025-08-anthropic-openai-api-access-revoked |  |  | no outcome data |
| 2025-08-openai-gpt-4o-removed-from-chatgpt |  |  | no outcome data |
| 2025-08-anthropic-claude-code-weekly-limits |  |  | no outcome data |
| 2025-09-anthropic-china-owned-sales-restriction |  |  | no outcome data |
| 2025-09-anthropic-infrastructure-quality-bugs | arena_rating | anthropic/claude-opus-4.1 | insufficient data |
| 2025-10-anthropic-consumer-data-training |  |  | no outcome data |
| 2025-12-google-gemini-api-free-tier-cut |  |  | no outcome data |
| 2026-01-anthropic-third-party-harness-block |  |  | no outcome data |
| 2026-01-openai-gpt-5.2-writing-regression | arena_rating | openai/gpt-5.2 | insufficient data |
| 2026-02-anthropic-third-party-oauth-terms |  |  | no outcome data |
| 2026-02-openai-pentagon-agreement-boycott |  |  | no outcome data |
| 2026-04-anthropic-openclaw-subscription-cutoff |  |  | no outcome data |
| 2026-04-meta-muse-spark-closed-weights |  |  | no outcome data |
| 2026-04-qwen-code-free-tier-ended |  |  | no outcome data |
| 2026-04-anthropic-claude-code-quality-changes |  |  | no outcome data |
| 2026-05-xai-model-retirement-redirect |  |  | no outcome data |
| 2026-05-deepseek-v4-pro-discount-permanent |  |  | no outcome data |
| 2026-07-deepseek-peak-hour-pricing |  |  | no outcome data |
| 2026-07-openai-gpt-5.6-luna-terra-price-cut |  |  | no outcome data |
| 2026-08-anthropic-sonnet-5-price-kept |  |  | no outcome data |
| 2026-08-meta-muse-glimmer-open-weights |  |  | no outcome data |
| 2026-08-anthropic-claude-output-watermark |  |  | no outcome data |
| 2026-08-deepseek-v4-price-increase |  |  | no outcome data |
| 2026-09-openai-outage |  |  | no outcome data |
| 2026-09-anthropic-outage |  |  | no outcome data |
| 2026-09-xai-grok-outage |  |  | no outcome data |
| 2026-09-anthropic-claude-code-weekly-limits-reduced |  |  | no outcome data |
| 2026-12-google-gemini-4-carbon-argon-price-doubling |  |  | no outcome data |
| 2026-12-google-gemini-4-argon-deprecated |  |  | no outcome data |
| 2026-12-openai-gpt-5.6-chatgpt-retirement |  |  | no outcome data |

</details>

## Event log

| date | org | type | severity | confidence | title | sources |
|---|---|---|---|---|---|---|
| 2025-05-06 | google | deprecation | 2 | confirmed | Dated Gemini 2.5 Pro preview endpoint (03-25) re-pointed to the 05-06 model | [1](https://developers.googleblog.com/pt-br/gemini-2-5-pro-io-improved-coding-performance) [2](https://discuss.ai.google.dev/t/urgent-feedback-call-for-correction-a-serious-breach-of-developer-trust-and-stability-update-google-formally-responds-8-days-later/82399) |
| 2025-06-03 | anthropic | access_restriction | 2 | confirmed | Anthropic withdrew most first-party Claude 3.x capacity from Windsurf | [1](https://techcrunch.com/2025/06/03/windsurf-says-anthropic-is-limiting-its-direct-access-to-claude-ai-models) [2](https://techcrunch.com/2025/06/05/anthropic-co-founder-on-cutting-access-to-windsurf-it-would-be-odd-for-us-to-sell-claude-to-openai) |
| 2025-06-10 | openai | price_decrease | 2 | confirmed | o3 API price cut by 80% | [1](https://community.openai.com/t/o3-is-80-cheaper-and-introducing-o3-pro/1284925) [2](https://simonwillison.net/2025/Jun/10/o3-price-drop/) |
| 2025-06-17 | google | price_increase | 2 | confirmed | Gemini 2.5 Flash input price doubled at general availability | [1](https://developers.googleblog.com/en/gemini-2-5-thinking-model-updates/) [2](https://siliconangle.com/2025/06/17/google-updates-gemini-2-5-llm-series-new-entry-level-model-pricing-changes/) |
| 2025-07-08 | xai | safety_incident | 3 | confirmed | Grok account on X posted antisemitic content after a system update | [1](https://techcrunch.com/2025/07/12/xai-and-grok-apologize-for-horrific-behavior) [2](https://www.nbcnews.com/news/us-news/ai-chatbot-grok-issues-apology-antisemitic-posts-rcna218471) |
| 2025-08-01 | anthropic | access_restriction | 1 | reported | Anthropic revoked OpenAI's Claude API access, citing its terms of service | [1](https://www.techcrunch.com/2025/08/02/anthropic-cuts-off-openais-access-to-its-claude-models) |
| 2025-08-07 | openai | deprecation | 3 | confirmed | GPT-5 launch removed GPT-4o and other models from ChatGPT; GPT-4o restored days later | [1](https://www.theregister.com/2025/08/11/openai_tweaks_gpt5_after_user/) [2](https://venturebeat.com/ai/chatgpt-users-dismayed-as-openai-pulls-popular-models-gpt-4o-o3-and-more-enterprise-api-remains-for-now) |
| 2025-08-28 | anthropic | rate_limit_cut | 2 | confirmed | Weekly usage limits added to Claude Pro and Max subscriptions | [1](https://techcrunch.com/2025/07/28/anthropic-unveils-new-rate-limits-to-curb-claude-code-power-users/) |
| 2025-09-05 | anthropic | access_restriction | 2 | confirmed | Sales restricted for entities majority-owned by companies in unsupported regions | [1](https://www.anthropic.com/news/updating-restrictions-of-sales-to-unsupported-regions) [2](https://www.bloomberg.com/news/articles/2025-09-05/anthropic-clamps-down-on-ai-services-for-chinese-owned-firms) |
| 2025-09-17 | anthropic | quality_regression | 2 | confirmed | Three infrastructure bugs intermittently degraded Claude responses (postmortem) | [1](https://www.anthropic.com/engineering/a-postmortem-of-three-recent-issues) |
| 2025-10-08 | anthropic | policy_change | 2 | confirmed | Consumer Claude chats used for training unless users opt out; retention up to five years | [1](https://www.anthropic.com/news/updates-to-our-consumer-terms) [2](https://www.techcrunch.com/2025/08/28/anthropic-users-face-a-new-choice-opt-out-or-share-your-data-for-ai-training/) |
| 2025-12-06 | google | rate_limit_cut | 2 | reported | Gemini API free-tier quotas sharply reduced | [1](https://discuss.ai.google.dev/t/do-they-really-think-we-wouldnt-notice-a-92-free-tier-quota/111262) [2](https://discuss.ai.google.dev/t/clarification-on-gemini-api-free-tier-quota-reduction-and-paid-tier-stability/112941) |
| 2026-01-09 | anthropic | access_restriction | 2 | reported | Server-side checks began blocking third-party tools from using Claude subscription logins | [1](https://venturebeat.com/technology/anthropic-cracks-down-on-unauthorized-claude-usage-by-third-party-harnesses) |
| 2026-01-28 | openai | quality_regression | 1 | confirmed | OpenAI's CEO acknowledged GPT-5.2's writing quality fell short | [1](https://www.techradar.com/ai-platforms-assistants/sam-altman-admits-openai-screwed-up-the-writing-quality-on-chatgpt-5-2-and-promises-future-versions-wont-neglect-it) [2](https://www.searchenginejournal.com/sam-altman-says-openai-screwed-up-gpt-5-2-writing-quality/556321/) |
| 2026-02-19 | anthropic | policy_change | 1 | confirmed | Documentation updated: subscription OAuth tokens may not be used in third-party tools | [1](https://www.theregister.com/2026/02/20/anthropic_clarifies_ban_third_party_claude_access) |
| 2026-02-27 | openai | corporate_controversy | 3 | confirmed | OpenAI's agreement with the US Department of Defense triggered a 'QuitGPT' boycott | [1](https://www.euronews.com/2026/03/02/cancel-chatgpt-ai-boycott-surges-after-openai-pentagon-military-deal) [2](https://www.ktvu.com/news/boycott-movement-against-chatgpt-grows-amid-openais-pentagon-deal) |
| 2026-04-04 | anthropic | access_restriction | 2 | confirmed | Claude subscriptions cut off from third-party agent tools such as OpenClaw | [1](https://www.infoworld.com/article/4154435/anthropic-cuts-openclaw-access-from-claude-subscriptions-offers-credits-to-ease-transition.html) [2](https://venturebeat.com/technology/anthropic-cuts-off-the-ability-to-use-claude-subscriptions-with-openclaw-and) |
| 2026-04-08 | meta | policy_change | 2 | confirmed | Meta launched Muse Spark without open weights, breaking with its Llama approach | [1](https://thenextweb.com/news/meta-muse-spark-msl-first-model) [2](https://www.deeplearning.ai/the-batch/with-muse-spark-meta-pivots-away-from-its-open-weights-llama-strategy) |
| 2026-04-15 | qwen | rate_limit_cut | 2 | confirmed | Alibaba ended the Qwen Code free tier | [1](https://decrypt.co/364501/alibaba-shuts-down-free-tier-qwen-code) [2](https://github.com/QwenLM/qwen-code/issues/3203) |
| 2026-04-23 | anthropic | quality_regression | 2 | confirmed | Three product changes degraded Claude Code quality (postmortem) | [1](https://www.anthropic.com/engineering/april-23-postmortem) |
| 2026-05-15 | xai | deprecation | 2 | confirmed | xAI retired older Grok API models and redirected their calls to Grok 4.3 | [1](https://docs.x.ai/developers/migration/may-15-retirement) [2](https://dev.to/modeldeprecation/your-llm-provider-will-deprecate-your-model-xai-just-gave-9-days-notice-1mnn) |
| 2026-05-22 | deepseek | price_decrease | 1 | confirmed | DeepSeek made its 75% V4-Pro discount permanent (later reversed) | [1](https://www.caixinglobal.com/2026-05-25/deepseek-cuts-flagship-ai-model-prices-by-75-as-funding-round-looms-102447441.html) [2](https://engadget.com/2180062/deepseek-permanently-reduces-the-price-of-its-flagship-v4-model-by-75-percent) |
| 2026-07-01 | deepseek | price_increase | 2 | reported | DeepSeek introduced a peak-hour surcharge on API usage | [1](https://www.scmp.com/tech/big-tech/article/3358868/after-triggering-price-war-deepseek-reverses-course-surcharge-peak-hour-api-use) [2](https://thenextweb.com/news/deepseek-peak-hour-api-surcharge-v4-price-war) |
| 2026-07-30 | openai | price_decrease | 2 | confirmed | GPT-5.6 Luna price cut by 80%, Terra by 20% | [1](https://openai.com/index/advancing-the-price-performance-frontier-with-gpt-5-6) [2](https://axios.com/2026/07/30/openai-cuts-prices-gpt-terra-luna5) |
| 2026-08-10 | anthropic | price_decrease | 2 | confirmed | Claude Sonnet 5 introductory price ($2/$10) made permanent; planned increase cancelled | [1](https://claude.com/changelog/claude-sonnet-5-standard-pricing) |
| 2026-08-10 | meta | open_weight_release | 2 | confirmed | Meta released Muse Glimmer 30B weights under Apache 2.0 | [1](https://aibusiness.com/agentic-ai/meta-reverses-course-with-open-weight-muse-glimmer) [2](https://www.constellationr.com/insights/news/meta-releases-open-weight-muse-glimmer-model-open-muse-spark-12-tap) |
| 2026-08-11 | anthropic | policy_change | 1 | confirmed | Anthropic began watermarking Claude's text output worldwide (EU AI Act Article 50) | [1](https://techcrunch.com/2026/08/11/anthropic-says-it-will-watermark-text-generated-by-its-ai-models/) [2](https://www.theregister.com/ai-and-ml/2026/08/11/anthropic-pledges-to-embed-watermarks-to-help-discern-ai-slop-in-sop-to-eu/5285792) |
| 2026-08-16 | deepseek | price_increase | 3 | confirmed | DeepSeek raised V4 API prices by roughly 1.6× to over 11× | [1](https://fortune.com/2026/08/13/deepseek-increases-prices-for-ai-services-by-multiple-times/) [2](https://www.caixinglobal.com/2026-08-14/deepseek-launches-v4-pro-and-raises-api-prices-by-as-much-as-1100-102473919.html) |
| 2026-09-03 | openai | outage | 2 | confirmed | ChatGPT and Codex unavailable for some users (routing error) | [1](https://decrypt.co/377337/chatgpt-claude-grok-outages-work-without-ai) [2](https://www.eweek.com/news/chatgpt-claude-grok-gemini-outages/) |
| 2026-09-03 | anthropic | outage | 2 | confirmed | Partial outage across Claude.ai, Claude Code, Cowork and the API | [1](https://decrypt.co/377337/chatgpt-claude-grok-outages-work-without-ai) [2](https://androidauthority.com/chatgpt-claude-outage-3707104) |
| 2026-09-03 | xai | outage | 2 | confirmed | Grok down for about 3.5 hours after a data-centre failure | [1](https://engadget.com/2250789/spacexai-apologizes-for-outage-that-affected-grok-and-other-compute-partners/) |
| 2026-09-14 | anthropic | rate_limit_cut | 2 | confirmed | Claude Code weekly limits set 25% above baseline: a 17% cut from the boosted level | [1](https://www.bleepingcomputer.com/news/artificial-intelligence/anthropic-is-cutting-claude-codes-current-weekly-limits-by-17-percent/) [2](https://www.notebookcheck.net/Anthropic-announces-a-25-increase-to-Claude-Code-limits-but-there-s-a-17-catch.1382735.0.html) |
| 2026-12-01 | google | price_increase | 3 | reported | Gemini 4 Carbon and Argon introductory prices ended; rates doubled to $4/$20 | [1](https://www.techtimes.com/articles/331799/20261130/google-gemini-api-price-increase-tuesday-puts-gemini-4-argon-carbons-4-20-neon-costs-25-less.htm) [2](https://tecadmin.net/tips/gemini-4-carbon-price-doubles-december-2026/) |
| 2026-12-15 | google | deprecation | 2 | reported | Gemini 4 Argon deprecated about two months after release; calls routed to Carbon | [1](https://fourweekmba.com/ai-google-retires-gemini-4-argon-63-days-after-its-release/) [2](https://qcode.cc/en/gemini-4-argon-deprecation-december-15) |
| 2026-12-23 | openai | deprecation | 2 | confirmed | GPT-5.6 Sol and Terra scheduled for retirement from ChatGPT and Codex | [1](https://www.androidheadlines.com/2026/11/openai-rolls-out-gpt-6-2-sol-retires-gpt-5-6.html) [2](https://community.openai.com/t/deprecation-notice-upcoming-model-shutdowns-in-2026/1379553/16) |


## Detected from data

Machine-detected from OpenRouter catalog snapshots: price moves ≥ 5% between snapshots, and announced `expiration_date`s. Price history builds up with each weekly snapshot.

| date | canonical_id | or_id | type | field | old | new | rel_change |
|---|---|---|---|---|---|---|---|
| 2026-12-24 | thinking-machines/inkling-small | thinkingmachines/inkling-small | deprecation | expiration_date |  |  |  |
| 2026-12-28 | google/gemini-3-pro-image-preview | google/gemini-3-pro-image-preview | deprecation | expiration_date |  |  |  |
| 2026-12-28 | google/gemini-2.5-pro-preview | google/gemini-2.5-pro-preview | deprecation | expiration_date |  |  |  |
| 2026-12-28 | anthropic/claude-opus-4.1 | anthropic/claude-opus-4.1:batch | deprecation | expiration_date |  |  |  |
| 2026-12-28 | google/gemini-3.1-flash-lite-preview | google/gemini-3.1-flash-lite-preview | deprecation | expiration_date |  |  |  |
| 2026-12-28 | google/gemini-3.1-flash-image-preview | google/gemini-3.1-flash-image-preview | deprecation | expiration_date |  |  |  |
| 2026-12-31 | mistral/codestral-2508 | mistralai/codestral-2508:batch | deprecation | expiration_date |  |  |  |
| 2026-12-31 | mistral/codestral-2508 | mistralai/codestral-2508 | deprecation | expiration_date |  |  |  |
| 2026-12-31 | microsoft/phi-4 | microsoft/phi-4 | deprecation | expiration_date |  |  |  |
| 2027-01-08 | anthropic/claude-opus-4.1 | anthropic/claude-opus-4.1 | deprecation | expiration_date |  |  |  |
| 2027-01-10 | inclusionai/lingsante-3.1-air-vl | inclusionai/lingsante-3.1-air-vl | deprecation | expiration_date |  |  |  |
| 2027-01-13 | openai/gpt-4o | openai/gpt-4o-2024-05-13 | deprecation | expiration_date |  |  |  |
| 2027-01-14 | openai/gpt-4.1-mini | openai/gpt-4.1-mini | deprecation | expiration_date |  |  |  |
| 2027-01-14 | openai/gpt-4.1-mini | openai/gpt-4.1-mini:batch | deprecation | expiration_date |  |  |  |
| 2027-01-20 | openai/gpt-audio | openai/gpt-audio | deprecation | expiration_date |  |  |  |
| 2027-01-20 | openai/gpt-audio-mini | openai/gpt-audio-mini | deprecation | expiration_date |  |  |  |
| 2027-01-26 | moonshot/kimi-k2.5 | moonshotai/kimi-k2.5 | deprecation | expiration_date |  |  |  |
| 2027-01-28 | google/gemini-3.6-flash | google/gemini-3.6-flash:batch | deprecation | expiration_date |  |  |  |
| 2027-01-28 | google/gemini-3.6-flash | google/gemini-3.6-flash | deprecation | expiration_date |  |  |  |
| 2027-01-28 | google/gemini-3.7-flash | google/gemini-3.7-flash:batch | deprecation | expiration_date |  |  |  |
| 2027-01-28 | google/gemini-3.7-flash | google/gemini-3.7-flash | deprecation | expiration_date |  |  |  |
| 2027-02-09 | openai/gpt-5 | openai/gpt-5 | deprecation | expiration_date |  |  |  |
| 2027-02-09 | openai/gpt-5-nano | openai/gpt-5-nano | deprecation | expiration_date |  |  |  |
| 2027-03-15 | google/gemini-2.5-flash-image | google/gemini-2.5-flash-image | deprecation | expiration_date |  |  |  |


