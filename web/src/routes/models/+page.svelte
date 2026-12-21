<script lang="ts">
  import { resolve } from "$app/paths";
  import UsabilityScale from "#lib/components/UsabilityScale.svelte";
  import { P, isRetired, type AppModel } from "#lib/data.ts";
  import { USE_CASE_LABELS, fmtCtx, fmtDate, fmtPrice, orgName } from "#lib/format.ts";
  import { blendedPrice, type UseCase } from "#lib/recommender/index.ts";

  type SortKey = "usability" | "arena" | "price" | "context" | "released" | "usecase";
  const USE_CASES = Object.keys(USE_CASE_LABELS) as UseCase[];

  let q = $state("");
  // measured first by default, as on the Outlook page: predicted scores have much wider ranges
  let basis = $state<"all" | "measured" | "predicted">("measured");
  let org = $state("");
  let openWeights = $state(false);
  let showRetired = $state(false);
  let useCase = $state<UseCase | "">("");
  let sort = $state<SortKey>("usability");
  let desc = $state(true);

  const orgs = [...new Set(P.models.map((m) => m.org))].sort((a, b) => orgName(a).localeCompare(orgName(b)));

  const value = (m: AppModel, k: SortKey): number | string | null => {
    switch (k) {
      case "usability": return m.usability;
      case "arena": return m.arena_rating;
      case "price": return blendedPrice(m);
      case "context": return m.context;
      case "released": return m.first_seen;
      case "usecase": return useCase ? (m.use_cases[useCase] ?? null) : null;
    }
  };

  const rows = $derived.by(() => {
    const needle = q.trim().toLowerCase();
    const list = P.models.filter((m) =>
      (showRetired || (!isRetired(m) && !m.snapshot_of)) &&
      (basis === "all" || (basis === "measured") === m.arena_observed) &&
      (!org || m.org === org) &&
      (!openWeights || m.open_weight) &&
      (!needle || m.name.toLowerCase().includes(needle) || orgName(m.org).toLowerCase().includes(needle) || m.id.includes(needle)));
    const dir = desc ? -1 : 1;
    return list.sort((a, b) => {
      const va = value(a, sort), vb = value(b, sort);
      if (va == null && vb == null) return b.usability - a.usability;
      if (va == null) return 1;                       // missing values always last
      if (vb == null) return -1;
      return (va < vb ? -1 : va > vb ? 1 : 0) * dir || b.usability - a.usability;
    });
  });

  const lo = $derived(Math.min(...P.models.map((m) => m.usability_range[0])));
  const hi = $derived(Math.max(...P.models.map((m) => m.usability_range[1])));

  function sortBy(k: SortKey) {
    if (sort === k) desc = !desc;
    else { sort = k; desc = k !== "price"; }       // cheapest first is the useful default for price
  }
  const ariaSort = (k: SortKey) => (sort === k ? (desc ? "descending" : "ascending") : "none");
  const arrow = (k: SortKey) => (sort === k ? (desc ? "↓" : "↑") : "");

  function pickUseCase(e: Event) {
    useCase = (e.currentTarget as HTMLSelectElement).value as UseCase | "";
    if (useCase) { sort = "usecase"; desc = true; } else if (sort === "usecase") sort = "usability";
  }
  function reset() { q = ""; basis = "measured"; org = ""; openWeights = false; showRetired = false; useCase = ""; sort = "usability"; desc = true; }
</script>

<svelte:head>
  <title>Models · Frontier Pulse</title>
  <meta name="description" content="Every current language model on Frontier Pulse, ranked by Usability Index, Arena rating, price, context or use case." />
  <meta property="og:title" content="Models · Frontier Pulse" />
  <meta property="og:description" content="Every current language model on Frontier Pulse, ranked by Usability Index, Arena rating, price, context or use case." />
</svelte:head>

<div class="pagehead">
  <div class="eyebrow">Current conditions</div>
  <h1>All models</h1>
  <p class="lede">
    {P.models.filter((m) => !isRetired(m) && !m.snapshot_of).length} current models. Measured ones have an Arena rating (filled dot).
    Switch to <i>Predicted</i> or <i>All</i> to see models whose preference is predicted from benchmarks (hollow dot, wider range).
  </p>
</div>

<form class="filters panel" onsubmit={(e) => e.preventDefault()} aria-label="Filter models">
  <label class="field grow"><span class="label">Search</span><input class="input" type="search" placeholder="Model or company" bind:value={q} /></label>
  <label class="field"><span class="label">Company</span>
    <select class="input" bind:value={org}>
      <option value="">All companies</option>
      {#each orgs as o (o)}<option value={o}>{orgName(o)}</option>{/each}
    </select>
  </label>
  <label class="field"><span class="label">Best at</span>
    <select class="input" value={useCase} onchange={pickUseCase}>
      <option value="">Any use</option>
      {#each USE_CASES as k (k)}<option value={k}>{USE_CASE_LABELS[k]}</option>{/each}
    </select>
  </label>
  <div class="field basis"><span class="label">Basis</span>
    <div class="seg">
      {#each [["all", "All"], ["measured", "Measured"], ["predicted", "Predicted"]] as [k, l] (k)}
        <button type="button" aria-pressed={basis === k} onclick={() => (basis = k as typeof basis)}>{l}</button>
      {/each}
    </div>
  </div>
  <div class="field checks">
    <label class="toggle"><input type="checkbox" bind:checked={openWeights} /> Open weights</label>
    <label class="toggle"><input type="checkbox" bind:checked={showRetired} /> Retired and snapshots</label>
  </div>
</form>

<p class="count" aria-live="polite">{rows.length} {rows.length === 1 ? "model" : "models"}{#if rows.length === 0} · <button class="linkish" type="button" onclick={reset}>Clear filters</button>{/if}</p>

<div class="tablewrap">
  <table class="data">
    <caption class="sr-only">Models, sorted by {sort}</caption>
    <thead>
      <tr>
        <th>#</th>
        <th>Model</th>
        <th aria-sort={ariaSort("usability")}><button type="button" onclick={() => sortBy("usability")}>Usability {arrow("usability")}</button></th>
        {#if useCase}<th class="num" aria-sort={ariaSort("usecase")}><button type="button" onclick={() => sortBy("usecase")}>{USE_CASE_LABELS[useCase]} pct {arrow("usecase")}</button></th>{/if}
        <th class="num hide-s" aria-sort={ariaSort("arena")}><button type="button" onclick={() => sortBy("arena")}>Arena {arrow("arena")}</button></th>
        <th class="num hide-s" aria-sort={ariaSort("price")}><button type="button" onclick={() => sortBy("price")}>$/M tok {arrow("price")}</button></th>
        <th class="num hide-s" aria-sort={ariaSort("context")}><button type="button" onclick={() => sortBy("context")}>Context {arrow("context")}</button></th>
        <th class="num hide-s" aria-sort={ariaSort("released")}><button type="button" onclick={() => sortBy("released")}>First seen {arrow("released")}</button></th>
        <th class="hide-s">Basis</th>
      </tr>
    </thead>
    <tbody>
      {#each rows as m, i (m.id)}
        <tr class={{ dim: isRetired(m) || !!m.snapshot_of }}>
          <td class="rk">{i + 1}</td>
          <td class="nm"><a href={resolve("/models/[...id]", { id: m.id })}>{m.name}</a><small>{orgName(m.org)}{m.open_weight ? " · open weights" : ""}</small></td>
          <td><UsabilityScale value={m.usability} range={m.usability_range} {lo} {hi} predicted={!m.arena_observed} /></td>
          {#if useCase}<td class="num">{m.use_cases[useCase] != null ? m.use_cases[useCase]!.toFixed(0) : "–"}</td>{/if}
          <td class="num hide-s">{m.arena_rating.toFixed(0)}{m.arena_observed ? "" : ` ±${Math.round(1.64 * m.arena_se)}`}</td>
          <td class="num hide-s">{fmtPrice(blendedPrice(m))}</td>
          <td class="num hide-s">{fmtCtx(m.context)}</td>
          <td class="num hide-s">{m.first_seen ? fmtDate(m.first_seen) : "–"}</td>
          <td class="hide-s">
            {#if isRetired(m)}<span class="chip r">retired</span>
            {:else if m.snapshot_of}<span class="chip">snapshot</span>
            {:else}<span class="chip {m.arena_observed ? 'm' : 'p'}">{m.arena_observed ? "measured" : "predicted"}</span>{/if}
          </td>
        </tr>
      {/each}
    </tbody>
  </table>
</div>
<p class="note">Price is blended at three input tokens per output token. Use-case columns are percentiles among current models (100 = best). Ranges are 90% intervals.</p>

<style>
  .filters { display: grid; grid-template-columns: minmax(180px, 2fr) repeat(2, minmax(140px, 1fr)) minmax(220px, 1.4fr) auto; gap: 14px; align-items: end; margin: 8px 0 14px; }
  .filters .label { margin-bottom: 0; }
  .checks { align-self: center; }
  .basis { min-width: 0; }
  .count { font: 400 12px var(--mono); color: var(--ink-3); margin: 0 0 10px; }
  .linkish { all: unset; color: var(--cold); text-decoration: underline; cursor: pointer; }
  tr.dim td { opacity: .62; }
  .note { margin-top: 12px; }
  @media (max-width: 1000px) { .filters { grid-template-columns: 1fr 1fr; } .grow, .basis, .checks { grid-column: 1 / -1; } }
</style>
