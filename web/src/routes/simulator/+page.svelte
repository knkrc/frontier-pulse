<script lang="ts">
  import { resolve } from "$app/paths";
  import AdvisoryCard from "#lib/components/AdvisoryCard.svelte";
  import { AS_OF, EVENTS, P } from "#lib/data.ts";
  import { LEVELS, USE_CASE_LABELS, orgName, pct, surfaceLabel, typeLabel } from "#lib/format.ts";
  import { SURFACES, recommend, type Surface, type UseCase } from "#lib/recommender/index.ts";
  import { analogues, medianRisk, orgRisk, usageEffect, withRisk, type Hypothetical } from "#lib/simulate.ts";

  // event types and whether they are bad (−1) or good (+1) for users, as logged
  const TYPES = [...new Map(EVENTS.map((e) => [e.type, e.direction])).entries()]
    .sort((a, b) => a[1] - b[1] || typeLabel(a[0]).localeCompare(typeLabel(b[0])));
  // companies with at least one current model, biggest first
  const ORGS = [...new Set(P.models.map((m) => m.org))]
    .sort((a, b) => P.models.filter((m) => m.org === b).length - P.models.filter((m) => m.org === a).length);
  const VERBS: Record<string, string> = {
    price_increase: "raised prices", price_decrease: "cut prices", rate_limit_cut: "cut usage limits",
    rate_limit_increase: "raised usage limits", deprecation: "retired a model", quality_regression: "shipped a quality regression",
    outage: "went down", policy_change: "changed its policies", access_restriction: "restricted access",
    safety_incident: "had a safety incident", corporate_controversy: "got into a controversy", open_weight_release: "released open weights",
  };
  const UC = (["coding", "agents", "writing", "reasoning", "math", "multilingual"] as UseCase[]);

  let org = $state("anthropic");
  let type = $state("price_increase");
  let severity = $state<1 | 2 | 3>(2);
  let surfaces = $state<Surface[]>(["api"]);
  let useCase = $state<UseCase>("coding");

  const direction = $derived(TYPES.find(([t]) => t === type)?.[1] ?? -1);
  const hyp = $derived<Hypothetical>({ org, type, severity, surfaces });
  // companies without logged events start from the recommender's median prior, not from zero
  const covered = $derived(org in P.org_signals);
  const prior = medianRisk(P);
  const before = $derived(covered ? orgRisk(EVENTS, org, AS_OF) : prior);
  const after = $derived(direction < 0 ? orgRisk(EVENTS, org, AS_OF, hyp, covered ? undefined : prior) : before);
  const surface = $derived<Surface>(surfaces.includes("api") ? "api" : (surfaces[0] ?? "api"));

  // the recommender with track record weighed strongly, before and after the hypothetical event
  const needs = $derived({ useCases: { [useCase]: 1 }, riskWeight: 1, surface, limit: 500 });
  const rankBefore = $derived(recommend(covered ? withRisk(P, org, before) : P, needs).ranked);
  const rankAfter = $derived(recommend(withRisk(P, org, after), needs).ranked);
  const posBefore = $derived(new Map(rankBefore.map((r, i) => [r.model.id, i + 1])));
  const rows = $derived(rankAfter.slice(0, 10).map((r, i) => ({ r, now: i + 1, was: posBefore.get(r.model.id) ?? null })));
  const orgBest = $derived.by(() => {
    const b = rankBefore.findIndex((r) => r.model.org === org);
    const a = rankAfter.findIndex((r) => r.model.org === org);
    return b < 0 ? null : { before: b + 1, after: a + 1, name: rankAfter[a]?.model.name ?? "" };
  });

  const usage = $derived(usageEffect(P.event_model, type, severity));
  const past = $derived(analogues(EVENTS, type, AS_OF));
  const pastHere = $derived(past.filter((e) => e.org === org));

  const toggleSurface = (s: Surface) => (surfaces = surfaces.includes(s) ? surfaces.filter((x) => x !== s) : [...surfaces, s]);
</script>

<svelte:head>
  <title>Simulator · Frontier Pulse</title>
  <meta name="description" content="What happens if an AI company raises prices, cuts limits or retires a model? Simulate the effect on provider risk, recommendations and usage." />
  <meta property="og:title" content="Simulator · Frontier Pulse" />
  <meta property="og:description" content="What happens if an AI company raises prices, cuts limits or retires a model? Simulate the effect on provider risk, recommendations and usage." />
</svelte:head>

<div class="pagehead">
  <div class="eyebrow">Event simulator</div>
  <h1>What if {orgName(org)} {VERBS[type] ?? typeLabel(type).toLowerCase()} today?</h1>
  <p class="lede">Pick a company and a decision. The simulator adds it to the event log as if it happened today and shows what changes, with the evidence behind each answer.</p>
</div>

<div class="layout">
  <form class="panel" onsubmit={(e) => e.preventDefault()} aria-label="Hypothetical event">
    <fieldset>
      <legend>Company</legend>
      <select class="input full" aria-label="Company" bind:value={org}>{#each ORGS as o (o)}<option value={o}>{orgName(o)}</option>{/each}</select>
    </fieldset>
    <fieldset>
      <legend>Decision</legend>
      <select class="input full" aria-label="Decision" bind:value={type}>
        <optgroup label="Worse for users">{#each TYPES.filter(([, d]) => d < 0) as [t] (t)}<option value={t}>{typeLabel(t)}</option>{/each}</optgroup>
        <optgroup label="Better for users">{#each TYPES.filter(([, d]) => d > 0) as [t] (t)}<option value={t}>{typeLabel(t)}</option>{/each}</optgroup>
      </select>
    </fieldset>
    <fieldset>
      <legend>Severity</legend>
      <div class="seg">{#each [1, 2, 3] as s (s)}<button type="button" aria-pressed={severity === s} onclick={() => (severity = s as 1 | 2 | 3)}>{LEVELS[s]}</button>{/each}</div>
      <p class="note">Advisory: minor or reversed quickly. Watch: real cost for many users. Warning: breaks products or workflows.</p>
    </fieldset>
    <fieldset>
      <legend>Who it hits</legend>
      {#each SURFACES as s (s)}<label class="toggle"><input type="checkbox" checked={surfaces.includes(s)} onchange={() => toggleSurface(s)} /> {surfaceLabel(s)}</label>{/each}
    </fieldset>
    <fieldset>
      <legend>Rank models for</legend>
      <div class="chips">{#each UC as k (k)}<button type="button" aria-pressed={useCase === k} onclick={() => (useCase = k)}>{USE_CASE_LABELS[k]}</button>{/each}</div>
    </fieldset>
  </form>

  <div class="out">
    <section class="card pad">
      <div class="h"><h2 class="label">1 · Provider risk</h2><span class="chip m">computed</span></div>
      {#if direction > 0}
        <p>Positive decisions don't lower provider risk in this model: a price cut doesn't undo a surprise retirement. {orgName(org)}'s risk stays as it is.</p>
      {:else if !surfaces.length}
        <p class="muted">Pick at least one surface the decision hits.</p>
      {/if}
      <dl class="risk">
        {#each SURFACES as s (s)}
          {const d = $derived(after[s] - before[s])}
          <div class={{ hit: surfaces.includes(s) && direction < 0 }}>
            <dt>{surfaceLabel(s)}</dt>
            <dd>
              <span class="meter"><i class="was" style:width={`${before[s] * 100}%`}></i><i class="now" style:width={`${after[s] * 100}%`}></i></span>
              <b>{before[s].toFixed(2)}{#if d > 0.0005}&nbsp;→&nbsp;{after[s].toFixed(2)}{/if}</b>
            </dd>
          </div>
        {/each}
      </dl>
      {#if !covered}<p class="note">{orgName(org)} has no events in the log, so it starts from the median risk of the companies that do.</p>{/if}
      <p class="note">Same formula as the pipeline: each negative event adds severity × confidence, halving every 180 days; risk = 1 − e^(−sum/4).</p>
    </section>

    <section class="card pad">
      <div class="h"><h2 class="label">2 · Recommendations for {USE_CASE_LABELS[useCase]?.toLowerCase()}, track record weighed strongly ({surfaceLabel(surface)})</h2><span class="chip m">computed</span></div>
      {#if orgBest}
        <p class="headline">
          {#if orgBest.after > orgBest.before}{orgName(org)}'s best model, {orgBest.name}, would drop from <b>#{orgBest.before}</b> to <b>#{orgBest.after}</b>.
          {:else if orgBest.after < orgBest.before}{orgName(org)}'s best model, {orgBest.name}, would rise from <b>#{orgBest.before}</b> to <b>#{orgBest.after}</b>.
          {:else}{orgName(org)}'s best model, {orgBest.name}, would stay at <b>#{orgBest.after}</b>.{/if}
        </p>
      {/if}
      <ol class="moves">
        {#each rows as { r, now, was } (r.model.id)}
          <li class={{ own: r.model.org === org }}>
            <span class="n">{now}</span>
            <a href={resolve("/models/[...id]", { id: r.model.id })}>{r.model.name}</a>
            <span class="muted small">{orgName(r.model.org)}</span>
            <span class={["mv", was == null ? "" : was > now ? "up" : was < now ? "down" : ""]}>
              {#if was == null}new{:else if was > now}▲ {was - now}{:else if was < now}▼ {now - was}{:else}–{/if}
            </span>
          </li>
        {/each}
      </ol>
    </section>

    <section class="card pad">
      <div class="h"><h2 class="label">3 · Effect on usage share</h2><span class="chip {usage.status === 'ok' ? 'm' : 'p'}">{usage.status === "ok" ? "estimated" : "not yet estimable"}</span></div>
      {#if usage.status === "ok"}
        <p class="headline">Past {typeLabel(type).toLowerCase()}s moved the company's usage share by <b>{usage.pct! >= 0 ? "+" : ""}{pct(usage.pct!, 1)}</b> on average in weeks 2–4 (90% range {pct(usage.lo90!, 1)} to {pct(usage.hi90!, 1)}, {usage.nEvents} events).</p>
      {:else}
        <p>Usage effects are pooled from OpenRouter's daily token data, which this build doesn't have yet. Once the pipeline runs with an OpenRouter key, this section estimates the change in usage share with a 90% range.</p>
      {/if}
      <h3>Past {typeLabel(type).toLowerCase()} events: {past.length}{pastHere.length ? `, ${pastHere.length} by ${orgName(org)}` : ""}</h3>
      {#if past.length}
        <div class="grid">{#each past.slice(0, 4) as e (e.id)}<AdvisoryCard {e} />{/each}</div>
        {#if past.length > 4}<p class="note"><a href={resolve("/advisories")}>See all {past.length} in the event log →</a></p>{/if}
      {:else}
        <p class="muted">None logged yet.</p>
      {/if}
    </section>
  </div>
</div>

<style>
  .layout { display: grid; grid-template-columns: 300px minmax(0, 1fr); gap: 20px; align-items: start; padding: 8px 0 24px; }
  .full { width: 100%; }
  .out { display: grid; gap: 16px; min-width: 0; }
  .pad { padding: 18px; }
  .h { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 10px; }
  .h .label { margin: 0; }
  .headline { font-size: 15.5px; margin: 0 0 12px; }
  .headline b { font-family: var(--mono); font-weight: 500; }
  h3 { font-size: 15px; margin: 18px 0 10px; }
  .risk { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 6px 0 10px; }
  .risk dt { font-size: 12.5px; color: var(--ink-2); }
  .risk .hit dt { color: var(--ink); font-weight: 600; }
  .risk dd { margin: 4px 0 0; display: grid; gap: 4px; }
  .risk b { font: 500 12.5px var(--mono); }
  .meter { position: relative; height: 8px; background: #e7ecf0; border-radius: 4px; overflow: hidden; }
  .meter i { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 4px; transition: width 500ms var(--ease); }
  .meter .now { background: repeating-linear-gradient(135deg, var(--warm) 0 3px, #e08a7b 3px 6px); }
  .meter .was { background: var(--warm); z-index: 1; }
  .moves { list-style: none; margin: 0; padding: 0; }
  .moves li { display: grid; grid-template-columns: 26px minmax(0, auto) 1fr 60px; gap: 10px; align-items: baseline; padding: 7px 0; border-bottom: 1px solid var(--rule-2); }
  .moves li:last-child { border-bottom: 0; }
  .moves li.own { background: linear-gradient(90deg, var(--warm-soft), transparent); }
  .moves .n { font: 500 12px var(--mono); color: var(--ink-3); text-align: right; }
  .moves a { font-weight: 600; color: var(--ink); text-decoration: none; }
  .moves a:hover { color: var(--cold); text-decoration: underline; }
  .mv { font: 500 12px var(--mono); text-align: right; color: var(--ink-3); }
  .mv.up { color: var(--good); }
  .mv.down { color: var(--warm); }
  .grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 12px; }
  @media (max-width: 1000px) {
    .layout { grid-template-columns: 1fr; }
    .risk { grid-template-columns: 1fr 1fr; }
    .grid { grid-template-columns: 1fr; }
  }
</style>
