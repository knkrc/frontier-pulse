// Shared helpers for the Phase 6 design samples. Real data comes from data.js and the real
// recommender from recommender.js (esbuild bundle of web/src/lib/recommender).
(function () {
  const P = window.FP_PREDICTIONS;
  const live = (m) => !m.warnings.some((w) => w.kind === "retired") && !m.snapshot_of;

  const ORG = {
    openai: "OpenAI", google: "Google", anthropic: "Anthropic", xai: "xAI", deepseek: "DeepSeek",
    meta: "Meta", qwen: "Qwen", mistral: "Mistral", zai: "Z.ai", moonshot: "Moonshot", xiaomi: "Xiaomi",
    minimax: "MiniMax", "thinking-machines": "Thinking Machines", nvidia: "NVIDIA", amazon: "Amazon",
    cohere: "Cohere", microsoft: "Microsoft", reflection: "Reflection", bytedance: "ByteDance", tencent: "Tencent",
  };
  const TYPE = {
    price_increase: "Price increase", price_decrease: "Price cut", rate_limit_cut: "Limit cut",
    rate_limit_increase: "Limit raise", deprecation: "Retirement", quality_regression: "Quality regression",
    outage: "Outage", policy_change: "Policy change", access_restriction: "Access restriction",
    safety_incident: "Safety incident", corporate_controversy: "Controversy", open_weight_release: "Open weights",
  };

  const fmtPrice = (p) => (p == null ? "–" : p >= 10 ? `$${p.toFixed(0)}` : p >= 1 ? `$${p.toFixed(2)}` : `$${p.toFixed(3)}`);
  const fmtCtx = (c) => (!c ? "–" : c >= 1e6 ? `${(c / 1e6).toFixed(1).replace(/\.0$/, "")}M` : `${Math.round(c / 1e3)}K`);
  const fmtDate = (d) => new Date(d + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });
  const shortDate = (d) => new Date(d + "T00:00:00Z").toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

  window.FPX = {
    P, ORG, TYPE, fmtPrice, fmtCtx, fmtDate, shortDate,
    org: (o) => ORG[o] || o,
    measured: (n = 10) => P.models.filter((m) => live(m) && m.arena_observed).sort((a, b) => b.usability - a.usability).slice(0, n),
    predicted: (n = 3) => P.models.filter((m) => live(m) && !m.arena_observed).sort((a, b) => b.usability - a.usability).slice(0, n),
    events: (n = 6) => [...window.FP_EVENTS].filter((e) => e.date <= P.as_of).sort((a, b) => (a.date < b.date ? 1 : -1)).slice(0, n),
    upcoming: () => [...window.FP_EVENTS].filter((e) => e.date > P.as_of),
    recommend: (needs) => window.FPRec.recommend(P, needs),
    blended: (m) => window.FPRec.blendedPrice(m),
    reduced: () => window.matchMedia("(prefers-reduced-motion: reduce)").matches,
    /** Run fn once when el scrolls into view (or at once with reduced motion). */
    onView(el, fn) {
      if (!("IntersectionObserver" in window)) return fn();
      const io = new IntersectionObserver((es) => es.forEach((e) => { if (e.isIntersecting) { io.disconnect(); fn(); } }), { threshold: 0.25 });
      io.observe(el);
    },
    el(tag, attrs = {}, ...kids) {
      const n = document.createElement(tag);
      for (const [k, v] of Object.entries(attrs)) {
        if (k === "class") n.className = v;
        else if (k === "style") n.style.cssText = v;
        else if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
        else n.setAttribute(k, v);
      }
      for (const c of kids.flat()) if (c != null) n.append(c.nodeType ? c : document.createTextNode(c));
      return n;
    },
    svg(tag, attrs = {}) {
      const n = document.createElementNS("http://www.w3.org/2000/svg", tag);
      for (const [k, v] of Object.entries(attrs)) n.setAttribute(k, v);
      return n;
    },
  };
})();
