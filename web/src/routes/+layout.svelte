<script lang="ts">
  import "@fontsource-variable/public-sans";
  import "@fontsource-variable/martian-mono";
  import "../app.css";
  // preload the two faces above the fold so headings and body text don't swap late
  import displayFont from "../lib/fonts/archivo-display.woff2?url";
  import bodyFont from "@fontsource-variable/public-sans/files/public-sans-latin-wght-normal.woff2?url";
  import { page } from "$app/state";
  import { resolve } from "$app/paths";
  import FrontLine from "#lib/components/FrontLine.svelte";
  import { AS_OF, REPO_URL, SITE_URL } from "#lib/data.ts";
  import { fmtDate } from "#lib/format.ts";

  let { children } = $props();

  // absolute address of this page on the public site (page.url.pathname includes the base path)
  const canonical = $derived(SITE_URL + page.url.pathname.slice(__BASE_PATH__.length));

  const NAV = [
    { href: resolve("/"), label: "Outlook", match: (p: string) => p === resolve("/") },
    { href: resolve("/models"), label: "Models", match: (p: string) => p.startsWith(resolve("/models")) },
    { href: resolve("/advisories"), label: "Advisories", match: (p: string) => p.startsWith(resolve("/advisories")) },
    { href: resolve("/recommend"), label: "Recommend", match: (p: string) => p.startsWith(resolve("/recommend")) },
    { href: resolve("/simulator"), label: "Simulator", match: (p: string) => p.startsWith(resolve("/simulator")) },
    { href: resolve("/methods"), label: "Methods", match: (p: string) => p.startsWith(resolve("/methods")) },
  ];
  const path = $derived(page.url.pathname);
</script>

<svelte:head>
  <link rel="preload" href={displayFont} as="font" type="font/woff2" crossorigin="anonymous" />
  <link rel="preload" href={bodyFont} as="font" type="font/woff2" crossorigin="anonymous" />
  <link rel="canonical" href={canonical} />
  <meta property="og:site_name" content="Frontier Pulse" />
  <meta property="og:type" content="website" />
  <meta property="og:url" content={canonical} />
  <meta property="og:image" content="{SITE_URL}/og.png" />
  <meta property="og:image:width" content="1200" />
  <meta property="og:image:height" content="630" />
  <meta property="og:image:alt" content="Frontier Pulse: usability forecasts for frontier AI models" />
  <meta name="twitter:card" content="summary_large_image" />
</svelte:head>

<a class="skip" href="#main">Skip to content</a>
<header class="top">
  <div class="wrap">
    <a class="mark" href={resolve("/")} aria-label="Frontier Pulse home">
      <svg width="22" height="22" viewBox="0 0 22 22" aria-hidden="true"><path d="M1 15h6l3-9 3 12 2-6h6" fill="none" stroke="var(--cold)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></svg>
      Frontier Pulse
    </a>
    <nav class="main" aria-label="Main">
      {#each NAV as item (item.href)}
        <a href={item.href} aria-current={item.match(path) ? "page" : undefined}>{item.label}</a>
      {/each}
    </nav>
    <span class="asof">Data as of {fmtDate(AS_OF)}</span>
  </div>
</header>
<FrontLine />

<main id="main" class="wrap">
  {@render children()}
</main>

<footer>
  <div class="wrap foot">
    <p>
      Frontier Pulse measures how usable today's frontier language models are, from public data only.
      Preference: <a href="https://huggingface.co/datasets/lmarena-ai/leaderboard-dataset">LMArena</a>.
      Benchmarks: <a href="https://epoch.ai/data">Epoch AI</a>.
      Usage: <a href="https://openrouter.ai/rankings">OpenRouter</a>. All CC BY 4.0.
      Events: the Frontier Pulse event log, each entry with public sources.
    </p>
    <p><a href={REPO_URL}>Source on GitHub</a> · MIT license · Not affiliated with any model provider.</p>
  </div>
</footer>

<style>
  header.top { border-bottom: 1px solid var(--rule); background: var(--surface); }
  header.top .wrap { display: flex; align-items: center; gap: 28px; min-height: 60px; }
  .mark { font: 800 19px/1 var(--display); font-stretch: 125%; letter-spacing: -.01em; text-decoration: none; color: var(--ink); display: flex; align-items: center; gap: 10px; white-space: nowrap; }
  nav.main { display: flex; gap: 20px; font-weight: 500; font-size: 14px; overflow-x: auto; scrollbar-width: none; }
  nav.main a { color: var(--ink-2); text-decoration: none; padding: 19px 0 17px; border-bottom: 2px solid transparent; white-space: nowrap; transition: color 150ms, border-color 150ms; }
  nav.main a:hover { color: var(--ink); }
  nav.main a[aria-current="page"] { color: var(--ink); border-color: var(--cold); }
  .asof { margin-left: auto; font: 400 11px/1 var(--mono); color: var(--ink-3); letter-spacing: .02em; text-transform: uppercase; white-space: nowrap; }
  main { min-height: 60vh; padding-bottom: 24px; }
  footer { border-top: 1px solid var(--rule); margin-top: 24px; padding: 22px 0 40px; color: var(--ink-3); font-size: 12.5px; }
  footer a { color: var(--ink-2); }
  .foot p { margin: 0 0 6px; max-width: 90ch; }

  @media (max-width: 900px) {
    header.top .wrap { flex-wrap: wrap; gap: 0 20px; padding-top: 12px; }
    nav.main { order: 3; width: 100%; gap: 18px; }
    nav.main a { padding: 12px 0 10px; }
    .asof { display: none; }
  }
</style>
