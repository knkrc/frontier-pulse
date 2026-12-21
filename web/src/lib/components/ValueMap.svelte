<script lang="ts">
  // Price (log) against task quality for every candidate. The stepped line is the value frontier:
  // nothing to its left is both cheaper and better. Top picks are labelled.
  import type { Recommendation } from "../recommender/index.ts";
  import { fmtPrice } from "../format.ts";

  let { ranked, highlight = [] }: { ranked: Recommendation[]; highlight?: string[] } = $props();

  const W = 640, H = 300, m = { l: 40, r: 16, t: 12, b: 34 };
  const priced = $derived(ranked.filter((r) => r.blendedPrice != null && r.blendedPrice > 0));
  const lp = $derived(priced.map((r) => Math.log10(r.blendedPrice!)));
  const lo = $derived(lp.length ? Math.floor(Math.min(...lp)) : -2);
  const hi = $derived(lp.length ? Math.ceil(Math.max(...lp)) : 2);
  const x = (p: number) => m.l + ((Math.log10(p) - lo) / Math.max(1, hi - lo)) * (W - m.l - m.r);
  const y = (q: number) => m.t + (1 - q / 100) * (H - m.t - m.b);
  const frontier = $derived(priced.filter((r) => r.paretoOptimal).sort((a, b) => a.blendedPrice! - b.blendedPrice!));
  const step = $derived(frontier.map((r, i) => `${i ? `H${x(r.blendedPrice!)}V` : `M${x(r.blendedPrice!)},`}${y(r.components.quality)}`).join(""));
  const decades = $derived(Array.from({ length: hi - lo + 1 }, (_, i) => 10 ** (lo + i)));
  const labelled = $derived(priced.filter((r) => highlight.includes(r.model.id)));

  let hover = $state<Recommendation | null>(null);
</script>

<div class="wrapper">
  <svg class="chart" viewBox="0 0 {W} {H}" role="img"
       aria-label="Value map: {priced.length} candidate models by price and quality. {frontier.length} sit on the value frontier, from {frontier[0]?.model.name ?? '–'} to {frontier.at(-1)?.model.name ?? '–'}.">
    <g class="grid">
      {#each [0, 25, 50, 75, 100] as q (q)}<line x1={m.l} x2={W - m.r} y1={y(q)} y2={y(q)} />{/each}
      {#each decades as p (p)}<line x1={x(p)} x2={x(p)} y1={m.t} y2={H - m.b} />{/each}
    </g>
    <g class="axis">
      {#each [0, 25, 50, 75, 100] as q (q)}<text x={m.l - 8} y={y(q) + 3.5} text-anchor="end">{q}</text>{/each}
      {#each decades as p (p)}<text x={x(p)} y={H - m.b + 16} text-anchor="middle">{fmtPrice(p)}</text>{/each}
      <text x={W - m.r} y={H - 2} text-anchor="end">price per million tokens (log) →</text>
    </g>
    <path d={step} fill="none" stroke="var(--cold)" stroke-width="1.5" stroke-dasharray="3 4" />
    {#each priced as r (r.model.id)}
      <!-- svelte-ignore a11y_no_static_element_interactions -->
      <circle cx={x(r.blendedPrice!)} cy={y(r.components.quality)} r={r.paretoOptimal ? 5 : 4}
              class={["pt", { pareto: r.paretoOptimal, pred: r.confidence < 0.5, on: highlight.includes(r.model.id) }]}
              onpointerenter={() => (hover = r)} onpointerleave={() => (hover = null)} />
    {/each}
    {#each labelled as r (r.model.id)}
      <text x={x(r.blendedPrice!) + 8} y={y(r.components.quality) - 7} class="lab">{r.model.name}</text>
    {/each}
  </svg>
  {#if hover}
    <div class="tip" style:left={`min(calc(${(x(hover.blendedPrice!) / W) * 100}% + 12px), calc(100% - 190px))`} style:top={`calc(${(y(hover.components.quality) / H) * 100}% - 10px)`}>
      <div><b>{hover.model.name}</b></div>
      <div>Quality {hover.components.quality.toFixed(0)} · {fmtPrice(hover.blendedPrice)}/M</div>
      <div style="opacity:.75">{hover.paretoOptimal ? "On the value frontier" : "Something cheaper does as well"} · {hover.confidenceLabel}</div>
    </div>
  {/if}
  <p class="legend">
    <span style:--c="var(--cold)">On the value frontier</span>
    <span style:--c="#9fb0c4">Dominated</span>
    <span class="hollow">Hollow: mostly predicted</span>
  </p>
</div>

<style>
  .wrapper { position: relative; }
  .pt { fill: #b9c6d4; stroke: var(--surface); stroke-width: 1.5; transition: r 150ms; }
  .pt.pareto { fill: var(--cold); }
  .pt.pred { fill: var(--surface); stroke: #8d9fb3; }
  .pt.pareto.pred { stroke: var(--cold); }
  .pt.on { stroke: var(--ink); stroke-width: 2; }
  .pt:hover { r: 7; }
  .lab { font: 600 11.5px var(--body); fill: var(--ink); paint-order: stroke; stroke: var(--surface); stroke-width: 4px; stroke-linejoin: round; }
  .legend { margin: 8px 0 0; }
  .legend span::before { height: 8px; width: 8px; border-radius: 50%; }
  .legend .hollow::before { background: transparent; border: 1.5px solid var(--ink-3); box-sizing: border-box; }
</style>
