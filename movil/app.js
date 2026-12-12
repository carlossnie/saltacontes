// The phone app: one page, hash routes, each screen a module loaded the first time it is opened.
// Routes: #/ home · #/hola first run · #/biblioteca · #/llegir/<id> · #/escriure · #/jocs · #/parlar[/<id>] · #/ajustos
import { aplica, ajust } from "./nucli/ajustos.js";
import { calla } from "./nucli/api.js";
import { oblidaGuia } from "./nucli/ui.js";

aplica();

const PANTALLES = {
  "": () => import("./pantalles/inici.js"),
  hola: () => import("./pantalles/hola.js"),
  biblioteca: () => import("./pantalles/biblioteca.js"),
  llegir: () => import("./pantalles/llegir.js"),
  escriure: () => import("./pantalles/escriure.js"),
  jocs: () => import("./pantalles/jocs.js"),
  parlar: () => import("./pantalles/parlar.js"),
  ajustos: () => import("./pantalles/ajustos.js"),
};

const app = document.getElementById("app");
let desmunta = null;
let torn = 0;

async function mostra() {
  const [nom = "", ...params] = location.hash.replace(/^#\/?/, "").split("/").map(decodeURIComponent);
  // first run: the child says hello (nickname, colour) before anything else
  const ruta = !ajust("benvingut") && nom !== "hola" && nom !== "ajustos" ? "hola" : (PANTALLES[nom] ? nom : "");
  const meu = ++torn;
  calla();
  oblidaGuia();
  const modul = await PANTALLES[ruta]();
  if (meu !== torn) return;
  try { desmunta?.(); } catch { /* old screen already gone */ }
  document.querySelectorAll("dialog.full").forEach((d) => d.close());
  const el = document.createElement("main");
  el.className = `pantalla p-${ruta || "inici"}`;
  app.replaceChildren(el);
  scrollTo(0, 0);
  desmunta = (await modul.munta(el, params)) || null;
  el.querySelector("h1")?.setAttribute("tabindex", "-1");
}

addEventListener("hashchange", mostra);
mostra();

// installable and instant to open again: the service worker keeps every file of this version on the phone (never the
// child's data). On every opening, and when the app comes back to the front, ask the laptop for its version: a new
// one installs a new worker (sw.js?v=<hash>), which takes over, and the page reloads once onto the new code.
if ("serviceWorker" in navigator && !/[?&]sensesw\b/.test(location.search)) {
  const sw = navigator.serviceWorker;
  let teniaVersio = !!sw.controller;
  sw.addEventListener("controllerchange", () => { if (teniaVersio) location.reload(); teniaVersio = true; });
  const comprova = async () => {
    try {
      const r = await fetch("/api/movil/versio", { cache: "no-store" });
      if (!r.ok) return;
      const { versio } = await r.json();
      if (versio && versio !== versioActual()) await sw.register(`/movil/sw.js?v=${versio}`, { scope: "/movil/", updateViaCache: "none" });
    } catch { /* offline: keep the version we have */ }
  };
  addEventListener("load", comprova);
  document.addEventListener("visibilitychange", () => { if (document.visibilityState === "visible") comprova(); });
}

/** The version this page runs (the hash in the active service worker's URL), or "" before the first install. */
function versioActual() {
  const u = navigator.serviceWorker?.controller?.scriptURL;
  return u ? new URL(u).searchParams.get("v") || "" : "";
}
