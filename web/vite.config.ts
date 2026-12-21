import process from "node:process";
import adapter from "@sveltejs/adapter-static";
import { sveltekit } from "@sveltejs/kit/vite";
import { defineConfig } from "vite";

// Static build for GitHub Pages. BASE_PATH is set in CI (e.g. "/frontier-pulse"); empty locally.
export default defineConfig({
  plugins: [
    sveltekit({
      adapter: adapter({ fallback: "404.html" }),
      paths: { base: (process.env.BASE_PATH ?? "") as "" | `/${string}` },
    }),
  ],
});
