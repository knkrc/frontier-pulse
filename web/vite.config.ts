import process from "node:process";
import adapter from "@sveltejs/adapter-static";
import { sveltekit } from "@sveltejs/kit/vite";
import { defineConfig } from "vite";

// Static build for GitHub Pages. BASE_PATH is set in CI (e.g. "/frontier-pulse"); empty locally.
const BASE_PATH = process.env.BASE_PATH ?? "";

export default defineConfig({
  // the layout needs the base path to build canonical links (resolve() returns relative paths when prerendering)
  define: { __BASE_PATH__: JSON.stringify(BASE_PATH) },
  plugins: [
    sveltekit({
      adapter: adapter({ fallback: "404.html" }),
      // inline the (small) stylesheets so the first paint doesn't wait on extra round trips
      inlineStyleThreshold: 40_000,
      paths: { base: BASE_PATH as "" | `/${string}` },
    }),
  ],
});
