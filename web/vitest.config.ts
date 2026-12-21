import { defineConfig } from "vitest/config";

// Unit tests run without the SvelteKit plugin: they cover plain TypeScript modules.
export default defineConfig({ test: { include: ["tests/**/*.test.ts"] } });
