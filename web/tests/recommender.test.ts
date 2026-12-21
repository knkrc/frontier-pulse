import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { blendedPrice, recommend, type ModelRow, type Needs, type Predictions } from "../src/lib/recommender";

const real: Predictions = JSON.parse(
  readFileSync(fileURLToPath(new URL("../../data/exports/predictions.json", import.meta.url)), "utf-8"),
);

function model(p: Partial<ModelRow> & { id: string }): ModelRow {
  return {
    name: p.id, org: p.id.split("/")[0]!, usability: 50, usability_range: [50, 50], status: "x",
    preference: 0.5, arena_rating: 1400, arena_observed: true, arena_source: "observed", arena_se: 0,
    usage_share_28d: null, use_cases: { general: 50, coding: 50 }, use_case_coverage: { general: 1, coding: 1 },
    price_in: 1, price_out: 4, context: 128_000, open_weight: false, reasoning: true, tools: true,
    vision: false, snapshot_of: null, warnings: [], first_seen: "2026-01-01", ...p,
  };
}

const toy: Predictions = {
  generated_at: "", as_of: "2026-12-18", usage_available: false,
  org_signals: {
    risky: { risk: { api: 0.9, subscription: 0, consumer_app: 0, open_weights: 0 }, recent: [] },
    a: { risk: { api: 0.1, subscription: 0, consumer_app: 0, open_weights: 0 }, recent: [] },
  },
  models: [
    model({ id: "a/strong", use_cases: { coding: 95, general: 90 }, price_in: 10, price_out: 40, usability: 70 }),
    model({ id: "b/cheap", use_cases: { coding: 70, general: 60 }, price_in: 0.1, price_out: 0.4, open_weight: true }),
    model({ id: "risky/strong", use_cases: { coding: 96, general: 91 }, price_in: 10, price_out: 40, usability: 70 }),
    model({ id: "c/guess", use_cases: { coding: 99, general: 95 }, use_case_coverage: { coding: 0, general: 0 },
            arena_observed: false, arena_se: 45, price_in: 5, price_out: 20, usability: 70 }),
    model({ id: "a/strong-0813", snapshot_of: "a/strong", use_cases: { coding: 95, general: 90 } }),
    model({ id: "d/retired", warnings: [{ kind: "retired", date: "2026-05-15", type: "deprecation", title: "x", surface: ["api"] }] }),
  ],
};

describe("filters", () => {
  it("drops retired models and dated snapshots by default", () => {
    const r = recommend(toy, { useCases: { coding: 1 } });
    const ids = r.ranked.map((x) => x.model.id);
    expect(ids).not.toContain("d/retired");
    expect(ids).not.toContain("a/strong-0813");
    expect(r.excluded.find((e) => e.id === "a/strong-0813")?.reason).toMatch(/snapshot/);
  });

  it("honours open-weight, budget and provider exclusions", () => {
    expect(recommend(toy, { useCases: {}, openWeightOnly: true }).ranked.map((x) => x.model.id)).toEqual(["b/cheap"]);
    const budget = recommend(toy, { useCases: { coding: 1 }, maxPrice: 1 });
    expect(budget.ranked.every((x) => (x.blendedPrice ?? Infinity) <= 1)).toBe(true);
    const noA = recommend(toy, { useCases: { coding: 1 }, excludeOrgs: ["a"] });
    expect(noA.ranked.some((x) => x.model.org === "a")).toBe(false);
  });
});

describe("scoring", () => {
  it("separates a safe pick from a high-potential (mostly predicted) pick", () => {
    const r = recommend(toy, { useCases: { coding: 1 }, costWeight: 0 });
    expect(r.picks.safe?.confidenceLabel).toBe("measured");
    expect(r.picks.highPotential?.model.id).toBe("c/guess");
    expect(r.picks.highPotential?.reasons.some((x) => x.kind === "caveat" && /Arena/.test(x.text))).toBe(true);
  });

  it("provider risk only matters when the user asks for it", () => {
    const off = recommend(toy, { useCases: { coding: 1 }, costWeight: 0 });
    const on = recommend(toy, { useCases: { coding: 1 }, costWeight: 0, riskWeight: 1 });
    const pos = (r: typeof off, id: string) => r.ranked.findIndex((x) => x.model.id === id);
    expect(pos(off, "risky/strong")).toBeLessThan(pos(off, "a/strong"));
    expect(pos(on, "risky/strong")).toBeGreaterThan(pos(on, "a/strong"));
  });

  it("raising the cost weight never lowers a cheaper model relative to a pricier, equal one", () => {
    const ranks = [0, 0.3, 1, 3].map((w) => recommend(toy, { useCases: { coding: 1 }, costWeight: w })
      .ranked.findIndex((x) => x.model.id === "b/cheap"));
    for (let i = 1; i < ranks.length; i++) expect(ranks[i]!).toBeLessThanOrEqual(ranks[i - 1]!);
  });

  it("marks the price–quality Pareto frontier", () => {
    const r = recommend(toy, { useCases: { coding: 1 } });
    const ids = r.pareto.map((x) => x.model.id);
    expect(ids).toContain("b/cheap");
    expect(ids).toContain("c/guess");           // best quality at its price
    expect(ids).not.toContain("a/strong");      // c/guess is cheaper and scores higher
  });

  it("is deterministic", () => {
    const n: Needs = { useCases: { coding: 2, writing: 1 }, costWeight: 0.5 };
    expect(recommend(real, n).ranked.map((x) => x.model.id)).toEqual(recommend(real, n).ranked.map((x) => x.model.id));
  });
});

describe("personas on the real export", () => {
  const personas: Record<string, Needs> = {
    "frontier coder, no budget": { useCases: { coding: 3, agents: 2, reasoning: 1 }, costWeight: 0, needTools: true },
    "startup on a budget": { useCases: { coding: 1, instruction_following: 1 }, maxPrice: 1, costWeight: 1 },
    "self-hosting team": { useCases: { general: 1, multilingual: 1 }, openWeightOnly: true },
    "long-document analyst": { useCases: { knowledge: 1, reasoning: 1 }, minContext: 1_000_000 },
    "risk-averse enterprise": { useCases: { general: 1 }, riskWeight: 1, uncertaintyWeight: 1, surface: "api" },
  };

  for (const [name, needs] of Object.entries(personas)) {
    it(`${name}: valid, explained recommendations`, () => {
      const r = recommend(real, needs);
      expect(r.ranked.length).toBeGreaterThan(2);
      for (const x of r.ranked) {
        expect(x.score).toBeGreaterThanOrEqual(0);
        expect(x.score).toBeLessThanOrEqual(100);
        expect(x.reasons.length).toBeGreaterThan(0);
        if (needs.maxPrice != null) expect(blendedPrice(x.model)!).toBeLessThanOrEqual(needs.maxPrice);
        if (needs.openWeightOnly) expect(x.model.open_weight).toBe(true);
        if (needs.minContext) expect(x.model.context!).toBeGreaterThanOrEqual(needs.minContext);
        if (needs.needTools) expect(x.model.tools).toBe(true);
        expect(x.model.warnings.some((w) => w.kind === "retired")).toBe(false);
      }
      // ranked by score
      for (let i = 1; i < r.ranked.length; i++) expect(r.ranked[i]!.score).toBeLessThanOrEqual(r.ranked[i - 1]!.score);
      console.log(`\n${name} (${r.candidates} candidates)\n` + r.ranked.slice(0, 5).map((x) =>
        `  ${x.score.toFixed(1).padStart(5)}  ${x.model.id.padEnd(40)} ${x.confidenceLabel.padEnd(17)} ${x.reasons.map((y) => (y.kind === "caveat" ? "! " : "+ ") + y.text).join(" | ")}`).join("\n"));
    });
  }

  it("a risk-averse user gets measured models first", () => {
    const r = recommend(real, personas["risk-averse enterprise"]!);
    expect(r.ranked.slice(0, 3).every((x) => x.confidenceLabel === "measured")).toBe(true);
  });

  it("an uncovered provider gets the median risk prior, not zero", () => {
    const r = recommend(real, { useCases: { general: 1 }, riskWeight: 1, limit: 200 });
    const unc = r.ranked.find((x) => !x.providerCovered)!;
    expect(unc.providerRisk).toBeGreaterThan(0);
  });

  it("frontier coder's top pick is a frontier model with measured coding scores", () => {
    const r = recommend(real, personas["frontier coder, no budget"]!);
    expect(r.picks.safe!.components.quality).toBeGreaterThan(85);
    expect(r.picks.safe!.model.arena_observed).toBe(true);
  });
});
