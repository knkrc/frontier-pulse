<script lang="ts">
  // One event from the log, as a weather advisory. Level follows severity; positive events are improvements.
  import type { LoggedEvent } from "../data.ts";
  import { LEVELS, fmtDate, orgName, surfaceLabel, typeLabel } from "../format.ts";

  let { e, showSummary = false }: { e: LoggedEvent; showSummary?: boolean } = $props();
  const up = $derived(e.direction > 0);
</script>

<article class="adv">
  <div class="lvl">
    <span class="tag {up ? 'up' : `l${e.severity}`}">{up ? "Improvement" : LEVELS[e.severity]}</span>
    <time datetime={e.date}>{fmtDate(e.date)}</time>
  </div>
  <h3>{e.title}</h3>
  {#if showSummary}<p class="sum">{e.summary}</p>{/if}
  <div class="meta">
    {orgName(e.org)} · {typeLabel(e.type)} · {e.surface.map(surfaceLabel).join(", ")}
    {#if e.confidence !== "confirmed"} · <em>{e.confidence}</em>{/if}
  </div>
  {#if showSummary && e.sources.length}
    <div class="src">
      Sources:
      {#each e.sources as s, i (s)}<a href={s} rel="noopener noreferrer" target="_blank">{new URL(s).hostname.replace(/^www\./, "")}</a>{i < e.sources.length - 1 ? ", " : ""}{/each}
    </div>
  {/if}
</article>

<style>
  .adv { background: var(--surface); border: 1px solid var(--rule); border-radius: var(--radius); padding: 16px 16px 14px; display: flex; flex-direction: column; gap: 8px; transition: transform 200ms var(--ease), box-shadow 200ms var(--ease); height: 100%; }
  .adv:hover { transform: translateY(-2px); box-shadow: 0 8px 24px -14px rgba(21, 33, 44, .35); }
  .lvl { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  time { font: 400 11px var(--mono); color: var(--ink-3); }
  h3 { font: 620 15.5px/1.3 var(--body); }
  .sum { margin: 0; font-size: 13.5px; color: var(--ink-2); }
  .meta { font-size: 12.5px; color: var(--ink-3); margin-top: auto; }
  .src { font-size: 12px; color: var(--ink-3); overflow-wrap: anywhere; }
</style>
