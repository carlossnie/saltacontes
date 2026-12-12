// Node module hook: the engine imports "/static/…"; serve those from the repo's frontend/ (dev only).
const FRONT = new URL("../../frontend/", import.meta.url);
export async function resolve(spec, ctx, next) {
  if (spec.startsWith("/static/")) return { url: new URL(spec.slice(8), FRONT).href, shortCircuit: true };
  return next(spec, ctx);
}
