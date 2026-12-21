<script lang="ts">
  // Best text-Arena rating per lab, weekly, with today's front and the frontier's 12-month pace
  // projected 90 days ahead. Hover (or focus + arrow keys) shows that week's values.
  import { HISTORY, P, AS_OF } from "../data.ts";
  import { orgName, shortDate, addDays } from "../format.ts";
  import { reducedMotion } from "../motion.ts";
  import { onMount } from "svelte";

  let { since = "2025-06-01", orgs = ["openai", "google", "anthropic"] }: { since?: string; orgs?: string[] } = $props();

  const COLORS: Record<string, string> = { openai: "var(--s1)", google: "var(--s2)", anthropic: "var(--s3)" };
  const W = 640, H = 300, m = { l: 40, r: 74, t: 14, b: 26 };

  const start = $derived(Math.max(0, HISTORY.dates.findIndex((d) => d >= since)));
  const dates = $derived(HISTORY.dates.slice(start));
  const t = (d: string) => new Date(`${d}T00:00:00Z`).getTime();
  const end = addDays(AS_OF, 90);
  const pace = P.frontier.elo_per_month, top = P.frontier.current_top;
  const topEnd = top + (pace * 90) / 30.44;

  const vals = $derived(orgs.flatMap((o) => (HISTORY.orgs[o] ?? []).slice(start)).filter((v): v is number => v != null));
  const STEP = $derived(Math.max(...vals, topEnd) - Math.min(...vals) > 160 ? 40 : 20);
  const y0 = $derived(Math.floor((Math.min(...vals) - 5) / STEP) * STEP);
  const y1 = $derived(Math.ceil((Math.max(topEnd, ...vals) + 5) / STEP) * STEP);
  const x = (d: string) => m.l + ((t(d) - t(dates[0]!)) / (t(end) - t(dates[0]!))) * (W - m.l - m.r);
  const y = (v: number) => m.t + (1 - (v - y0) / (y1 - y0)) * (H - m.t - m.b);

  const yTicks = $derived(Array.from({ length: (y1 - y0) / STEP + 1 }, (_, i) => y0 + i * STEP));
  const xTicks = $derived.by(() => {
    const out: string[] = [];
    const s = new Date(`${dates[0]}T00:00:00Z`);
    let d = new Date(Date.UTC(s.getUTCFullYear(), Math.ceil((s.getUTCMonth() + 1) / 3) * 3, 1));
    while (d.getTime() <= t(end)) {
      out.push(d.toISOString().slice(0, 10));
      d = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 3, 1));
    }
    return out;
  });
  const tickLabel = (d: string) =>
    new Date(`${d}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" }).replace(" ", " '");

  const series = $derived(orgs.map((o) => {
    const pts = (HISTORY.orgs[o] ?? []).slice(start).map((v, i) => (v == null ? null : ([x(dates[i]!), y(v)] as const)));
    let d = "";
    pts.forEach((p, i) => { if (p) d += `${d && pts[i - 1] ? "L" : "M"}${p[0].toFixed(1)},${p[1].toFixed(1)}`; });
    const last = pts.filter((p) => p !== null).at(-1);
    return { org: o, d, last, color: COLORS[o] ?? "var(--ink-2)" };
  }));
  // end labels, nudged apart so they never overlap
  const labels = $derived.by(() => {
    const ls = series.filter((s) => s.last).map((s) => ({ org: s.org, x: s.last![0] + 6, y: s.last![1] + 4 })).sort((a, b) => a.y - b.y);
    for (let i = 1; i < ls.length; i++) if (ls[i]!.y - ls[i - 1]!.y < 13) ls[i]!.y = ls[i - 1]!.y + 13;
    return ls;
  });

  let drawn = $state(false);
  let paths: SVGPathElement[] = $state([]);
  let lens = $state<number[]>([]);
  onMount(() => {
    lens = paths.map((p) => p?.getTotalLength() ?? 0);
    if (reducedMotion()) drawn = true;
    else requestAnimationFrame(() => requestAnimationFrame(() => (drawn = true)));
  });

  // hover / keyboard
  let hover = $state<number | null>(null);
  let svgEl: SVGSVGElement;
  function nearest(px: number) {
    let best = 0, dist = Infinity;
    dates.forEach((d, i) => { const dd = Math.abs(x(d) - px); if (dd < dist) { dist = dd; best = i; } });
    return best;
  }
  function onMove(ev: PointerEvent) {
    const r = svgEl.getBoundingClientRect();
    const px = ((ev.clientX - r.left) * W) / r.width;
    hover = px > x(AS_OF) + 4 ? null : nearest(px);
  }
  function onKey(ev: KeyboardEvent) {
    if (ev.key !== "ArrowLeft" && ev.key !== "ArrowRight") return;
    ev.preventDefault();
    const i = hover ?? dates.length - 1;
    hover = Math.max(0, Math.min(dates.length - 1, i + (ev.key === "ArrowRight" ? 1 : -1)));
  }
  const desc = $derived(`Best text-Arena rating per lab since ${shortDate(dates[0]!)}. Today's top rating is ${top.toFixed(0)}; at the 12-month pace of ${pace.toFixed(1)} Elo per month the frontier would reach about ${topEnd.toFixed(0)} in 90 days.`);
</script>

<figure class="chartcard">
  <figcaption>
    <h2>Best Arena rating per lab</h2>
    <p class="sub">Text arena, overall, weekly. The blue line marks today; the dashed line extends the frontier's 12-month pace.</p>
    <div class="legend">
      {#each series as s (s.org)}<span style:--c={s.color}>{orgName(s.org)}</span>{/each}
      <span style:--c="var(--ink-3)" class="dash">Frontier pace</span>
    </div>
  </figcaption>
  <!-- The chart is keyboard-operable (arrow keys move the readout); its label carries the summary. -->
  <!-- svelte-ignore a11y_no_noninteractive_tabindex, a11y_no_noninteractive_element_interactions -->
  <svg bind:this={svgEl} class="chart" viewBox="0 0 {W} {H}" role="img" aria-label={desc} tabindex="0"
       onpointermove={onMove} onpointerleave={() => (hover = null)} onkeydown={onKey} onblur={() => (hover = null)}>
    <g class="grid">
      {#each yTicks as v (v)}<line x1={m.l} x2={W - m.r} y1={y(v)} y2={y(v)} />{/each}
    </g>
    <g class="axis">
      {#each yTicks as v (v)}<text x={m.l - 8} y={y(v) + 3.5} text-anchor="end">{v}</text>{/each}
      {#each xTicks as d (d)}<text x={x(d)} y={H - 6} text-anchor="middle">{tickLabel(d)}</text>{/each}
    </g>
    <rect x={x(AS_OF)} y={m.t} width={x(end) - x(AS_OF)} height={H - m.t - m.b} fill="var(--warm-soft)" />
    <line x1={x(AS_OF)} x2={x(AS_OF)} y1={m.t} y2={H - m.b} stroke="var(--cold)" stroke-width="1.5" />
    <text x={x(AS_OF) + 6} y={m.t + 10} class="today">today</text>
    <text x={x(AS_OF) + 6} y={H - m.b - 8} class="fc">forecast</text>
    {#each series as s, i (s.org)}
      <path bind:this={paths[i]} d={s.d} class="line" stroke={s.color}
            style:stroke-dasharray={lens[i] ? lens[i] : undefined}
            style:stroke-dashoffset={lens[i] ? (drawn ? 0 : lens[i]) : undefined}
            style:transition-delay={`${i * 140}ms`} />
    {/each}
    {#each labels as l (l.org)}<text x={l.x} y={l.y} class="end">{orgName(l.org)}</text>{/each}
    <path d="M{x(AS_OF)},{y(top)}L{x(end)},{y(topEnd)}" class="line" stroke="var(--ink-3)" stroke-dasharray="4 5" />
    <text x={x(end) + 6} y={y(topEnd) + 4} class="pace">+{pace.toFixed(1)}/mo</text>
    {#if hover != null}
      <line x1={x(dates[hover]!)} x2={x(dates[hover]!)} y1={m.t} y2={H - m.b} stroke="var(--ink-3)" opacity=".6" />
      {#each series as s (s.org)}
        {const v = $derived(HISTORY.orgs[s.org]?.[start + hover])}
        {#if v != null}<circle cx={x(dates[hover]!)} cy={y(v)} r="3.5" fill={s.color} stroke="var(--surface)" stroke-width="1.5" />{/if}
      {/each}
    {/if}
  </svg>
  {#if hover != null}
    <div class="tip" style:left={`min(calc(${(x(dates[hover]!) / W) * 100}% + 14px), calc(100% - 170px))`} style:top="96px">
      <div class="when">Week of {shortDate(dates[hover]!)}</div>
      {#each series as s (s.org)}
        <div class="row"><span>{orgName(s.org)}</span><b>{HISTORY.orgs[s.org]?.[start + hover]?.toFixed(0) ?? "–"}</b></div>
      {/each}
    </div>
  {/if}
</figure>

<style>
  .chartcard { background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius); padding: 18px 18px 10px; position: relative; margin: 0; }
  h2 { font: 650 15px/1.3 var(--display); font-stretch: 112%; }
  .sub { font-size: 12.5px; color: var(--ink-3); margin: 2px 0 10px; }
  .legend .dash::before { background: repeating-linear-gradient(90deg, var(--ink-3) 0 4px, transparent 4px 7px); }
  svg { margin-top: 8px; touch-action: pan-y; }
  svg:focus-visible { outline-offset: 4px; }
  path.line { transition: stroke-dashoffset 1400ms var(--ease); }
  .today { font: 500 10.5px var(--mono); fill: var(--cold); }
  .fc { font: 400 10.5px var(--mono); fill: var(--warm); }
  .end { font: 600 11.5px var(--body); fill: var(--ink); }
  .pace { font: 400 10.5px var(--mono); fill: var(--ink-3); }
  .when { opacity: .7; margin-bottom: 4px; }
  .row { display: flex; justify-content: space-between; gap: 14px; }
</style>
