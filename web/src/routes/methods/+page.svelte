<script lang="ts">
  import { AS_OF, EVENTS, P, REPO_URL, eventModelReady } from "#lib/data.ts";
  import { fmtDate } from "#lib/format.ts";

  const imputedSe = P.models.find((m) => m.arena_source === "imputed (benchmarks only)")?.arena_se ?? null;
  const t = P.frontier.turnover_90d;
  const doc = (path: string) => `${REPO_URL}/blob/main/${path}`;
</script>

<svelte:head>
  <title>Methods · Frontier Pulse</title>
  <meta name="description" content="How Frontier Pulse measures usability, forecasts the frontier, recommends models and estimates the effect of company decisions." />
  <meta property="og:title" content="Methods · Frontier Pulse" />
  <meta property="og:description" content="How Frontier Pulse measures usability, forecasts the frontier, recommends models and estimates the effect of company decisions." />
</svelte:head>

<div class="pagehead">
  <div class="eyebrow">Methods</div>
  <h1>How the forecast is made</h1>
  <p class="lede">Public data in, plain models out, and every number checked against a simple baseline on data the model didn't see. This build uses data up to {fmtDate(AS_OF)}.</p>
</div>

<div class="prose">
  <nav class="toc card" aria-label="On this page">
    <a href="#data">Data</a><a href="#usability">Usability Index</a><a href="#capability">Capability</a><a href="#forecast">Forecasts</a>
    <a href="#events">Events</a><a href="#recommender">Recommender</a><a href="#limits">Limits</a>
  </nav>

  <h2 id="data">Data</h2>
  <p>Four public sources, all CC BY 4.0, plus one we keep ourselves:</p>
  <ul>
    <li><b>LMArena</b> leaderboard history: human preference votes, as Elo-style ratings per model and category.</li>
    <li><b>Epoch AI</b> benchmark hub: scores on about 70 benchmarks, from coding to math to long-context.</li>
    <li><b>OpenRouter</b> rankings: daily token volume per model, which is the closest public signal of real use{P.usage_available ? "" : " (not loaded in this build)"}.</li>
    <li><b>OpenRouter</b> model catalog: prices, context length, tool and image support, release and retirement dates.</li>
    <li><b>The event log</b>: {EVENTS.length} company decisions, each with public sources. Price changes, limit cuts, retirements, quality regressions, outages and policy changes.</li>
  </ul>
  <p>Model names differ between sources. A resolver maps them to one ID per model, with every merge listed in the repository so it can be checked.</p>

  <h2 id="usability">Usability Index</h2>
  <p>A score from 0 to 100, the average of two things:</p>
  <ul>
    <li><b>Adoption</b>: the model's percentile in 28-day token share on OpenRouter. People keep using what works.</li>
    <li><b>Preference</b>: the expected Arena win rate against the median current model. People pick it in blind tests.</li>
  </ul>
  <p>{P.usage_available ? "Both parts are in this build." : "Usage data isn't in this build, so the index is preference only and marked provisional."}
    When a model has no Arena rating yet, its rating is predicted from benchmarks
    {#if imputedSe}(typical error about ±{Math.round(1.64 * imputedSe)} Elo at 90%){/if}.
    Those models are drawn with a hollow dot and listed apart from the measured ones.</p>

  <h2 id="capability">Capability by use case</h2>
  <p>No model is tested on every benchmark. Low-rank matrix completion fills the gaps: models that score alike on the tasks they share tend to score alike on the rest. Each use case (coding, math, writing…) averages a fixed set of tasks, and the app shows how much of it was measured rather than filled in.</p>
  <p>The method is validated two ways: cross-validation over known scores, and a "new model" test that hides all but three scores of recent models. It beats the per-model average on both.</p>

  <h2 id="forecast">Forecasts</h2>
  <h3>Ratings in 30, 60 and 90 days</h3>
  <p>A model's Arena rating barely moves once it settles. The forecast is its latest rating plus a small drift learned by model age, with a 90% range from how wrong the same method was on past leaderboards (split-conformal intervals). A trend line that extrapolates was tried and lost to "no change", so it isn't used.</p>
  <h3>Who leads in 90 days</h3>
  <p>The leaderboard changes through new releases. In {t.n_origins} past 90-day windows, the leader at the end was a model not yet released at the start {Math.round(t.p_new_leader * 100)}% of the time. The outlook splits that share among labs by how often each produced a new leader, and gives the rest to today's models by their forecast ranges. The frontier has risen about {P.frontier.elo_per_month.toFixed(1)} Elo a month over the last year.</p>
  <h3>Adoption of new models</h3>
  <p>A regularised regression predicts a new model's usage share after 4 and 12 weeks from its capability, price, open weights, context, and its lab's track record. {P.usage_available ? "" : "It trains once usage data is loaded."}</p>

  <h2 id="events">Company decisions</h2>
  <p>Each logged event gets an event study: the model's usage share (or, for quality regressions, its Arena rating) after the event is compared with what its own trend and its rivals predicted, and with the same calculation on random dates (placebo test). Effects of each event type are pooled across events with a random-effects meta-analysis, shrunk toward the average for good or bad news when there are few events.</p>
  <p>{eventModelReady ? "The pooled effects are in this build and drive the simulator's usage estimate." : "Pooled usage effects need OpenRouter data; until then the simulator shows provider risk and ranking changes, which don't."}</p>
  <p><b>Provider risk</b> is a transparent formula, not a trained model: each negative event adds severity × confidence, and that weight halves every 180 days. Risk = 1 − e<sup>−sum/4</sup>, per surface (API, subscription, consumer app, open weights). Positive events don't cancel it.</p>

  <h2 id="recommender">Recommender</h2>
  <p>Runs in your browser. Hard requirements filter first (price, context, open weights, tools, image input). The score mixes task quality, the Usability Index and value for money with the weights you choose, then subtracts two penalties you control: how much of the model's quality is predicted rather than measured, and its company's track record. Every pick lists its strengths and caveats; models left out are listed with the reason.</p>

  <h2 id="limits">Limits</h2>
  <ul>
    <li>OpenRouter traffic is developers using an API router. It is not ChatGPT, Claude.ai or Gemini app usage.</li>
    <li>Arena measures preference in short chats. It favours style and says little about long agentic work.</li>
    <li>The event log covers the largest labs most closely. A company with few logged events is not necessarily more reliable, so the recommender gives uncovered companies the median risk.</li>
    <li>Benchmarks leak into training data. The capability model inherits any contamination in the scores.</li>
    <li>All of this describes the past. Labs change course; check the dates.</li>
  </ul>

  <h2 id="more">Source and details</h2>
  <p>
    Code, data pipeline and tests are on <a href={REPO_URL}>GitHub</a> under the MIT license. The
    <a href={doc("docs/MODEL_CARD.md")}>model card</a> has this week's validation numbers,
    <a href={doc("docs/DATA_SOURCES.md")}>data sources</a> the attribution, and
    <a href={doc("docs/EVENTS.md")}>the event log</a> every entry with its sources. Corrections to the log are welcome as pull requests.
  </p>
</div>

<style>
  .prose { padding-bottom: 24px; }
  .toc { display: flex; flex-wrap: wrap; gap: 6px 18px; padding: 12px 16px; font-size: 13.5px; font-weight: 500; margin: 8px 0 8px; }
  .toc a { text-decoration: none; }
  .toc a:hover { text-decoration: underline; }
  .prose h2 { scroll-margin-top: 16px; }
  .prose ul { padding-left: 20px; }
  .prose li { margin: 4px 0; }
</style>
