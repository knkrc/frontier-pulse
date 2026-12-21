// Copy the pipeline's exports into the app. Run before `vite dev` / `vite build`.
// history.json is split so the home page doesn't download every model's rating history.
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const src = (f) => fileURLToPath(new URL(`../../data/exports/${f}`, import.meta.url));
const dst = (f) => fileURLToPath(new URL(`../src/lib/data/${f}`, import.meta.url));
mkdirSync(fileURLToPath(new URL("../src/lib/data/", import.meta.url)), { recursive: true });

const read = (f) => JSON.parse(readFileSync(src(f), "utf-8"));
const write = (f, v) => writeFileSync(dst(f), JSON.stringify(v));

write("predictions.json", read("predictions.json"));
write("events.json", read("events.json"));
const h = read("history.json");
write("history.json", { dates: h.dates, frontier: h.frontier, orgs: h.orgs });
write("model-history.json", { dates: h.dates, models: h.models });
console.log("sync-data: predictions, events, history copied to src/lib/data/");
