<script lang="ts">
  import { resolve } from "$app/paths";
  import AdvisoryCard from "#lib/components/AdvisoryCard.svelte";
  import ConditionsTable from "#lib/components/ConditionsTable.svelte";
  import LabChart from "#lib/components/LabChart.svelte";
  import OutlookBars from "#lib/components/OutlookBars.svelte";
  import PickCard from "#lib/components/PickCard.svelte";
  import { AS_OF, P, PAST_EVENTS, measured, predicted } from "#lib/data.ts";
  import { addDays, monthYear } from "#lib/format.ts";
  import { recommend, type UseCase } from "#lib/recommender/index.ts";

  const turnover = P.frontier.turnover_90d;
  const horizon = monthYear(addDays(AS_OF, 90)).split(" ")[0];

  // quick route planner; the full one lives on /recommend
  const UC: [UseCase, string][] = [["coding", "Coding"], ["agents", "Agents"], ["writing", "Writing"], ["reasoning", "Reasoning"], ["math", "Math"], ["multilingual", "Non-English"]];
  const BUDGET: [string, number | null][] = [["Any", null], ["≤ $5", 5], ["≤ $1", 1], ["≤ $0.25", 0.25]];
  let uc = $state<UseCase[]>(["coding", "agents"]);
  let budget = $state<number | null>(null);
  let openWeights = $state(false);
  let weighRisk = $state(false);
  const toggle = (k: UseCase) => (uc = uc.includes(k) ? uc.filter((x) => x !== k) : [...uc, k]);
  const res = $derived(recommend(P, {
    useCases: Object.fromEntries(uc.map((k) => [k, 1])), maxPrice: budget,
    openWeightOnly: openWeights, riskWeight: weighRisk ? 1 : 0,
  }));
</script>

<svelte:head>
  <title>Frontier Pulse · Usability forecasts for frontier AI models</title>
  <meta name="description" content="Which frontier language model is most usable today, who is likely to lead next, and how company decisions change that. Public data, updated weekly." />
  <meta property="og:title" content="Frontier Pulse · Usability forecasts for frontier AI models" />
  <meta property="og:description" content="Which frontier language model is most usable today, who is likely to lead next, and how company decisions change that. Public data, updated weekly." />
</svelte:head>

<div class="hero">
  <div>
    <div class="eyebrow">90-day outlook</div>
    <h1>Who leads the frontier by {horizon}?</h1>
    <p class="lede">Most of the time, the next #1 model hasn't been released yet. These are the odds, from three years of Arena leaderboard history.</p>
    <OutlookBars rows={P.frontier.leader_outlook_90d} />
    <p class="note">In {turnover.n_origins} past 90-day windows, the leader at the end was a new release {Math.round(turnover.p_new_leader * 100)}% of the time.</p>
  </div>
  <LabChart />
</div>

<section>
  <div class="sechead">
    <h2>Current conditions</h2>
    <p>Usability Index, 0–100: how often a model wins on Arena against the median current model{P.usage_available ? ", blended with its share of real usage" : ". Usage share joins once OpenRouter data is loaded"}.</p>
    <a class="more" href={resolve("/models")}>All {measured().length + predicted().length} models →</a>
  </div>
  <ConditionsTable measured={measured(8)} predicted={predicted(3)} />
</section>

<section>
  <div class="sechead">
    <h2>Advisories</h2>
    <p>Recent company decisions from the event log. Level follows severity: advisory, watch, warning.</p>
    <a class="more" href={resolve("/advisories")}>Full event log →</a>
  </div>
  <div class="adv">
    {#each PAST_EVENTS.slice(0, 6) as e (e.id)}<AdvisoryCard {e} />{/each}
  </div>
</section>

<section>
  <div class="sechead">
    <h2>Plan your route</h2>
    <p>Tell us the job. The recommender ranks today's models and says why.</p>
    <a class="more" href={resolve("/recommend")}>More options →</a>
  </div>
  <div class="route">
    <form class="panel" onsubmit={(e) => e.preventDefault()}>
      <fieldset>
        <legend>What it's for</legend>
        <div class="chips">
          {#each UC as [k, l] (k)}<button type="button" aria-pressed={uc.includes(k)} onclick={() => toggle(k)}>{l}</button>{/each}
        </div>
      </fieldset>
      <fieldset>
        <legend>Budget per million tokens</legend>
        <div class="seg">
          {#each BUDGET as [l, v] (l)}<button type="button" aria-pressed={budget === v} onclick={() => (budget = v)}>{l}</button>{/each}
        </div>
      </fieldset>
      <fieldset>
        <legend>Must have</legend>
        <label class="toggle"><input type="checkbox" bind:checked={openWeights} /> Open weights</label>
        <label class="toggle"><input type="checkbox" bind:checked={weighRisk} /> Weigh company track record</label>
      </fieldset>
    </form>
    <div class="picks" aria-live="polite">
      {#key res}
        <div class="pk" style="--i:0"><PickCard kind="Best match" r={res.picks.best} /></div>
        <div class="pk" style="--i:1"><PickCard kind="Safe pick · measured" r={res.picks.safe} /></div>
        <div class="pk" style="--i:2"><PickCard kind="Budget pick" r={res.picks.budget} hint="No cheaper option fits. Every candidate costs more than a quarter of the median." /></div>
      {/key}
    </div>
  </div>
</section>

<style>
  .hero { padding: 44px 0 20px; display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: 48px; align-items: start; }
  .note { margin-top: 14px; }
  .adv { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .route { display: grid; grid-template-columns: 320px minmax(0, 1fr); gap: 20px; }
  .picks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .pk { animation: rise 320ms var(--ease) both; animation-delay: calc(var(--i) * 50ms); }
  @keyframes rise { from { opacity: 0; transform: translateY(6px); } }
  @media (max-width: 900px) {
    .hero, .route, .adv, .picks { grid-template-columns: 1fr; }
    .hero { gap: 28px; }
  }
</style>
