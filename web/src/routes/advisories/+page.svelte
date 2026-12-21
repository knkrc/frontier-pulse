<script lang="ts">
  import AdvisoryCard from "#lib/components/AdvisoryCard.svelte";
  import { AS_OF, EVENTS, IMPACTS, P, PAST_EVENTS, UPCOMING_EVENTS, modelById } from "#lib/data.ts";
  import { EVENT_TYPES, fmtDate, orgName, surfaceLabel, typeLabel } from "#lib/format.ts";
  import { SURFACES } from "#lib/recommender/index.ts";

  let org = $state("");
  let type = $state("");
  let direction = $state<"all" | "neg" | "pos">("all");

  const orgs = [...new Set(EVENTS.map((e) => e.org))].sort((a, b) => orgName(a).localeCompare(orgName(b)));
  const types = [...new Set(EVENTS.map((e) => e.type))].sort((a, b) => typeLabel(a).localeCompare(typeLabel(b)));
  const shown = $derived(PAST_EVENTS.filter((e) =>
    (!org || e.org === org) && (!type || e.type === type) &&
    (direction === "all" || (direction === "neg" ? e.direction < 0 : e.direction > 0))));

  // risk table: companies with any logged negative event, highest API risk first
  const riskRows = Object.entries(P.org_signals).sort((a, b) => b[1].risk.api - a[1].risk.api);
  const counts = (o: string) => EVENTS.filter((e) => e.org === o && e.date <= AS_OF).length;

  // measured impacts on Arena ratings, where the pipeline could compute one
  const measuredImpacts = IMPACTS.filter((i) => i.status === "ok" && i.effect_long != null);
  // one row per affected model ("unit"); arena outcomes are in Elo, usage outcomes in log share
  const impactsOf = (id: string) => measuredImpacts.filter((i) => i.event_id === id);
  const unitName = (u: string | null) => (u ? (modelById(u)?.name ?? u.split("/").pop()) : "");
</script>

<svelte:head>
  <title>Advisories · Frontier Pulse</title>
  <meta name="description" content="A sourced log of AI company decisions that changed price, limits, access or quality, and each company's track record." />
  <meta property="og:title" content="Advisories · Frontier Pulse" />
  <meta property="og:description" content="A sourced log of AI company decisions that changed price, limits, access or quality, and each company's track record." />
</svelte:head>

<div class="pagehead">
  <div class="eyebrow">Event log</div>
  <h1>Advisories</h1>
  <p class="lede">
    {EVENTS.length} decisions by AI companies since {fmtDate(EVENTS.map((e) => e.date).sort()[0]!)}: price changes, limit cuts,
    sudden retirements, quality regressions, outages and policy shifts. Every entry links its public sources.
  </p>
</div>

<section>
  <div class="sechead"><h2>Track record</h2><p>Provider risk per surface, 0–1. Each negative event adds severity × confidence, halving every 180 days. Positive events don't cancel risk: a price cut doesn't undo a surprise retirement.</p></div>
  <div class="tablewrap">
    <table class="data">
      <caption class="sr-only">Provider risk by company and surface</caption>
      <thead><tr><th>Company</th>{#each SURFACES as s (s)}<th>{surfaceLabel(s)}</th>{/each}<th class="num">Events</th></tr></thead>
      <tbody>
        {#each riskRows as [o, sig] (o)}
          <tr>
            <td class="nm"><button class="linkish" type="button" onclick={() => (org = o)}>{orgName(o)}</button></td>
            {#each SURFACES as s (s)}
              <td><span class="risk"><span class="meter"><i style:width={`${sig.risk[s] * 100}%`}></i></span><b>{sig.risk[s].toFixed(2)}</b></span></td>
            {/each}
            <td class="num">{counts(o)}</td>
          </tr>
        {/each}
      </tbody>
    </table>
  </div>
  <p class="note">Companies not in this table have no negative events logged. The log covers the largest labs most closely, so a missing company is not proof of a clean record; the recommender gives them the median risk.</p>
</section>

{#if UPCOMING_EVENTS.length}
  <section>
    <div class="sechead"><h2>Scheduled</h2><p>Announced changes that haven't taken effect yet.</p></div>
    <div class="grid">{#each UPCOMING_EVENTS as e (e.id)}<AdvisoryCard {e} showSummary />{/each}</div>
  </section>
{/if}

<section>
  <div class="sechead"><h2>Log</h2><p>Newest first.</p></div>
  <form class="filters panel" onsubmit={(e) => e.preventDefault()} aria-label="Filter events">
    <label class="field"><span class="label">Company</span>
      <select class="input" bind:value={org}><option value="">All companies</option>{#each orgs as o (o)}<option value={o}>{orgName(o)}</option>{/each}</select>
    </label>
    <label class="field"><span class="label">Type</span>
      <select class="input" bind:value={type}><option value="">All types</option>{#each types as t (t)}<option value={t}>{EVENT_TYPES[t] ?? t}</option>{/each}</select>
    </label>
    <div class="field"><span class="label">Effect on users</span>
      <div class="seg">
        {#each [["all", "All"], ["neg", "Worse"], ["pos", "Better"]] as [k, l] (k)}
          <button type="button" aria-pressed={direction === k} onclick={() => (direction = k as typeof direction)}>{l}</button>
        {/each}
      </div>
    </div>
  </form>
  <p class="count" aria-live="polite">{shown.length} {shown.length === 1 ? "event" : "events"}</p>
  {#if shown.length}
    <div class="grid">
      {#each shown as e (e.id)}
        {const imps = $derived(impactsOf(e.id))}
        <div class="cell">
          <AdvisoryCard {e} showSummary />
          {#if imps.length}
            <div class="impact">
              <span class="label">Measured effect, weeks 2–4</span>
              {#each imps as imp (imp.unit)}
                <p>{unitName(imp.unit)}: <b>{imp.effect_long! >= 0 ? "+" : "−"}{Math.abs(imp.outcome === "arena_rating" ? imp.effect_long! : (imp.pct_long ?? 0) * 100).toFixed(1)}{imp.outcome === "arena_rating" ? " Elo" : "% usage share"}</b>
                  {#if imp.p_long != null}<span class="muted">(placebo p = {imp.p_long.toFixed(2)})</span>{/if}</p>
              {/each}
            </div>
          {/if}
        </div>
      {/each}
    </div>
  {:else}
    <p class="empty">No events match. <button class="linkish" type="button" onclick={() => { org = ""; type = ""; direction = "all"; }}>Clear filters</button></p>
  {/if}
  {#if !measuredImpacts.length}
    <p class="note">Measured effects on usage appear here once the pipeline has OpenRouter usage data.</p>
  {/if}
</section>

<style>
  .grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .cell { display: flex; flex-direction: column; gap: 6px; }
  .impact { font-size: 12.5px; color: var(--ink-2); padding: 0 4px; }
  .impact p { margin: 2px 0 0; }
  .impact .label { margin: 0; }
  .impact b { font-family: var(--mono); font-weight: 500; }
  .filters { display: grid; grid-template-columns: repeat(2, minmax(160px, 1fr)) minmax(220px, 1fr); gap: 14px; align-items: end; margin-bottom: 12px; }
  .filters .label { margin-bottom: 0; }
  .count { font: 400 12px var(--mono); color: var(--ink-3); margin: 0 0 10px; }
  .linkish { all: unset; color: var(--cold); cursor: pointer; font-weight: 600; }
  .linkish:hover { text-decoration: underline; }
  .linkish:focus-visible { outline: 2px solid var(--cold); outline-offset: 2px; }
  .risk { display: flex; align-items: center; gap: 8px; min-width: 120px; }
  .risk b { font: 500 12px var(--mono); }
  .meter { flex: 1; height: 6px; background: #e7ecf0; border-radius: 3px; overflow: hidden; }
  .meter i { display: block; height: 100%; background: var(--warm); border-radius: 3px; }
  @media (max-width: 900px) { .grid, .filters { grid-template-columns: 1fr; } }
</style>
