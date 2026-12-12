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

// installable and fast to open again: the service worker keeps the app's own files (never the child's data)
if ("serviceWorker" in navigator && !/[?&]sensesw\b/.test(location.search)) {
  addEventListener("load", () => navigator.serviceWorker.register("/movil/sw.js", { scope: "/movil/" }).catch(() => {}));
}
