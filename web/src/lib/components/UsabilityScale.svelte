<script lang="ts">
  // Usability Index as a dot on a shared scale, with its uncertainty range as a band.
  // Hollow dot = predicted (no Arena rating yet). The dot slides in once, when first seen.
  import { inview } from "../motion.ts";

  let { value, range, lo, hi, predicted = false }: { value: number; range: [number, number]; lo: number; hi: number; predicted?: boolean } = $props();

  const pos = (v: number) => `${Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100))}%`;
  let seen = $state(false);
</script>

<div class="ui" {@attach inview(() => (seen = true))}>
  <b>{value.toFixed(1)}</b>
  <div class="scale" title={`Likely range ${range[0].toFixed(0)}–${range[1].toFixed(0)}`}>
    <span class="rng" style:left={pos(range[0])} style:width={`calc(${pos(range[1])} - ${pos(range[0])})`}></span>
    <span class={["dot", { pred: predicted }]} style:left={seen ? pos(value) : pos(lo)}></span>
  </div>
</div>

<style>
  .ui { display: grid; grid-template-columns: 42px 1fr; align-items: center; gap: 10px; min-width: 200px; }
  b { font: 500 14px var(--mono); }
  .scale { position: relative; height: 18px; }
  .scale::before { content: ""; position: absolute; left: 0; right: 0; top: 8px; height: 2px; background: #e7ecf0; border-radius: 2px; }
  .rng { position: absolute; top: 4px; height: 10px; border-radius: 5px; background: var(--cold-soft); }
  .dot { position: absolute; top: 3px; width: 12px; height: 12px; margin-left: -6px; border-radius: 50%; background: var(--cold); box-shadow: 0 0 0 2px var(--surface); transition: left 900ms var(--ease); }
  .dot.pred { background: var(--surface); border: 2px solid var(--cold); }
  @media (max-width: 600px) { .ui { min-width: 110px; grid-template-columns: 38px 1fr; gap: 6px; } }
</style>
