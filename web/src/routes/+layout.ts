// Every page is prerendered to static HTML. Trailing slashes give each page its own index.html,
// which GitHub Pages serves for model ids that contain dots (e.g. gpt-6.3-astra).
export const prerender = true;
export const trailingSlash = "always";
