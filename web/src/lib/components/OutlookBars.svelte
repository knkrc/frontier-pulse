<script lang="ts">
  // Odds of who holds #1 on Arena in 90 days. Striped bars = a model that isn't released yet.
  import { modelById, type OutlookRow } from "../data.ts";
  import { orgName } from "../format.ts";
  import { reducedMotion } from "../motion.ts";
  import { onMount } from "svelte";

  let { rows, limit = 6 }: { rows: OutlookRow[]; limit?: number } = $props();

  const shown = $derived(rows.slice(0, limit));
  const max = $derived(Math.max(...shown.map((r) => r.p)));
  let grown = $state(false);
  onMount(() => {
    if (reducedMotion()) grown = true;
    else requestAnimationFrame(() => requestAnimationFrame(() => (grown = true)));
  });

  const label = (r: OutlookRow) =>
    r.kind === "new release"
      ? { name: `A new ${orgName(r.who.replace("new release: ", ""))} model`, note: "not yet released" }
      : { name: modelById(r.who)?.name ?? r.who, note: "current model" };
</script>

<ol class="outlook">
  {#each shown as r, i (r.who)}
    {const l = $derived(label(r))}
    <li class={r.kind === "new release" ? "new" : "inc"}>
      <span class="who">{l.name} <small>{l.note}</small></span>
      <span class="p">{Math.round(r.p * 100)}%</span>
      <span class="bar" aria-hidden="true">
        <i style:transform={`scaleX(${grown ? r.p / max : 0})`} style:transition-delay={`${120 + i * 70}ms`}></i>
      </span>
    </li>
  {/each}
</ol>

<style>
  .outlook { list-style: none; margin: 0; padding: 0; display: grid; gap: 9px; }
  li { display: grid; grid-template-columns: 1fr 52px; gap: 4px 12px; align-items: center; }
  .who { font-size: 14px; font-weight: 500; }
  .who small { color: var(--ink-3); font-weight: 400; }
  .p { font: 500 13px/1 var(--mono); text-align: right; }
  .bar { grid-column: 1 / -1; height: 6px; background: #e7ecf0; border-radius: 3px; overflow: hidden; }
  .bar i { display: block; height: 100%; border-radius: 3px; transform-origin: left; transition: transform 900ms var(--ease); }
  .new .bar i { background: repeating-linear-gradient(135deg, var(--cold) 0 3px, #6f8fc4 3px 6px); }
  .inc .bar i { background: var(--cold); }
</style>
