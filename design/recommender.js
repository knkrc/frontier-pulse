"use strict";
var FPRec = (() => {
  var __defProp = Object.defineProperty;
  var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
  var __getOwnPropNames = Object.getOwnPropertyNames;
  var __hasOwnProp = Object.prototype.hasOwnProperty;
  var __export = (target, all) => {
    for (var name in all)
      __defProp(target, name, { get: all[name], enumerable: true });
  };
  var __copyProps = (to, from, except, desc) => {
    if (from && typeof from === "object" || typeof from === "function") {
      for (let key of __getOwnPropNames(from))
        if (!__hasOwnProp.call(to, key) && key !== except)
          __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
    }
    return to;
  };
  var __toCommonJS = (mod) => __copyProps(__defProp({}, "__esModule", { value: true }), mod);

  // src/lib/recommender/index.ts
  var index_exports = {};
  __export(index_exports, {
    INPUT_SHARE: () => INPUT_SHARE,
    MAX_REASONS: () => MAX_REASONS,
    RISK_PENALTY: () => RISK_PENALTY,
    SAFE_CONFIDENCE: () => SAFE_CONFIDENCE,
    SURFACES: () => SURFACES,
    UNCERTAINTY_PENALTY: () => UNCERTAINTY_PENALTY,
    USE_CASES: () => USE_CASES,
    W_USABILITY: () => W_USABILITY,
    blendedPrice: () => blendedPrice,
    recommend: () => recommend,
    warningsOf: () => warningsOf
  });

  // src/lib/recommender/types.ts
  var USE_CASES = [
    "coding",
    "math",
    "reasoning",
    "writing",
    "agents",
    "knowledge",
    "multilingual",
    "vision",
    "instruction_following",
    "general"
  ];
  var SURFACES = ["api", "subscription", "consumer_app", "open_weights"];

  // src/lib/recommender/index.ts
  var W_USABILITY = 0.35;
  var RISK_PENALTY = 15;
  var UNCERTAINTY_PENALTY = 20;
  var SAFE_CONFIDENCE = 0.5;
  var MAX_REASONS = { strength: 3, caveat: 3 };
  var INPUT_SHARE = 0.75;
  function blendedPrice(m) {
    if (m.price_in == null || m.price_out == null || m.price_in < 0 || m.price_out < 0) return null;
    return INPUT_SHARE * m.price_in + (1 - INPUT_SHARE) * m.price_out;
  }
  function normWeights(useCases) {
    const entries = Object.entries(useCases).filter(([, w]) => (w ?? 0) > 0);
    if (entries.length === 0) return [["general", 1]];
    const total = entries.reduce((s, [, w]) => s + w, 0);
    return entries.map(([k, w]) => [k, w / total]);
  }
  function filterReason(m, n, ids) {
    if (m.warnings.some((w) => w.kind === "retired")) return "retired";
    if (!n.includeSnapshots && m.snapshot_of && ids.has(m.snapshot_of)) return `dated snapshot of ${m.snapshot_of}`;
    if (n.excludeOrgs?.includes(m.org)) return `provider ${m.org} excluded`;
    if (n.openWeightOnly && m.open_weight !== true) return "not open-weight";
    if (n.needTools && m.tools !== true) return "no tool calling";
    if (n.needVision && !m.vision) return "no image input";
    if (n.needReasoning && !m.reasoning) return "no reasoning mode";
    if (n.minContext && (m.context ?? 0) < n.minContext) return `context below ${n.minContext.toLocaleString("en-US")}`;
    const p = blendedPrice(m);
    if (n.maxPrice != null && (p == null || p > n.maxPrice)) return p == null ? "price unknown" : "over budget";
    return null;
  }
  function percentiles(values) {
    const idx = values.map((v, i2) => [v, i2]).sort((a, b) => a[0] - b[0]);
    const out = new Array(values.length);
    let i = 0;
    while (i < idx.length) {
      let j = i;
      while (j + 1 < idx.length && idx[j + 1][0] === idx[i][0]) j++;
      const pct = values.length === 1 ? 1 : (i + j) / 2 / (values.length - 1);
      for (let k = i; k <= j; k++) out[idx[k][1]] = pct;
      i = j + 1;
    }
    return out;
  }
  var LABEL = {
    coding: "coding",
    math: "math",
    reasoning: "reasoning",
    writing: "writing",
    agents: "agentic tasks",
    knowledge: "factual knowledge",
    multilingual: "non-English use",
    vision: "vision",
    instruction_following: "instruction following",
    general: "overall preference"
  };
  function fmtPrice(p) {
    return p >= 10 ? `$${p.toFixed(0)}` : p >= 1 ? `$${p.toFixed(2)}` : `$${p.toFixed(3)}`;
  }
  function reasonsFor(r, weights, medianPrice, n, signals) {
    const out = [];
    const m = r.model;
    const uc = weights.map(([k]) => [k, m.use_cases[k] ?? null, m.use_case_coverage[k] ?? 0]).filter(([, p]) => p != null && p >= 80).sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0));
    for (const [k, p, cov] of uc.slice(0, 2)) {
      const top = Math.max(1, Math.round(100 - (p ?? 0)));
      out.push({ kind: "strength", text: `Top ${top}% in ${LABEL[k]}${cov < 0.5 ? " (mostly predicted)" : ""}` });
    }
    if (r.blendedPrice != null && medianPrice != null && medianPrice > 0) {
      const ratio = medianPrice / Math.max(r.blendedPrice, 1e-9);
      if (ratio >= 1.5) out.push({ kind: "strength", text: `${ratio >= 10 ? Math.round(ratio) : ratio.toFixed(1)}\xD7 cheaper than the median candidate (${fmtPrice(r.blendedPrice)}/M tokens)` });
      else if (ratio <= 1 / 1.5) out.push({ kind: "caveat", text: `${(1 / ratio).toFixed(1)}\xD7 pricier than the median candidate (${fmtPrice(r.blendedPrice)}/M tokens)` });
    }
    if (m.usability >= 60 && m.arena_observed) out.push({ kind: "strength", text: `Usability Index ${m.usability.toFixed(0)} with a measured Arena rating` });
    if (m.open_weight) out.push({ kind: "strength", text: "Open weights: can be self-hosted" });
    if ((m.context ?? 0) >= 1e6) out.push({ kind: "strength", text: `${Math.round((m.context ?? 0) / 1e6)}M-token context` });
    if (!m.arena_observed) out.push({ kind: "caveat", text: `Not rated on Arena yet: preference predicted (\xB1${Math.round(1.64 * m.arena_se)} Elo, 90%)` });
    if (r.confidenceLabel === "mostly predicted") out.push({ kind: "caveat", text: "Most scores for your use cases are predicted, not measured" });
    for (const w of m.warnings) {
      if (w.kind === "scheduled") out.push({ kind: "caveat", text: `Scheduled retirement: ${w.date}` });
      else if (w.kind === "recent") out.push({ kind: "caveat", text: `${w.date}: ${w.title}` });
    }
    const sig = signals[m.org];
    const surface = n.surface ?? "api";
    if (sig && sig.risk[surface] >= 0.4) {
      const last = sig.recent.find((e) => e.surface.includes(surface));
      out.push({ kind: "caveat", text: `Provider track record (${surface}): ${last ? `${last.date} ${last.title}` : "recent negative events"}` });
    } else if (!sig && (n.riskWeight ?? 0) > 0) {
      out.push({ kind: "caveat", text: `${m.org} is not covered by the event log yet: a median risk prior is applied` });
    }
    const strengths = out.filter((x) => x.kind === "strength").slice(0, MAX_REASONS.strength);
    const caveats = out.filter((x) => x.kind === "caveat").slice(0, MAX_REASONS.caveat);
    return [...strengths, ...caveats];
  }
  function recommend(data, needs) {
    const n = {
      costWeight: 0.3,
      riskWeight: 0,
      uncertaintyWeight: 0.5,
      surface: "api",
      limit: 10,
      ...needs
    };
    const covered = Object.values(data.org_signals).map((s) => s.risk[n.surface]).sort((a, b) => a - b);
    const riskPrior = covered.length ? covered[Math.floor(covered.length / 2)] : 0;
    const weights = normWeights(n.useCases);
    const ids = new Set(data.models.map((m) => m.id));
    const excluded = [];
    const pool = [];
    for (const m of data.models) {
      const why = filterReason(m, n, ids);
      if (why) excluded.push({ id: m.id, reason: why });
      else pool.push(m);
    }
    const prices = pool.map(blendedPrice);
    const known = prices.filter((p) => p != null);
    const cheapPct = percentiles(prices.map((p) => p == null ? -Infinity : -Math.log(Math.max(p, 1e-6))));
    const sorted = [...known].sort((a, b) => a - b);
    const medianPrice = sorted.length ? sorted[Math.floor(sorted.length / 2)] : null;
    const scored = pool.map((m, i) => {
      let q = 0, cov = 0, wsum = 0;
      for (const [k, w] of weights) {
        const p = m.use_cases[k] ?? m.use_cases.general ?? null;
        const c = m.use_cases[k] != null ? m.use_case_coverage[k] ?? 0 : 0;
        if (p == null) continue;
        q += w * (p / 100);
        cov += w * c;
        wsum += w;
      }
      const quality = wsum > 0 ? q / wsum : 0;
      const coverage = wsum > 0 ? cov / wsum : 0;
      const confidence = 0.7 * coverage + 0.3 * (m.arena_observed ? 1 : 0);
      const usability = m.usability / 100;
      const value = prices[i] == null ? 0 : cheapPct[i];
      const sig = data.org_signals[m.org];
      const providerRisk = sig ? sig.risk[n.surface] : riskPrior;
      const riskPenalty = n.riskWeight * RISK_PENALTY * providerRisk;
      const uncertaintyPenalty = n.uncertaintyWeight * UNCERTAINTY_PENALTY * (1 - confidence);
      const base = (quality + W_USABILITY * usability + n.costWeight * value) / (1 + W_USABILITY + n.costWeight);
      const potential = Math.max(0, 100 * base - riskPenalty);
      const score = Math.max(0, potential - uncertaintyPenalty);
      const r = {
        model: m,
        score,
        potential,
        components: { quality: 100 * quality, usability: 100 * usability, value: 100 * value, riskPenalty, uncertaintyPenalty },
        confidence,
        confidenceLabel: confidence >= SAFE_CONFIDENCE ? "measured" : confidence >= 0.25 ? "partly predicted" : "mostly predicted",
        blendedPrice: prices[i] ?? null,
        providerRisk,
        providerCovered: !!sig
      };
      return { ...r, reasons: reasonsFor(r, weights, medianPrice, n, data.org_signals), paretoOptimal: false };
    });
    const priced = scored.filter((r) => r.blendedPrice != null).sort((a, b) => a.blendedPrice - b.blendedPrice || b.components.quality - a.components.quality);
    let bestQ = -Infinity;
    for (const r of priced) {
      if (r.components.quality > bestQ) {
        r.paretoOptimal = true;
        bestQ = r.components.quality;
      }
    }
    const ranked = [...scored].sort((a, b) => b.score - a.score || a.model.id.localeCompare(b.model.id));
    const best = ranked[0] ?? null;
    const safe = ranked.find((r) => r.confidence >= SAFE_CONFIDENCE) ?? null;
    const highPotential = [...scored].sort((a, b) => b.potential - a.potential).find((r) => r.confidence < SAFE_CONFIDENCE && (!safe || r.potential > safe.potential)) ?? null;
    const budget = medianPrice == null ? null : ranked.find((r) => r.blendedPrice != null && r.blendedPrice <= medianPrice / 4 && r.model.id !== best?.model.id) ?? null;
    return {
      ranked: ranked.slice(0, n.limit),
      picks: { best, safe, highPotential, budget },
      pareto: priced.filter((r) => r.paretoOptimal),
      excluded,
      candidates: pool.length
    };
  }
  function warningsOf(m, kind) {
    return kind ? m.warnings.filter((w) => w.kind === kind) : m.warnings;
  }
  return __toCommonJS(index_exports);
})();
