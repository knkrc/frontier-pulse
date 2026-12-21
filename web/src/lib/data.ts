// The app's data: the pipeline exports, copied into src/lib/data/ by scripts/sync-data.mjs.
// Everything is static JSON bundled at build time; there is no server and no API call.
import predictionsJson from "./data/predictions.json";
import eventsJson from "./data/events.json";
import historyJson from "./data/history.json";
import type { ModelRow, Predictions } from "./recommender/index.ts";

export type Interval = [number, number, number];            // forecast, lo90, hi90

export interface AppModel extends ModelRow {
  rating_forecast: Partial<Record<"d30" | "d60" | "d90", Interval>>;
}

export interface OutlookRow { who: string; p: number; kind: "incumbent" | "new release" }

export interface EventTypeEffect {
  type: string; n_events: number; raw_mean: number | null; pooled: number; se: number; tau2: number; direction: number;
}

export interface AppPredictions extends Predictions {
  models: AppModel[];
  frontier: {
    elo_per_month: number;
    current_top: number;
    leader: string;
    window_days: number;
    turnover_90d: { h: number; n_origins: number; p_new_leader: number; new_leader_orgs: Record<string, number> };
    leader_outlook_90d: OutlookRow[];
  };
  event_model: EventTypeEffect[] | { status: string };
  attribution: string[];
}

export interface LoggedEvent {
  id: string;
  date: string;
  announced: string | null;
  started: string | null;
  ended: string | null;
  org: string;
  type: string;
  direction: number;               // −1 bad for users, +1 good
  models: string[];
  surface: string[];
  severity: number;                // 1–3
  confidence: "confirmed" | "reported" | "alleged";
  title: string;
  summary: string;
  sources: string[];
}

export interface Impact {
  event_id: string; type: string; org: string;
  outcome: string | null; unit: string | null; status: string; flags: string;
  effect_short: number | null; effect_long: number | null;
  pct_short: number | null; pct_long: number | null;
  p_short: number | null; p_long: number | null;
}

export interface History {
  dates: string[];
  frontier: { top: (number | null)[]; leader: (string | null)[] };
  orgs: Record<string, (number | null)[]>;
}

export const P = predictionsJson as unknown as AppPredictions;
export const EVENTS = (eventsJson as unknown as { events: LoggedEvent[] }).events;
export const IMPACTS = (eventsJson as unknown as { impacts: Impact[] }).impacts;
export const HISTORY = historyJson as unknown as History;

export const AS_OF = P.as_of;
export const REPO_URL = "https://github.com/knkrc/frontier-pulse";
/** Public address of the site, for share previews and canonical links (no trailing slash). */
export const SITE_URL = "https://knkrc.github.io/frontier-pulse";

const BY_ID = new Map(P.models.map((m) => [m.id, m]));
export const modelById = (id: string): AppModel | undefined => BY_ID.get(id);

/** Retired (deprecation in effect) or a dated snapshot of another listed model. */
export const isRetired = (m: ModelRow): boolean => m.warnings.some((w) => w.kind === "retired");
export const isLive = (m: ModelRow): boolean => !isRetired(m) && !m.snapshot_of;

const byUsability = (a: ModelRow, b: ModelRow) => b.usability - a.usability;
export const LIVE = P.models.filter(isLive).sort(byUsability);
export const measured = (n = Infinity): AppModel[] => LIVE.filter((m) => m.arena_observed).slice(0, n);
export const predicted = (n = Infinity): AppModel[] => LIVE.filter((m) => !m.arena_observed).slice(0, n);

/** Rank among live models with a measured Arena rating (1-based), or null. */
export function measuredRank(id: string): number | null {
  const i = measured().findIndex((m) => m.id === id);
  return i < 0 ? null : i + 1;
}

export const ORGS = [...new Set(P.models.map((m) => m.org))].sort();

const newestFirst = (a: LoggedEvent, b: LoggedEvent) => (a.date < b.date ? 1 : a.date > b.date ? -1 : 0);
export const PAST_EVENTS = EVENTS.filter((e) => e.date <= AS_OF).sort(newestFirst);
export const UPCOMING_EVENTS = EVENTS.filter((e) => e.date > AS_OF).sort((a, b) => -newestFirst(a, b));
export const eventById = (id: string) => EVENTS.find((e) => e.id === id);

/** Events that name the model (or, with `orgWide`, any event of its company). */
export function eventsForModel(m: ModelRow, orgWide = false): LoggedEvent[] {
  return EVENTS.filter((e) => e.models.includes(m.id) || (orgWide && e.org === m.org && e.models.length === 0))
    .sort(newestFirst);
}

export const eventModelReady = Array.isArray(P.event_model);
