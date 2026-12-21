/**
 * Frontier Pulse recommender: ranks today's models for a user's needs, with reasons.
 *
 * Pure and synchronous: no I/O and no randomness, so it runs in the browser on each input change.
 *
 *   1. Hard filters: budget, context, open weights, tools, vision, reasoning, excluded providers,
 *      retired models, and duplicate dated snapshots.
 *   2. Score (0–100):
 *        quality   = weighted mean of the chosen use-case percentiles
 *        usability = Usability Index (adoption + human preference)
 *        value     = cheapness percentile among the remaining candidates
 *        score     = (quality·1 + usability·W_USABILITY + value·costWeight) / (1 + W_USABILITY + costWeight)
 *                    − riskWeight · RISK_PENALTY · providerRisk(surface)
 *                    − uncertaintyWeight · UNCERTAINTY_PENALTY · (1 − confidence)
 *   3. Confidence: the share of the chosen use cases' tasks that were measured rather than imputed,
 *      blended with whether the Arena rating is observed. The uncertainty penalty keeps models
 *      that are mostly predicted from topping the list on point estimates alone. They still
 *      surface as the "high potential" pick, which is chosen on the unpenalised score.
 *   Provider risk for a company the event log does not cover yet is the median risk of the covered
 *   companies on that surface: "no logged events" is not evidence of a clean record.
 *   4. Picks: the best overall, the best "safe" pick (confidence ≥ SAFE_CONFIDENCE), a
 *      "high potential" pick (low confidence but a higher score), the best budget pick, and the
 *      price–quality Pareto frontier.
 */
import type { ModelRow, Predictions, Surface, UseCase, Warning } from "./types";

export * from "./types";

export const W_USABILITY = 0.35;
export const RISK_PENALTY = 15;            // score points at risk = 1 and riskWeight = 1
export const UNCERTAINTY_PENALTY = 20;     // score points for a fully predicted model at weight 1
export const SAFE_CONFIDENCE = 0.5;
export const MAX_REASONS = { strength: 3, caveat: 3 };
export const INPUT_SHARE = 0.75;           // blended price assumes 3 input tokens per output token

export interface Needs {
  /** Use cases and their importance (any positive numbers; normalised). Empty → "general". */
  useCases: Partial<Record<UseCase, number>>;
  /** Max blended price in $ per million tokens (null = no limit). */
  maxPrice?: number | null;
  minContext?: number | null;
  openWeightOnly?: boolean;
  needTools?: boolean;
  needVision?: boolean;
  needReasoning?: boolean;
  excludeOrgs?: string[];
  /** 0 = price doesn't matter, 1 = price matters as much as quality. Default 0.3. */
  costWeight?: number;
  /** 0 = ignore provider track record, 1 = weigh it fully. Default 0. */
  riskWeight?: number;
  /** 0 = rank on point estimates, 1 = strongly prefer measured scores. Default 0.5. */
  uncertaintyWeight?: number;
  /** Where the model will be used, for provider risk. Default "api". */
  surface?: Surface;
  /** Keep dated snapshots (e.g. "-0813") alongside their main model. Default false. */
  includeSnapshots?: boolean;
  limit?: number;
}

export interface Reason {
  kind: "strength" | "caveat";
  text: string;
}

export interface Recommendation {
  model: ModelRow;
  score: number;                          // ranking score (after penalties)
  potential: number;                      // score before the uncertainty penalty
  components: { quality: number; usability: number; value: number; riskPenalty: number; uncertaintyPenalty: number };
  confidence: number;
  confidenceLabel: "measured" | "partly predicted" | "mostly predicted";
  blendedPrice: number | null;
  providerRisk: number;
  providerCovered: boolean;               // false = company not in the event log; median prior used
  reasons: Reason[];
  paretoOptimal: boolean;
}

export interface Excluded {
  id: string;
  reason: string;
}

export interface Result {
  ranked: Recommendation[];
  picks: {
    best: Recommendation | null;
    safe: Recommendation | null;
    highPotential: Recommendation | null;
    budget: Recommendation | null;
  };
  pareto: Recommendation[];
  excluded: Excluded[];
  candidates: number;
}

export function blendedPrice(m: ModelRow): number | null {
  if (m.price_in == null || m.price_out == null || m.price_in < 0 || m.price_out < 0) return null;
  return INPUT_SHARE * m.price_in + (1 - INPUT_SHARE) * m.price_out;
}

function normWeights(useCases: Needs["useCases"]): [UseCase, number][] {
  const entries = Object.entries(useCases).filter(([, w]) => (w ?? 0) > 0) as [UseCase, number][];
  if (entries.length === 0) return [["general", 1]];
  const total = entries.reduce((s, [, w]) => s + w, 0);
  return entries.map(([k, w]) => [k, w / total]);
}

function filterReason(m: ModelRow, n: Needs, ids: Set<string>): string | null {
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

/** Percentile of each value within `values` (ties share the mean rank). Higher value → higher pct. */
function percentiles(values: number[]): number[] {
  const idx = values.map((v, i) => [v, i] as const).sort((a, b) => a[0] - b[0]);
  const out = new Array<number>(values.length);
  let i = 0;
  while (i < idx.length) {
    let j = i;
    while (j + 1 < idx.length && idx[j + 1]![0] === idx[i]![0]) j++;
    const pct = values.length === 1 ? 1 : (i + j) / 2 / (values.length - 1);
    for (let k = i; k <= j; k++) out[idx[k]![1]] = pct;
    i = j + 1;
  }
  return out;
}

const LABEL: Record<UseCase, string> = {
  coding: "coding", math: "math", reasoning: "reasoning", writing: "writing", agents: "agentic tasks",
  knowledge: "factual knowledge", multilingual: "non-English use", vision: "vision",
  instruction_following: "instruction following", general: "overall preference",
};

function fmtPrice(p: number): string {
  return p >= 10 ? `$${p.toFixed(0)}` : p >= 1 ? `$${p.toFixed(2)}` : `$${p.toFixed(3)}`;
}

function reasonsFor(r: Omit<Recommendation, "reasons" | "paretoOptimal">, weights: [UseCase, number][],
                    medianPrice: number | null, n: Needs, signals: Predictions["org_signals"]): Reason[] {
  const out: Reason[] = [];
  const m = r.model;
  // strengths: the strongest chosen use cases
  const uc = weights
    .map(([k]) => [k, m.use_cases[k] ?? null, m.use_case_coverage[k] ?? 0] as const)
    .filter(([, p]) => p != null && p >= 80)
    .sort((a, b) => (b[1] ?? 0) - (a[1] ?? 0));
  for (const [k, p, cov] of uc.slice(0, 2)) {
    const top = Math.max(1, Math.round(100 - (p ?? 0)));
    out.push({ kind: "strength", text: `Top ${top}% in ${LABEL[k]}${cov < 0.5 ? " (mostly predicted)" : ""}` });
  }
  if (r.blendedPrice != null && medianPrice != null && medianPrice > 0) {
    const ratio = medianPrice / Math.max(r.blendedPrice, 1e-9);
    if (ratio >= 1.5) out.push({ kind: "strength", text: `${ratio >= 10 ? Math.round(ratio) : ratio.toFixed(1)}× cheaper than the median candidate (${fmtPrice(r.blendedPrice)}/M tokens)` });
    else if (ratio <= 1 / 1.5) out.push({ kind: "caveat", text: `${(1 / ratio).toFixed(1)}× pricier than the median candidate (${fmtPrice(r.blendedPrice)}/M tokens)` });
  }
  if (m.usability >= 60 && m.arena_observed) out.push({ kind: "strength", text: `Usability Index ${m.usability.toFixed(0)} with a measured Arena rating` });
  if (m.open_weight) out.push({ kind: "strength", text: "Open weights: can be self-hosted" });
  if ((m.context ?? 0) >= 1_000_000) out.push({ kind: "strength", text: `${Math.round((m.context ?? 0) / 1e6)}M-token context` });

  // caveats
  if (!m.arena_observed) out.push({ kind: "caveat", text: `Not rated on Arena yet: preference predicted (±${Math.round(1.64 * m.arena_se)} Elo, 90%)` });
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

export function recommend(data: Predictions, needs: Needs): Result {
  const n: Required<Pick<Needs, "costWeight" | "riskWeight" | "uncertaintyWeight" | "surface" | "limit">> & Needs = {
    costWeight: 0.3, riskWeight: 0, uncertaintyWeight: 0.5, surface: "api", limit: 10, ...needs,
  };
  const covered = Object.values(data.org_signals).map((s) => s.risk[n.surface]).sort((a, b) => a - b);
  const riskPrior = covered.length ? covered[Math.floor(covered.length / 2)]! : 0;
  const weights = normWeights(n.useCases);
  const ids = new Set(data.models.map((m) => m.id));

  const excluded: Excluded[] = [];
  const pool: ModelRow[] = [];
  for (const m of data.models) {
    const why = filterReason(m, n, ids);
    if (why) excluded.push({ id: m.id, reason: why });
    else pool.push(m);
  }

  const prices = pool.map(blendedPrice);
  const known = prices.filter((p): p is number => p != null);
  const cheapPct = percentiles(prices.map((p) => (p == null ? -Infinity : -Math.log(Math.max(p, 1e-6)))));
  const sorted = [...known].sort((a, b) => a - b);
  const medianPrice = sorted.length ? sorted[Math.floor(sorted.length / 2)]! : null;

  const scored = pool.map((m, i) => {
    let q = 0, cov = 0, wsum = 0;
    for (const [k, w] of weights) {
      const p = m.use_cases[k] ?? m.use_cases.general ?? null;
      const c = m.use_cases[k] != null ? (m.use_case_coverage[k] ?? 0) : 0;
      if (p == null) continue;
      q += w * (p / 100);
      cov += w * c;
      wsum += w;
    }
    const quality = wsum > 0 ? q / wsum : 0;
    const coverage = wsum > 0 ? cov / wsum : 0;
    const confidence = 0.7 * coverage + 0.3 * (m.arena_observed ? 1 : 0);
    const usability = m.usability / 100;
    const value = prices[i] == null ? 0 : cheapPct[i]!;
    const sig = data.org_signals[m.org];
    const providerRisk = sig ? sig.risk[n.surface] : riskPrior;
    const riskPenalty = n.riskWeight * RISK_PENALTY * providerRisk;
    const uncertaintyPenalty = n.uncertaintyWeight * UNCERTAINTY_PENALTY * (1 - confidence);
    const base = (quality + W_USABILITY * usability + n.costWeight * value) / (1 + W_USABILITY + n.costWeight);
    const potential = Math.max(0, 100 * base - riskPenalty);
    const score = Math.max(0, potential - uncertaintyPenalty);
    const r = {
      model: m, score, potential,
      components: { quality: 100 * quality, usability: 100 * usability, value: 100 * value, riskPenalty, uncertaintyPenalty },
      confidence,
      confidenceLabel: (confidence >= SAFE_CONFIDENCE ? "measured" : confidence >= 0.25 ? "partly predicted" : "mostly predicted") as Recommendation["confidenceLabel"],
      blendedPrice: prices[i] ?? null,
      providerRisk, providerCovered: !!sig,
    };
    return { ...r, reasons: reasonsFor(r, weights, medianPrice, n, data.org_signals), paretoOptimal: false };
  });

  // Pareto frontier on (quality ↑, price ↓) among priced candidates
  const priced = scored.filter((r) => r.blendedPrice != null).sort((a, b) => a.blendedPrice! - b.blendedPrice! || b.components.quality - a.components.quality);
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
  const highPotential = [...scored].sort((a, b) => b.potential - a.potential)
    .find((r) => r.confidence < SAFE_CONFIDENCE && (!safe || r.potential > safe.potential)) ?? null;
  const budget = medianPrice == null ? null
    : ranked.find((r) => r.blendedPrice != null && r.blendedPrice <= medianPrice / 4 && r.model.id !== best?.model.id) ?? null;

  return {
    ranked: ranked.slice(0, n.limit),
    picks: { best, safe, highPotential, budget },
    pareto: priced.filter((r) => r.paretoOptimal),
    excluded,
    candidates: pool.length,
  };
}

export function warningsOf(m: ModelRow, kind?: Warning["kind"]): Warning[] {
  return kind ? m.warnings.filter((w) => w.kind === kind) : m.warnings;
}
