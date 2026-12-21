// Display helpers: names, labels and number formats used across the app.

export const ORG_NAMES: Record<string, string> = {
  openai: "OpenAI", google: "Google", anthropic: "Anthropic", xai: "xAI", deepseek: "DeepSeek",
  meta: "Meta", qwen: "Qwen", mistral: "Mistral", zai: "Z.ai", moonshot: "Moonshot", xiaomi: "Xiaomi",
  minimax: "MiniMax", "thinking-machines": "Thinking Machines", nvidia: "NVIDIA", amazon: "Amazon",
  cohere: "Cohere", microsoft: "Microsoft", reflection: "Reflection", bytedance: "ByteDance",
  tencent: "Tencent", baidu: "Baidu", ai21: "AI21", ibm: "IBM", "perplexity": "Perplexity",
  inception: "Inception", liquid: "Liquid", stepfun: "StepFun", nousresearch: "Nous Research",
};

export const orgName = (o: string): string =>
  ORG_NAMES[o] ?? o.split("-").map((w) => w.charAt(0).toUpperCase() + w.slice(1)).join(" ");

export const EVENT_TYPES: Record<string, string> = {
  price_increase: "Price increase", price_decrease: "Price cut", rate_limit_cut: "Limit cut",
  rate_limit_increase: "Limit raise", deprecation: "Retirement", quality_regression: "Quality regression",
  outage: "Outage", policy_change: "Policy change", access_restriction: "Access restriction",
  safety_incident: "Safety incident", corporate_controversy: "Controversy", open_weight_release: "Open weights",
};
export const typeLabel = (t: string): string => EVENT_TYPES[t] ?? t.replace(/_/g, " ");

export const SURFACE_LABELS: Record<string, string> = {
  api: "API", subscription: "Subscription", consumer_app: "Consumer app", open_weights: "Open weights",
};
export const surfaceLabel = (s: string): string => SURFACE_LABELS[s] ?? s.replace(/_/g, " ");

export const USE_CASE_LABELS: Record<string, string> = {
  coding: "Coding", math: "Math", reasoning: "Reasoning", writing: "Writing", agents: "Agents",
  knowledge: "Knowledge", multilingual: "Non-English", vision: "Vision",
  instruction_following: "Instructions", general: "Overall",
};

/** Advisory level by severity: 1 advisory, 2 watch, 3 warning. Positive events are improvements. */
export const LEVELS: Record<number, string> = { 1: "Advisory", 2: "Watch", 3: "Warning" };

export function fmtPrice(p: number | null | undefined): string {
  if (p == null) return "–";
  if (p === 0) return "free";
  return p >= 10 ? `$${p.toFixed(0)}` : p >= 1 ? `$${p.toFixed(2)}` : `$${p.toFixed(3)}`;
}

export function fmtCtx(c: number | null | undefined): string {
  if (!c) return "–";
  return c >= 1e6 ? `${(c / 1e6).toFixed(1).replace(/\.0$/, "")}M` : `${Math.round(c / 1e3)}K`;
}

const utc = (d: string) => new Date(`${d}T00:00:00Z`);
export const fmtDate = (d: string): string =>
  utc(d).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
export const shortDate = (d: string): string =>
  utc(d).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });
export const monthYear = (d: string): string =>
  utc(d).toLocaleDateString("en-US", { month: "long", year: "numeric", timeZone: "UTC" });

export const pct = (p: number, digits = 0): string => `${(p * 100).toFixed(digits)}%`;
export const signed = (v: number, digits = 1): string => `${v >= 0 ? "+" : "−"}${Math.abs(v).toFixed(digits)}`;

/** Days between two ISO dates (b − a). */
export const daysBetween = (a: string, b: string): number => Math.round((utc(b).getTime() - utc(a).getTime()) / 864e5);

export const addDays = (d: string, n: number): string => new Date(utc(d).getTime() + n * 864e5).toISOString().slice(0, 10);
