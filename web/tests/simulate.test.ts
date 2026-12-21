import { describe, expect, it } from "vitest";
import { AS_OF, EVENTS, HISTORY, LIVE, P, isRetired } from "../src/lib/data.ts";
import { SURFACES, recommend } from "../src/lib/recommender/index.ts";
import { analogues, medianRisk, orgRisk, usageEffect, weight, withRisk } from "../src/lib/simulate.ts";

describe("provider risk (port of models/org_signals.py)", () => {
  it("reproduces the pipeline's exported risk for every covered company", () => {
    for (const [org, sig] of Object.entries(P.org_signals)) {
      const r = orgRisk(EVENTS, org, AS_OF);
      for (const s of SURFACES) expect(r[s], `${org}/${s}`).toBeCloseTo(sig.risk[s], 2);
    }
  });

  it("ignores positive and future events", () => {
    const base = { severity: 3, confidence: "confirmed" as const };
    expect(weight({ ...base, date: AS_OF, direction: 1 }, AS_OF)).toBe(0);
    expect(weight({ ...base, date: "2999-01-01", direction: -1 }, AS_OF)).toBe(0);
    expect(weight({ ...base, date: AS_OF, direction: -1 }, AS_OF)).toBe(3);
  });

  it("a hypothetical negative event raises risk only on the surfaces it hits", () => {
    const before = orgRisk(EVENTS, "openai", AS_OF);
    const after = orgRisk(EVENTS, "openai", AS_OF, { org: "openai", type: "price_increase", severity: 3, surfaces: ["api"] });
    expect(after.api).toBeGreaterThan(before.api);
    expect(after.subscription).toBe(before.subscription);
  });

  it("uncovered companies start at the recommender's median prior", () => {
    const prior = medianRisk(P);
    const r = orgRisk([], "nobody", AS_OF, undefined, prior);
    for (const s of SURFACES) expect(r[s]).toBeCloseTo(Math.min(prior[s], 0.999), 2);
  });

  it("raising a company's risk never moves its models up when risk is weighed", () => {
    const needs = { useCases: { coding: 1 }, riskWeight: 1, limit: 500 } as const;
    const org = "anthropic";
    const hit = orgRisk(EVENTS, org, AS_OF, { org, type: "deprecation", severity: 3, surfaces: ["api"] });
    const before = recommend(P, needs).ranked.map((r) => r.model.id);
    const after = recommend(withRisk(P, org, hit), needs).ranked.map((r) => r.model.id);
    for (const id of before.filter((id) => id.startsWith(`${org}/`))) {
      expect(after.indexOf(id)).toBeGreaterThanOrEqual(before.indexOf(id));
    }
  });
});

describe("usage effect", () => {
  it("says so when the event model isn't trained", () => {
    expect(usageEffect({ status: "insufficient data: needs usage" }, "price_increase", 2).status).toBe("insufficient data");
  });
  it("scales the pooled effect with severity", () => {
    const model = [{ type: "price_increase", n_events: 5, raw_mean: -0.2, pooled: -0.2, se: 0.05, tau2: 0, direction: -1 }];
    const s2 = usageEffect(model, "price_increase", 2), s3 = usageEffect(model, "price_increase", 3);
    expect(s2.pct).toBeCloseTo(Math.expm1(-0.2), 6);
    expect(s3.pct!).toBeLessThan(s2.pct!);
    expect(s2.lo90!).toBeLessThan(s2.pct!);
    expect(s2.hi90!).toBeGreaterThan(s2.pct!);
  });
  it("finds past events of the same type, newest first", () => {
    const a = analogues(EVENTS, "outage", AS_OF);
    expect(a.every((e) => e.type === "outage" && e.date <= AS_OF)).toBe(true);
    for (let i = 1; i < a.length; i++) expect(a[i - 1]!.date >= a[i]!.date).toBe(true);
  });
});

describe("app data", () => {
  it("model ids are unique and live models exclude retired ones and snapshots", () => {
    expect(new Set(P.models.map((m) => m.id)).size).toBe(P.models.length);
    expect(LIVE.some((m) => isRetired(m) || m.snapshot_of)).toBe(false);
  });
  it("history series line up with their dates", () => {
    expect(HISTORY.frontier.top.length).toBe(HISTORY.dates.length);
    for (const s of Object.values(HISTORY.orgs)) expect(s.length).toBe(HISTORY.dates.length);
    expect(HISTORY.dates.at(-1)! <= AS_OF).toBe(true);
  });
  it("the history ends with the same frontier the predictions report", () => {
    expect(HISTORY.frontier.top.at(-1)).toBeCloseTo(P.frontier.current_top, 0);
    expect(HISTORY.frontier.leader.at(-1)).toBe(P.frontier.leader);
  });
});
