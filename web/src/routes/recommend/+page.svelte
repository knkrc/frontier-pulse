<script lang="ts">
  import { resolve } from "$app/paths";
  import PickCard from "#lib/components/PickCard.svelte";
  import ValueMap from "#lib/components/ValueMap.svelte";
  import { P, modelById } from "#lib/data.ts";
  import { USE_CASE_LABELS, fmtCtx, fmtPrice, orgName, surfaceLabel } from "#lib/format.ts";
  import { SURFACES, recommend, type Surface, type UseCase } from "#lib/recommender/index.ts";

  const UC = (Object.keys(USE_CASE_LABELS) as UseCase[]).filter((k) => k !== "general");
  const PRICES: (number | null)[] = [0.1, 0.3, 1, 3, 10, 30, null];
  const CONTEXTS: [string, number | null][] = [["Any", null], ["128K", 128_000], ["200K", 200_000], ["1M", 1_000_000]];
  const COST: [string, number][] = [["Not at all", 0], ["Some", 0.3], ["A lot", 1]];
  const RISK: [string, number][] = [["Off", 0], ["Some", 0.5], ["Strong", 1]];
  const UNCERT: [string, number][] = [["Open to it", 0], ["Some", 0.5], ["Strongly", 1]];

  let uc = $state<UseCase[]>(["coding"]);
  let priceIdx = $state(6);
  let minContext = $state<number | null>(null);
  let openWeights = $state(false);
  let tools = $state(false);
  let vision = $state(false);
  let reasoning = $state(false);
  let cost = $state(0.3);
  let risk = $state(0);
  let surface = $state<Surface>("api");
  let uncertainty = $state(0.5);
  let excluded = $state<string[]>([]);

  const orgs = [...new Set(P.models.map((m) => m.org))].sort((a, b) => orgName(a).localeCompare(orgName(b)));
  const toggle = (k: UseCase) => (uc = uc.includes(k) ? uc.filter((x) => x !== k) : [...uc, k]);
  const maxPrice = $derived(PRICES[priceIdx] ?? null);

  const res = $derived(recommend(P, {
    useCases: Object.fromEntries((uc.length ? uc : (["general"] as UseCase[])).map((k) => [k, 1])),
    maxPrice, minContext, openWeightOnly: openWeights, needTools: tools, needVision: vision, needReasoning: reasoning,
    costWeight: cost, riskWeight: risk, surface, uncertaintyWeight: uncertainty, excludeOrgs: excluded, limit: 500,
  }));
  const top = $derived(res.ranked.slice(0, 10));
  const picks = $derived([res.picks.best?.model.id, res.picks.safe?.model.id, res.picks.budget?.model.id].filter((x): x is string => !!x));
  const exclusionSummary = $derived(Object.entries(res.excluded.reduce<Record<string, number>>((acc, e) => {
    const k = e.reason.replace(/\s*\(.*\)$/, "");
    acc[k] = (acc[k] ?? 0) + 1;
    return acc;
  }, {})).sort((a, b) => b[1] - a[1]));
  // bars start 10 points below the lowest score shown, so small differences stay visible
  const scoreMax = $derived(Math.max(1, ...top.map((r) => r.potential)));
  const scoreMin = $derived(Math.max(0, Math.min(...top.map((r) => r.score)) - 10));
  const w = (v: number) => `${Math.max(0, Math.min(1, (v - scoreMin) / (scoreMax - scoreMin || 1))) * 100}%`;
</script>

<svelte:head>
  <title>Recommend · Frontier Pulse</title>
  <meta name="description" content="Tell Frontier Pulse what you need a language model for. It ranks today's models, explains why, and shows the price–quality frontier." />
  <meta property="og:title" content="Recommend · Frontier Pulse" />
  <meta property="og:description" content="Tell Frontier Pulse what you need a language model for. It ranks today's models, explains why, and shows the price–quality frontier." />
</svelte:head>

<div class="pagehead">
  <div class="eyebrow">Plan your route</div>
  <h1>Which model should you use?</h1>
  <p class="lede">Pick the jobs, set your limits and say what matters. The ranking updates as you go, and every pick says why. Nothing leaves your browser.</p>
</div>

<div class="layout">
  <form class="panel controls" onsubmit={(e) => e.preventDefault()} aria-label="Your needs">
    <fieldset>
      <legend>What it's for</legend>
      <div class="chips">{#each UC as k (k)}<button type="button" aria-pressed={uc.includes(k)} onclick={() => toggle(k)}>{USE_CASE_LABELS[k]}</button>{/each}</div>
      {#if !uc.length}<p class="note">Nothing picked: ranking by overall quality.</p>{/if}
    </fieldset>
    <fieldset>
      <legend>Max price per million tokens: <b class="val">{maxPrice == null ? "any" : `≤ ${fmtPrice(maxPrice)}`}</b></legend>
      <input type="range" aria-label="Max price per million tokens" min="0" max={PRICES.length - 1} step="1" bind:value={priceIdx} aria-valuetext={maxPrice == null ? "any price" : `up to ${fmtPrice(maxPrice)}`} />
      <div class="ticks" aria-hidden="true">{#each PRICES as p, i (i)}<span>{p == null ? "any" : fmtPrice(p)}</span>{/each}</div>
    </fieldset>
    <fieldset>
      <legend>Minimum context</legend>
      <div class="seg">{#each CONTEXTS as [l, v] (l)}<button type="button" aria-pressed={minContext === v} onclick={() => (minContext = v)}>{l}</button>{/each}</div>
    </fieldset>
    <fieldset>
      <legend>Must have</legend>
      <label class="toggle"><input type="checkbox" bind:checked={openWeights} /> Open weights</label>
      <label class="toggle"><input type="checkbox" bind:checked={tools} /> Tool calling</label>
      <label class="toggle"><input type="checkbox" bind:checked={vision} /> Image input</label>
      <label class="toggle"><input type="checkbox" bind:checked={reasoning} /> Reasoning mode</label>
    </fieldset>
    <fieldset>
      <legend>How much price matters</legend>
      <div class="seg">{#each COST as [l, v] (l)}<button type="button" aria-pressed={cost === v} onclick={() => (cost = v)}>{l}</button>{/each}</div>
    </fieldset>
    <fieldset>
      <legend>Prefer measured models</legend>
      <div class="seg">{#each UNCERT as [l, v] (l)}<button type="button" aria-pressed={uncertainty === v} onclick={() => (uncertainty = v)}>{l}</button>{/each}</div>
    </fieldset>
    <fieldset>
      <legend>Weigh company track record</legend>
      <div class="seg">{#each RISK as [l, v] (l)}<button type="button" aria-pressed={risk === v} onclick={() => (risk = v)}>{l}</button>{/each}</div>
      {#if risk > 0}
        <label class="field sub"><span class="small muted">How you'll use it</span>
          <select class="input" bind:value={surface}>{#each SURFACES as s (s)}<option value={s}>{surfaceLabel(s)}</option>{/each}</select>
        </label>
      {/if}
    </fieldset>
    <fieldset>
      <details>
        <summary>Exclude companies{excluded.length ? ` (${excluded.length})` : ""}</summary>
        <div class="orgs">
          {#each orgs as o (o)}
            <label class="toggle"><input type="checkbox" value={o} bind:group={excluded} /> {orgName(o)}</label>
          {/each}
        </div>
      </details>
    </fieldset>
  </form>

  <div class="results">
    <h2 class="sr-only">Top picks</h2>
    <div class="picks" aria-live="polite">
      {#key res}
        <div class="pk" style="--i:0"><PickCard kind="Best match" r={res.picks.best} /></div>
        <div class="pk" style="--i:1"><PickCard kind="Safe pick · measured" r={res.picks.safe} hint="No measured model fits. Relax a requirement to see one." /></div>
        <div class="pk" style="--i:2"><PickCard kind="Budget pick" r={res.picks.budget} hint="Nothing fits at a quarter of the median price." /></div>
      {/key}
    </div>
    {#if res.picks.highPotential}
      <p class="notice"><b>High potential:</b> <a href={resolve("/models/[...id]", { id: res.picks.highPotential.model.id })}>{res.picks.highPotential.model.name}</a>
        could rank first (potential score {res.picks.highPotential.potential.toFixed(0)}), but most of its quality is predicted, not measured.</p>
    {/if}

    <section class="card pad">
      <div class="sechead"><h2>Ranking</h2><p>{res.candidates} models meet your requirements. Bar = score; the light tail is what uncertainty and track record took off.</p></div>
      {#if top.length}
        <ol class="rank">
          {#each top as r (r.model.id)}
            <li>
              <a class="nm" href={resolve("/models/[...id]", { id: r.model.id })}>{r.model.name}</a>
              <span class="meta">{orgName(r.model.org)} · {r.confidenceLabel} · {fmtPrice(r.blendedPrice)}/M · {fmtCtx(r.model.context)}{r.paretoOptimal ? " · value frontier" : ""}</span>
              <span class="bar" aria-hidden="true"><i style:width={w(r.score)}></i><u style:width={w(r.potential)}></u></span>
              <b class="sc">{r.score.toFixed(0)}</b>
              <span class="why">
                {#each r.reasons.slice(0, 3) as x (x.text)}<span class={x.kind === "strength" ? "s" : "c"}>{x.text}</span>{/each}
              </span>
            </li>
          {/each}
        </ol>
      {:else}
        <p class="empty">No model meets every requirement. Raise the price limit, lower the context, or drop a must-have.</p>
      {/if}
    </section>

    {#if res.ranked.length > 2}
      <section class="card pad">
        <div class="sechead"><h2>Price against quality</h2><p>For your jobs. The dashed steps are the value frontier: for each price, the best you can get.</p></div>
        <ValueMap ranked={res.ranked} highlight={picks} />
      </section>
    {/if}

    {#if res.excluded.length}
      <details class="card pad excl">
        <summary>{res.excluded.length} models left out, and why</summary>
        <ul>{#each exclusionSummary as [why, n] (why)}<li><b>{n}</b> {why}</li>{/each}</ul>
        <p class="note">Including {res.excluded.slice(0, 6).map((e) => modelById(e.id)?.name ?? e.id).join(", ")}{res.excluded.length > 6 ? "…" : ""}</p>
      </details>
    {/if}
  </div>
</div>

<style>
  .layout { display: grid; grid-template-columns: 320px minmax(0, 1fr); gap: 20px; align-items: start; padding: 8px 0 24px; }
  .controls { position: sticky; top: 12px; max-height: calc(100vh - 24px); overflow: auto; }
  .val { color: var(--ink); font-weight: 500; text-transform: none; letter-spacing: 0; }
  .ticks { display: flex; justify-content: space-between; font: 400 10px var(--mono); color: var(--ink-3); margin-top: 2px; }
  .sub { margin-top: 10px; }
  details summary { cursor: pointer; font-size: 14px; font-weight: 500; }
  .orgs { display: grid; grid-template-columns: 1fr 1fr; gap: 6px 10px; margin-top: 10px; }
  .orgs .toggle + .toggle { margin-top: 0; }
  .orgs .toggle { font-size: 13px; }
  .results { display: grid; gap: 18px; min-width: 0; }
  .picks { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
  .pk { animation: rise 320ms var(--ease) both; animation-delay: calc(var(--i) * 50ms); }
  @keyframes rise { from { opacity: 0; transform: translateY(6px); } }
  .notice { margin: 0; }
  .pad { padding: 18px; }
  .sechead { margin-bottom: 10px; }
  h2 { font-size: 19px; }
  .rank { list-style: none; margin: 0; padding: 0; counter-reset: r; }
  .rank li { display: grid; grid-template-columns: 26px minmax(0, 1fr) 160px 36px; grid-template-areas: "n nm bar sc" "n meta bar sc" "n why why why"; gap: 2px 12px; align-items: center; padding: 11px 0; border-bottom: 1px solid var(--rule-2); }
  .rank li:last-child { border-bottom: 0; }
  .rank li::before { counter-increment: r; content: counter(r); grid-area: n; font: 500 12px var(--mono); color: var(--ink-3); align-self: start; padding-top: 2px; }
  .rank .nm { grid-area: nm; font-weight: 600; color: var(--ink); text-decoration: none; }
  .rank .nm:hover { color: var(--cold); text-decoration: underline; }
  .rank .meta { grid-area: meta; font-size: 12px; color: var(--ink-3); }
  .rank .bar { grid-area: bar; position: relative; height: 8px; background: #e7ecf0; border-radius: 4px; overflow: hidden; }
  .rank .bar i, .rank .bar u { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 4px; transition: width 400ms var(--ease); }
  .rank .bar u { background: var(--cold-soft); }
  .rank .bar i { background: var(--cold); z-index: 1; }
  .rank .sc { grid-area: sc; font: 500 15px var(--mono); text-align: right; }
  .rank .why { grid-area: why; display: flex; flex-wrap: wrap; gap: 2px 14px; font-size: 12.5px; color: var(--ink-2); margin-top: 4px; }
  .why span::before { font-family: var(--mono); margin-right: 5px; }
  .why .s::before { content: "+"; color: var(--good); }
  .why .c::before { content: "!"; color: var(--warm); }
  .excl ul { margin: 10px 0 6px; padding-left: 18px; font-size: 13.5px; color: var(--ink-2); }
  .excl b { font-family: var(--mono); font-weight: 500; }
  @media (max-width: 1000px) {
    .layout { grid-template-columns: 1fr; }
    .controls { position: static; max-height: none; }
    .picks { grid-template-columns: 1fr; }
    .rank li { grid-template-columns: 22px minmax(0, 1fr) 36px; grid-template-areas: "n nm sc" "n meta sc" "n bar bar" "n why why"; }
  }
</style>
