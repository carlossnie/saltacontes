// Service worker of the phone app: keeps the app's own files and the tale covers so it opens at once, even on a
// slow connection. Never stores anything the child says, writes or photographs: /api is always the network.
const VERSIO = "saltacontes-movil-4";
const COVERS = "saltacontes-portades-1";
const BASE = ["/movil/", "/movil/app.css", "/movil/app.js", "/movil/nucli/ajustos.js", "/movil/nucli/api.js",
  "/movil/nucli/ui.js", "/movil/nucli/avis.js", "/movil/nucli/nen.js", "/movil/nucli/llengues.js", "/movil/pantalles/inici.js",
  "/movil/motor/personatge.js", "/movil/motor/so.js", "/movil/motor/so_accions.js", "/movil/motor/anuncia.js",
  "/movil/fonts/andika-400-latin.woff2", "/movil/fonts/andika-700-latin.woff2", "/movil/fonts/bagel-latin.woff2"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(VERSIO).then((c) => c.addAll(BASE)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSIO && k !== COVERS).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// the app's code: the network first, so an update never mixes old and new modules (an old api.js under a new screen
// breaks its imports); the cache only when the laptop does not answer within 4 s or there is no connection
async function fresc(req) {
  const c = await caches.open(VERSIO);
  try {
    const r = await Promise.race([fetch(req), new Promise((_, no) => setTimeout(() => no(new Error("lent")), 4000))]);
    if (r.ok) c.put(req, r.clone());
    return r;
  } catch (e) {
    const desat = await c.match(req, { ignoreSearch: true });
    if (desat) return desat;
    throw e;
  }
}

// fonts, icons and covers never change under the same name: answer from the cache at once and refresh it behind
async function rapid(req, nom) {
  const c = await caches.open(nom);
  const desat = await c.match(req, { ignoreSearch: nom === VERSIO });
  const xarxa = fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => desat);
  return desat || xarxa;
}

self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (u.pathname.startsWith("/api/")) return; // always live, never cached
  if (/^\/movil\/(fonts|icones)\//.test(u.pathname)) e.respondWith(rapid(e.request, VERSIO));
  else if (u.pathname.startsWith("/movil/")) e.respondWith(fresc(e.request));
  else if (/^\/static\/comu\/portades\/[\w.-]+\.(webp|png|jpg)$/.test(u.pathname)) e.respondWith(rapid(e.request, COVERS));
});
