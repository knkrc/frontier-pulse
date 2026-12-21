<script lang="ts">
  import { resolve } from "$app/paths";
  import { onMount } from "svelte";
  import AdvisoryCard from "#lib/components/AdvisoryCard.svelte";
  import RatingChart from "#lib/components/RatingChart.svelte";
  import { EVENTS, P, isRetired, measuredRank, modelById, type AppModel } from "#lib/data.ts";
  import { USE_CASE_LABELS, fmtCtx, fmtDate, fmtPrice, orgName, pct, surfaceLabel, typeLabel } from "#lib/format.ts";
  import { blendedPrice, recommend, type UseCase } from "#lib/recommender/index.ts";
  import type { PageProps } from "./$types";

  let { data }: PageProps = $props();
  const m = $derived(modelById(data.id) as AppModel);
  const rank = $derived(measuredRank(m.id));
  const base = $derived(m.snapshot_of ? modelById(m.snapshot_of) : undefined);

  // rating history: loaded on demand so the other pages stay light
  let hist = $state<{ dates: string[]; values: (number | null)[] } | null>(null);
  onMount(async () => {
    const h = (await import("#lib/data/model-history.json")).default as unknown as { dates: string[]; models: Record<string, (number | null)[]> };
    hist = { dates: h.dates, values: h.models[m.id] ?? [] };
  });

  const useCases = $derived((Object.keys(USE_CASE_LABELS) as UseCase[])
    .filter((k) => m.use_cases[k] != null)
    .map((k) => ({ k, label: USE_CASE_LABELS[k]!, pct: m.use_cases[k]!, cov: m.use_case_coverage[k] ?? 0 })));
  const strongest = $derived([...useCases].filter((u) => u.k !== "general" && u.k !== "instruction_following").sort((a, b) => b.pct - a.pct).slice(0, 2));

  const events = $derived(EVENTS.filter((e) => e.models.includes(m.id)).sort((a, b) => (a.date < b.date ? 1 : -1)));
  const orgEvents = $derived(EVENTS.filter((e) => e.org === m.org && !e.models.includes(m.id) && e.date <= P.as_of).sort((a, b) => (a.date < b.date ? 1 : -1)).slice(0, 3));
  const signal = $derived(P.org_signals[m.org]);

  const alternatives = $derived(
    recommend(P, { useCases: Object.fromEntries(strongest.map((u) => [u.k, 1])), limit: 6 })
      .ranked.filter((r) => r.model.id !== m.id && r.model.id !== m.snapshot_of).slice(0, 3));

  const yes = (v: boolean | null | undefined) => (v == null ? "unknown" : v ? "yes" : "no");
  const usage = $derived(m.usage_share_28d);
</script>

<svelte:head>
  <title>{m.name} · Frontier Pulse</title>
  <meta name="description" content="{m.name} by {orgName(m.org)}: Usability Index {m.usability.toFixed(1)}, Arena rating, 90-day forecast, use-case strengths and company events." />
  <meta property="og:title" content="{m.name} · Frontier Pulse" />
  <meta property="og:description" content="{m.name} by {orgName(m.org)}: Usability Index {m.usability.toFixed(1)}, Arena rating, 90-day forecast, use-case strengths and company events." />
</svelte:head>

<nav class="crumbs" aria-label="Breadcrumb"><a href={resolve("/models")}>Models</a> / {orgName(m.org)}</nav>

<header class="head">
  <div>
    <div class="eyebrow">{orgName(m.org)}{m.open_weight ? " · open weights" : ""}</div>
    <h1>{m.name}</h1>
    <p class="chips-row">
      {#if isRetired(m)}<span class="chip r">retired</span>{:else}<span class="chip {m.arena_observed ? 'm' : 'p'}">{m.arena_observed ? "measured" : "predicted"}</span>{/if}
      {#if rank}<span class="chip">#{rank} of measured models</span>{/if}
      <span class="chip">{m.status}</span>
      <code class="mono small muted">{m.id}</code>
    </p>
  </div>
  <div class="ui-big">
    <span class="label">Usability Index</span>
    <b>{m.usability.toFixed(1)}</b>
    {#if m.usability_range[1] - m.usability_range[0] >= 0.05}
      <span class="muted small">90% range {m.usability_range[0].toFixed(1)}–{m.usability_range[1].toFixed(1)}</span>
    {:else}
      <span class="muted small">measured directly, no imputation error</span>
    {/if}
  </div>
</header>

{#if m.warnings.length}
  <div class="warnings">
    {#each m.warnings as w (w.title + w.kind)}
      <p class="notice"><b>{w.kind === "retired" ? "Retired" : w.kind === "scheduled" ? "Scheduled" : "Recent"}:</b> {w.title} <span class="muted">({fmtDate(w.date)})</span></p>
    {/each}
  </div>
{/if}
{#if base}<p class="notice">This is a dated snapshot of <a href={resolve("/models/[...id]", { id: base.id })}>{base.name}</a>.</p>{/if}

<div class="stats">
  <div class="stat"><span class="label">Arena rating</span><b>{m.arena_rating.toFixed(0)}</b><span class="small muted">{m.arena_observed ? "measured on LMArena" : `predicted ±${Math.round(1.64 * m.arena_se)}, ${m.arena_source.replace(/^imputed /, "from ").replace(/[()]/g, "")}`}</span></div>
  <div class="stat"><span class="label">Usage share, 28 days</span><b>{usage != null ? pct(usage, 2) : "–"}</b><span class="small muted">{usage != null ? "of OpenRouter tokens" : P.usage_available ? "not in OpenRouter's top models" : "waiting for OpenRouter data"}</span></div>
  <div class="stat"><span class="label">Price per million tokens</span><b>{fmtPrice(blendedPrice(m))}</b><span class="small muted">in {fmtPrice(m.price_in)} · out {fmtPrice(m.price_out)}</span></div>
  <div class="stat"><span class="label">Context</span><b>{fmtCtx(m.context)}</b><span class="small muted">tools {yes(m.tools)} · vision {yes(m.vision)} · reasoning {yes(m.reasoning)}</span></div>
</div>

<div class="cols">
  <section class="card pad">
    <h2>Arena rating and 90-day forecast</h2>
    <p class="sub">Text arena, overall. The shaded cone is the 90% forecast range, from backtests on past leaderboards.</p>
    {#if hist}
      <RatingChart dates={hist.dates} values={hist.values} forecast={m.rating_forecast} />
    {:else}
      <div class="skeleton" aria-hidden="true"></div>
    {/if}
  </section>

  <section class="card pad">
    <h2>Where it's strong</h2>
    <p class="sub">Percentile among current models (100 = best). The solid part of each bar is measured on benchmarks; the hatched part is filled in by the capability model.</p>
    <ul class="uc">
      {#each useCases as u (u.k)}
        <li>
          <span>{u.label}</span>
          <span class="bar" aria-hidden="true"><i style:width={`${u.pct}%`} style:--cov={`${Math.round(u.cov * 100)}%`}></i></span>
          <b>{u.pct.toFixed(0)}</b>
          <span class="sr-only">percentile, {Math.round(u.cov * 100)}% of tasks measured</span>
        </li>
      {/each}
    </ul>
  </section>
</div>

<section>
  <div class="sechead"><h2>Events</h2><p>Decisions in the event log that name this model, then recent ones from {orgName(m.org)}.</p></div>
  {#if events.length}
    <div class="grid3">{#each events as e (e.id)}<AdvisoryCard {e} showSummary />{/each}</div>
  {:else}
    <p class="muted">No logged events name this model.</p>
  {/if}
  {#if signal}
    <div class="risk card pad">
      <h3>{orgName(m.org)}'s track record</h3>
      <p class="sub">Provider risk from the event log, 0–1: recent negative decisions weigh more (half-life 180 days). Used only when you ask the recommender to weigh it.</p>
      <dl>
        {#each Object.entries(signal.risk) as [s, r] (s)}
          <div><dt>{surfaceLabel(s)}</dt><dd><span class="meter"><i style:width={`${r * 100}%`}></i></span><b>{r.toFixed(2)}</b></dd></div>
        {/each}
      </dl>
      {#if orgEvents.length}
        <ul class="recent">
          {#each orgEvents as e (e.id)}<li><time datetime={e.date}>{fmtDate(e.date)}</time> {typeLabel(e.type)}: {e.title}</li>{/each}
        </ul>
      {/if}
      <a href={resolve("/advisories")}>All {orgName(m.org)} events →</a>
    </div>
  {:else}
    <p class="note">{orgName(m.org)} has no events in the log yet. That is not the same as a clean record: the log covers the largest labs most closely.</p>
  {/if}
</section>

{#if alternatives.length}
  <section>
    <div class="sechead"><h2>Alternatives</h2><p>What the recommender suggests for this model's strongest uses ({strongest.map((u) => u.label.toLowerCase()).join(" and ")}).</p></div>
    <div class="grid3">
      {#each alternatives as r (r.model.id)}
        <a class="alt card" href={resolve("/models/[...id]", { id: r.model.id })}>
          <span class="label">{orgName(r.model.org)} · {r.confidenceLabel}</span>
          <b>{r.model.name}</b>
          <span class="small muted">Score {r.score.toFixed(0)} · {fmtPrice(r.blendedPrice)}/M · {fmtCtx(r.model.context)} ctx</span>
        </a>
      {/each}
    </div>
  </section>
{/if}

<style>
  .crumbs { font-size: 13px; color: var(--ink-3); padding-top: 22px; }
  .crumbs a { color: var(--ink-2); }
  .head { display: flex; justify-content: space-between; align-items: end; gap: 24px; padding: 12px 0 18px; flex-wrap: wrap; }
  .head h1 { margin: 10px 0 10px; font-size: 40px; }
  .chips-row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; margin: 0; }
  .ui-big { display: grid; justify-items: end; gap: 2px; }
  .ui-big b { font: 760 56px/1 var(--display); font-stretch: 118%; color: var(--cold); }
  .warnings { display: grid; gap: 8px; margin-bottom: 14px; }
  .notice { margin: 0 0 8px; }
  .stats { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 6px 0 22px; }
  .stat { background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius); padding: 14px 16px; display: grid; gap: 4px; }
  .stat .label { margin: 0; }
  .stat b { font: 500 22px/1.2 var(--mono); }
  .cols { display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 18px; }
  .pad { padding: 18px; }
  .cols section { padding: 18px; }
  h2 { font-size: 19px; }
  .sub { font-size: 12.5px; color: var(--ink-3); margin: 4px 0 12px; }
  .skeleton { height: 220px; border-radius: 8px; background: linear-gradient(90deg, var(--rule-2), var(--surface-2), var(--rule-2)); }
  .uc { list-style: none; margin: 0; padding: 0; display: grid; gap: 9px; }
  .uc li { display: grid; grid-template-columns: 96px 1fr 34px; gap: 10px; align-items: center; font-size: 13.5px; }
  .uc b { font: 500 13px var(--mono); text-align: right; }
  .uc .bar { height: 8px; background: #e7ecf0; border-radius: 4px; overflow: hidden; }
  .uc .bar i { display: block; height: 100%; border-radius: 4px;
    background: linear-gradient(90deg, var(--cold) 0 var(--cov), transparent var(--cov)),
                repeating-linear-gradient(135deg, #8aa5d1 0 3px, #c5d3ea 3px 6px); }
  .grid3 { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .risk { margin-top: 16px; }
  .risk dl { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 12px; margin: 6px 0 12px; }
  .risk dt { font-size: 12.5px; color: var(--ink-2); }
  .risk dd { margin: 4px 0 0; display: flex; align-items: center; gap: 8px; }
  .risk dd b { font: 500 12.5px var(--mono); }
  .meter { flex: 1; height: 6px; background: #e7ecf0; border-radius: 3px; overflow: hidden; }
  .meter i { display: block; height: 100%; background: var(--warm); border-radius: 3px; }
  .recent { margin: 0 0 10px; padding-left: 18px; font-size: 13px; color: var(--ink-2); }
  .recent time { font: 400 11.5px var(--mono); color: var(--ink-3); }
  .alt { display: grid; gap: 4px; padding: 16px; text-decoration: none; color: var(--ink); transition: transform 200ms var(--ease), box-shadow 200ms var(--ease); }
  .alt:hover { transform: translateY(-2px); box-shadow: 0 8px 24px -14px rgba(21, 33, 44, .35); }
  .alt .label { margin: 0; }
  .alt b { font: 700 18px/1.2 var(--display); font-stretch: 112%; }
  @media (max-width: 900px) {
    .stats, .risk dl { grid-template-columns: 1fr 1fr; }
    .cols, .grid3 { grid-template-columns: 1fr; }
    .ui-big { justify-items: start; }
  }
</style>
