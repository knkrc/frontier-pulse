<script lang="ts">
  import { page } from "$app/state";
  import { resolve } from "$app/paths";

  const missing = $derived(page.status === 404);
  // a model page that no longer exists usually means the model was renamed or merged
  const modelPath = $derived(page.url.pathname.includes("/models/"));
</script>

<svelte:head>
  <title>{missing ? "Page not found" : "Something went wrong"} · Frontier Pulse</title>
  <meta name="robots" content="noindex" />
</svelte:head>

<div class="pagehead err">
  <div class="eyebrow">Error {page.status}</div>
  <h1>{missing ? "No reading at this station" : "The instruments failed"}</h1>
  {#if missing}
    <p class="lede">
      There's no page at <code>{page.url.pathname}</code>.
      {#if modelPath}Models are sometimes renamed or merged when the data is refreshed; search for it in the full list.{:else}The link may be old or mistyped.{/if}
    </p>
  {:else}
    <p class="lede">{page.error?.message ?? "An unexpected error stopped this page from loading."} Reloading usually helps.</p>
  {/if}
  <p class="actions">
    {#if modelPath}<a class="btn" href={resolve("/models")}>Search all models</a>{/if}
    <a class={["btn", { ghost: modelPath }]} href={resolve("/")}>Back to the outlook</a>
  </p>
</div>

<style>
  .err { padding-bottom: 80px; }
  code { font: 500 0.9em var(--mono); background: var(--surface); border: 1px solid var(--rule); padding: 1px 6px; border-radius: 4px; word-break: break-all; }
  .actions { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 22px; }
  .btn { display: inline-block; padding: 10px 16px; border-radius: 6px; background: var(--ink); color: var(--surface); text-decoration: none; font-weight: 600; font-size: 14px; }
  .btn:hover { background: var(--cold); }
  .btn.ghost { background: transparent; color: var(--ink); border: 1px solid var(--rule); }
  .btn.ghost:hover { border-color: var(--ink-3); background: var(--surface); }
</style>
