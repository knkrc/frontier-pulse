<script lang="ts">
  // "Current conditions": measured models ranked by Usability Index, then predicted ones below a divider.
  import { resolve } from "$app/paths";
  import type { AppModel } from "../data.ts";
  import { blendedPrice } from "../recommender/index.ts";
  import { fmtCtx, fmtPrice, orgName } from "../format.ts";
  import UsabilityScale from "./UsabilityScale.svelte";

  let { measured, predicted }: { measured: AppModel[]; predicted: AppModel[] } = $props();

  const all = $derived([...measured, ...predicted]);
  const lo = $derived(Math.min(...all.map((m) => m.usability_range[0])) - 2);
  const hi = $derived(Math.max(...all.map((m) => m.usability_range[1])) + 2);
</script>

{#snippet row(m: AppModel, i: number, pred: boolean)}
  <tr>
    <td class="rk">{pred ? "–" : i + 1}</td>
    <td class="nm"><a href={resolve("/models/[...id]", { id: m.id })}>{m.name}</a><small>{orgName(m.org)}</small></td>
    <td><UsabilityScale value={m.usability} range={m.usability_range} {lo} {hi} predicted={pred} /></td>
    <td class="num hide-s">{m.arena_rating.toFixed(0)}{pred ? ` ±${Math.round(1.64 * m.arena_se)}` : ""}</td>
    <td class="num hide-s">{fmtPrice(blendedPrice(m))}</td>
    <td class="num hide-s">{fmtCtx(m.context)}</td>
    <td class="hide-s"><span class="chip {pred ? 'p' : 'm'}">{pred ? "predicted" : "measured"}</span></td>
  </tr>
{/snippet}

<div class="tablewrap">
  <table class="data">
    <caption class="sr-only">Models ranked by Usability Index</caption>
    <thead>
      <tr><th>#</th><th>Model</th><th>Usability</th><th class="num hide-s">Arena</th><th class="num hide-s">$/M tok</th><th class="num hide-s">Context</th><th class="hide-s">Basis</th></tr>
    </thead>
    <tbody>
      {#each measured as m, i (m.id)}{@render row(m, i, false)}{/each}
      {#if predicted.length}
        <tr class="divider"><td colspan="7">Not yet rated on Arena: predicted from benchmarks</td></tr>
        {#each predicted as m, i (m.id)}{@render row(m, i, true)}{/each}
      {/if}
    </tbody>
  </table>
</div>
