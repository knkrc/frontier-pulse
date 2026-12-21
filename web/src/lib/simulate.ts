// "What if company X does Y?" — the event simulator.
//
// Three answers, each labelled with how much evidence is behind it:
//  1. Provider risk: the same time-decayed formula the pipeline uses (models/org_signals.py),
//     recomputed with the hypothetical event added. Deterministic, always available.
//  2. Ranking change: the recommender re-run with that risk, so you see which models move.
//  3. Usage effect: the pooled effect of past events of the same type on usage share
//     (models/event_effect.py). Only when the pipeline has usage data to fit it.
import type { EventTypeEffect, LoggedEvent } from "./data.ts";
import type { Predictions, Surface } from "./recommender/index.ts";
import { SURFACES } from "./recommender/index.ts";

export const HALF_LIFE_DAYS = 180;
export const SCALE = 4;
export const CONFIDENCE: Record<string, number> = { confirmed: 1, reported: 0.7, alleged: 0.4 };

export interface Hypothetical {
  org: string;
  type: string;
  severity: 1 | 2 | 3;
  surfaces: Surface[];
}

const days = (a: string, b: string) => (new Date(`${b}T00:00:00Z`).getTime() - new Date(`${a}T00:00:00Z`).getTime()) / 864e5;

/** Event weight on `today`: severity × confidence × 0.5^(age / half-life). Future and positive events weigh 0. */
export function weight(e: Pick<LoggedEvent, "date" | "direction" | "severity" | "confidence">, today: string): number {
  const age = days(e.date, today);
  if (e.direction >= 0 || age < 0) return 0;
  return e.severity * (CONFIDENCE[e.confidence] ?? 0.5) * 0.5 ** (age / HALF_LIFE_DAYS);
}

export const riskFromWeight = (w: number): number => 1 - Math.exp(-w / SCALE);

/** The recommender's stand-in risk for a company the log doesn't cover: the median of covered companies. */
export function medianRisk(data: Predictions): Record<Surface, number> {
  const out = {} as Record<Surface, number>;
  for (const s of SURFACES) {
    const v = Object.values(data.org_signals).map((x) => x.risk[s]).sort((a, b) => a - b);
    out[s] = v.length ? v[Math.floor(v.length / 2)]! : 0;
  }
  return out;
}

/** Risk per surface for one company, optionally with a hypothetical event happening today.
 *  `prior` (for companies the log doesn't cover) is converted back to an event weight and kept. */
export function orgRisk(events: LoggedEvent[], org: string, today: string, extra?: Hypothetical,
                        prior?: Record<Surface, number>): Record<Surface, number> {
  const out = {} as Record<Surface, number>;
  for (const s of SURFACES) {
    let w = events.filter((e) => e.org === org && e.surface.includes(s)).reduce((t, e) => t + weight(e, today), 0);
    if (prior) w += -SCALE * Math.log(1 - Math.min(prior[s], 0.999));
    if (extra && extra.org === org && extra.surfaces.includes(s)) w += extra.severity * CONFIDENCE.confirmed!;
    out[s] = Math.round(riskFromWeight(w) * 1000) / 1000;
  }
  return out;
}

/** A copy of the predictions with one company's risk replaced, for re-running the recommender. */
export function withRisk(data: Predictions, org: string, risk: Record<Surface, number>): Predictions {
  const prev = data.org_signals[org];
  return { ...data, org_signals: { ...data.org_signals, [org]: { risk, recent: prev?.recent ?? [] } } };
}

export interface UsageEffect {
  status: "ok" | "insufficient data";
  pct?: number; lo90?: number; hi90?: number; nEvents?: number;
}

/** Pooled effect on usage share for an event type, scaled to severity (same as event_effect.scenario). */
export function usageEffect(model: EventTypeEffect[] | { status: string }, type: string, severity: number): UsageEffect {
  if (!Array.isArray(model)) return { status: "insufficient data" };
  const r = model.find((x) => x.type === type);
  if (!r) return { status: "insufficient data" };
  const mu = (r.pooled * severity) / 2;
  const sd = (Math.sqrt(r.se ** 2 + r.tau2) * severity) / 2;
  return { status: "ok", pct: Math.expm1(mu), lo90: Math.expm1(mu - 1.64 * sd), hi90: Math.expm1(mu + 1.64 * sd), nEvents: r.n_events };
}

/** Past events of the same type (any company first, this company highlighted by the caller). */
export function analogues(events: LoggedEvent[], type: string, today: string): LoggedEvent[] {
  return events.filter((e) => e.type === type && e.date <= today).sort((a, b) => (a.date < b.date ? 1 : -1));
}
