<script lang="ts">
  // One model's Arena rating over time, then the 30/60/90-day forecast as a widening cone
  // (90% interval) in the warm forecast zone.
  import { AS_OF, type Interval } from "../data.ts";
  import { addDays, shortDate } from "../format.ts";
  import { reducedMotion } from "../motion.ts";
  import { onMount } from "svelte";

  let { dates, values, forecast }: { dates: string[]; values: (number | null)[]; forecast: Partial<Record<"d30" | "d60" | "d90", Interval>> } = $props();

  const W = 640, H = 240, m = { l: 44, r: 20, t: 12, b: 26 };
  const t = (d: string) => new Date(`${d}T00:00:00Z`).getTime();

  const pts = $derived(dates.map((d, i) => ({ d, v: values[i] ?? null })).filter((p): p is { d: string; v: number } => p.v != null));
  // start at least 60 days back so a brand-new model still gets a readable axis
  const first = $derived(pts[0] && pts[0].d < addDays(AS_OF, -60) ? pts[0].d : addDays(AS_OF, -60));
  const cone = $derived((["d30", "d60", "d90"] as const).flatMap((k, i) => {
    const f = forecast[k];
    return f ? [{ d: addDays(AS_OF, 30 * (i + 1)), mid: f[0], lo: f[1], hi: f[2] }] : [];
  }));
  const end = $derived(cone.length ? cone.at(-1)!.d : AS_OF);
  const all = $derived([...pts.map((p) => p.v), ...cone.flatMap((c) => [c.lo, c.hi])]);
  const span = $derived(Math.max(20, Math.max(...all) - Math.min(...all)));
  const step = $derived(span > 120 ? 40 : span > 50 ? 20 : 10);
  const y0 = $derived(Math.floor((Math.min(...all) - 4) / step) * step);
  const y1 = $derived(Math.ceil((Math.max(...all) + 4) / step) * step);
  const x = (d: string) => m.l + ((t(d) - t(first)) / Math.max(1, t(end) - t(first))) * (W - m.l - m.r);
  const y = (v: number) => m.t + (1 - (v - y0) / (y1 - y0)) * (H - m.t - m.b);

  const line = $derived(pts.map((p, i) => `${i ? "L" : "M"}${x(p.d).toFixed(1)},${y(p.v).toFixed(1)}`).join(""));
  const last = $derived(pts.at(-1));
  const conePath = $derived(last && cone.length
    ? `M${x(last.d)},${y(last.v)}` + cone.map((c) => `L${x(c.d)},${y(c.hi)}`).join("") +
      [...cone].reverse().map((c) => `L${x(c.d)},${y(c.lo)}`).join("") + "Z"
    : "");
  const mid = $derived(last && cone.length ? `M${x(last.d)},${y(last.v)}` + cone.map((c) => `L${x(c.d)},${y(c.mid)}`).join("") : "");
  const yTicks = $derived(Array.from({ length: (y1 - y0) / step + 1 }, (_, i) => y0 + i * step));
  const xTicks = $derived.by(() => {
    const out: string[] = [];
    const months = (t(end) - t(first)) / (30.44 * 864e5);
    const every = months > 18 ? 6 : months > 8 ? 3 : 1;
    const s = new Date(`${first}T00:00:00Z`);
    let d = new Date(Date.UTC(s.getUTCFullYear(), s.getUTCMonth() + 1, 1));
    while (d.getTime() <= t(end)) {
      if (d.getUTCMonth() % every === 0) out.push(d.toISOString().slice(0, 10));
      d = new Date(Date.UTC(d.getUTCFullYear(), d.getUTCMonth() + 1, 1));
    }
    return out;
  });
  const tick = (d: string) => new Date(`${d}T00:00:00Z`).toLocaleDateString("en-US", { month: "short", year: "2-digit", timeZone: "UTC" }).replace(" ", " '");

  let el: SVGPathElement | undefined = $state();
  let len = $state(0);
  let drawn = $state(false);
  onMount(() => {
    len = el?.getTotalLength() ?? 0;
    if (reducedMotion()) drawn = true;
    else requestAnimationFrame(() => requestAnimationFrame(() => (drawn = true)));
  });

  const d90 = $derived(forecast.d90);
  const desc = $derived(last
    ? (pts.length > 1 ? `Arena rating from ${shortDate(pts[0]!.d)} to ${shortDate(last.d)}, now ${last.v.toFixed(0)}.` : `First Arena rating on ${shortDate(last.d)}: ${last.v.toFixed(0)}.`) +
      (d90 ? ` Forecast in 90 days: ${d90[0].toFixed(0)} (90% range ${d90[1].toFixed(0)}–${d90[2].toFixed(0)}).` : "")
    : "No Arena rating history.");
</script>

{#if pts.length >= 1}
  <svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label={desc}>
    <g class="grid">{#each yTicks as v (v)}<line x1={m.l} x2={W - m.r} y1={y(v)} y2={y(v)} />{/each}</g>
    <g class="axis">
      {#each yTicks as v (v)}<text x={m.l - 8} y={y(v) + 3.5} text-anchor="end">{v}</text>{/each}
      {#each xTicks as d (d)}<text x={x(d)} y={H - 6} text-anchor="middle">{tick(d)}</text>{/each}
    </g>
    {#if cone.length}
      <rect x={x(AS_OF)} y={m.t} width={x(end) - x(AS_OF)} height={H - m.t - m.b} fill="var(--warm-soft)" />
      <path d={conePath} fill="rgba(200,68,47,.14)" />
      <path d={mid} class="line" stroke="var(--warm)" stroke-dasharray="4 4" />
    {/if}
    <line x1={x(AS_OF)} x2={x(AS_OF)} y1={m.t} y2={H - m.b} stroke="var(--cold)" stroke-width="1.5" />
    <path bind:this={el} d={line} class="line draw" stroke="var(--cold)"
          style:stroke-dasharray={len || undefined} style:stroke-dashoffset={len ? (drawn ? 0 : len) : undefined} />
    {#if last}<circle cx={x(last.d)} cy={y(last.v)} r="4" fill="var(--cold)" stroke="var(--surface)" stroke-width="2" />{/if}
  </svg>
  <p class="note">{desc}</p>
{:else}
  <p class="empty">This model has no Arena rating yet, so there is no rating history. Its preference score is predicted from benchmarks.</p>
{/if}

<style>
  .draw { transition: stroke-dashoffset 1200ms var(--ease); }
  .note { margin: 6px 0 0; }
</style>
