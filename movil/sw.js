// Service worker of the phone app. Each version (a hash of the app's files, from /api/movil/versio) lives in its own
// cache: every file of the app is kept on the phone, so opening it and changing screen never waits on the laptop or
// the tunnel. app.js registers this file as sw.js?v=<hash>; a new hash is a new worker that downloads the whole new
// version, takes over and reloads the page, so a phone never mixes or keeps old code.
// Never stores anything the child says, writes or photographs: /api is always the network.
const V = new URL(location.href).searchParams.get("v") || "0";
const VERSIO = `saltacontes-movil-${V}`;
const COVERS = "saltacontes-portades-1";

self.addEventListener("install", (e) => {
  e.waitUntil((async () => {
    const r = await fetch("/api/movil/versio", { cache: "no-store" });
    const { fitxers = [] } = r.ok ? await r.json() : {};
    const c = await caches.open(VERSIO);
    // bypass the HTTP cache: a stale copy of one module would break the new version
    await Promise.all(fitxers.map((f) => fetch(f, { cache: "reload" }).then((x) => (x.ok ? c.put(f, x) : null)).catch(() => null)));
    await self.skipWaiting();
  })());
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== VERSIO && k !== COVERS).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

// the app's own files: this version's cache first, the network only for a file it does not have
async function app(req) {
  const c = await caches.open(VERSIO);
  const desat = await c.match(req, { ignoreSearch: true });
  if (desat) return desat;
  const r = await fetch(req);
  if (r.ok) c.put(req, r.clone());
  return r;
}

// covers never change under the same name: the cache at once, refreshed behind
async function portada(req) {
  const c = await caches.open(COVERS);
  const desat = await c.match(req);
  const xarxa = fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; }).catch(() => desat);
  return desat || xarxa;
}

self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (u.pathname.startsWith("/api/")) return; // always live, never cached
  if (u.pathname.startsWith("/movil/") && !u.pathname.endsWith("/sw.js")) e.respondWith(app(e.request));
  else if (/^\/static\/comu\/portades\/[\w.-]+\.(webp|png|jpg)$/.test(u.pathname)) e.respondWith(portada(e.request));
});
