<script lang="ts">
  import { resolve } from "$app/paths";
  import type { Recommendation } from "../recommender/index.ts";
  import { fmtCtx, fmtPrice, orgName } from "../format.ts";

  let { kind, r, hint = "" }: { kind: string; r: Recommendation | undefined | null; hint?: string } = $props();
</script>

<div class="pick">
  <div class="k">{kind}</div>
  {#if r}
    <h3><a href={resolve("/models/[...id]", { id: r.model.id })}>{r.model.name}</a><small>{orgName(r.model.org)} · {r.confidenceLabel}</small></h3>
    <ul>
      {#each r.reasons.slice(0, 4) as x (x.text)}<li class={x.kind === "strength" ? "s" : "c"}>{x.text}</li>{/each}
    </ul>
    <div class="foot"><span>Score {r.score.toFixed(0)}</span><span>{fmtPrice(r.blendedPrice)}/M · {fmtCtx(r.model.context)} ctx</span></div>
  {:else}
    <p class="empty">{hint || "No model fits these needs. Widen the budget or drop a requirement."}</p>
  {/if}
</div>

<style>
  .pick { background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius); padding: 16px; display: flex; flex-direction: column; gap: 10px; height: 100%; }
  .k { font: 500 10.5px var(--mono); letter-spacing: .06em; text-transform: uppercase; color: var(--cold); }
  h3 { font: 700 20px/1.15 var(--display); font-stretch: 112%; }
  h3 a { color: var(--ink); text-decoration: none; }
  h3 a:hover { color: var(--cold); text-decoration: underline; }
  small { display: block; font: 400 12.5px var(--body); color: var(--ink-3); margin-top: 3px; }
  ul { margin: 0; padding: 0; list-style: none; display: grid; gap: 6px; font-size: 13px; }
  li { padding-left: 18px; position: relative; color: var(--ink-2); }
  li::before { position: absolute; left: 0; top: 0; font-family: var(--mono); }
  li.s::before { content: "+"; color: var(--good); }
  li.c::before { content: "!"; color: var(--warm); }
  .foot { margin-top: auto; display: flex; flex-wrap: wrap; gap: 4px 12px; justify-content: space-between; font: 400 12px var(--mono); color: var(--ink-3); border-top: 1px solid var(--rule-2); padding-top: 10px; }
  .empty { padding: 0; }
</style>
