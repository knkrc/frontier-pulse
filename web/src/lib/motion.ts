// Motion helpers. One rule for the whole app: motion explains a change, it never loops, and it is
// switched off when the reader asks for reduced motion.

export const reducedMotion = (): boolean =>
  typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** Svelte attachment: call `fn` once when the element first scrolls into view. Use: {@attach inview(fn)} */
export const inview = (fn: () => void) => (node: Element) => {
  if (reducedMotion() || typeof IntersectionObserver === "undefined") {
    fn();
    return;
  }
  const io = new IntersectionObserver((entries) => {
    if (entries.some((e) => e.isIntersecting)) {
      io.disconnect();
      fn();
    }
  }, { threshold: 0.2 });
  io.observe(node);
  return () => io.disconnect();
};
