// Shapes of data/exports/predictions.json (written by `python -m pipeline train`).

export const USE_CASES = [
  "coding", "math", "reasoning", "writing", "agents", "knowledge",
  "multilingual", "vision", "instruction_following", "general",
] as const;
export type UseCase = (typeof USE_CASES)[number];

export const SURFACES = ["api", "subscription", "consumer_app", "open_weights"] as const;
export type Surface = (typeof SURFACES)[number];

export interface Warning {
  kind: "retired" | "scheduled" | "recent";
  date: string;
  type: string;
  title: string;
  surface: string[];
}

export interface ModelRow {
  id: string;
  name: string;
  org: string;
  usability: number;                       // 0–100
  usability_range: [number, number];
  status: string;
  preference: number;
  arena_rating: number;
  arena_observed: boolean;
  arena_source: string;
  arena_se: number;
  usage_share_28d: number | null;
  use_cases: Partial<Record<UseCase, number | null>>;          // percentile 0–100 among current models
  use_case_coverage: Partial<Record<UseCase, number>>;         // share of the use case's tasks measured
  price_in: number | null;                 // $ per million tokens
  price_out: number | null;
  context: number | null;
  open_weight: boolean | null;
  reasoning: boolean;
  tools: boolean | null;
  vision: boolean;
  snapshot_of: string | null;
  warnings: Warning[];
  first_seen: string | null;
}

export interface OrgSignal {
  risk: Record<Surface, number>;
  recent: { id: string; date: string; type: string; title: string; surface: string[]; severity: number }[];
}

export interface Predictions {
  generated_at: string;
  as_of: string;
  usage_available: boolean;
  models: ModelRow[];
  org_signals: Record<string, OrgSignal>;
}
