// The header of every paper page: optional back arrow, the Saltacontes logo, an optional centre slot (the library's
// mode toggle), and on the right the home-language selector (globe + code, endonyms, right-to-left where needed) and
// the avatar with the profile menu (Configuració, which holds the profile, the theme and the help; Canvia d'usuari; Surt).
// Both menus: aria-expanded, arrow keys, Home/End, Escape returns focus, Tab or a click outside closes.
import { capSVG } from "./personatge.js";
import { ajust, desa, escolta } from "./ajustos.js";
import { anuncia } from "./anuncia.js";
import { botoTema } from "./boto-tema.js";

export const LLENGUES = [
  { codi: "es", nom: "Español" },
  { codi: "en", nom: "English" },
  { codi: "fr", nom: "Français" },
  { codi: "ar", nom: "العربية", dir: "rtl" },
  { codi: "ur", nom: "اردو", dir: "rtl" },
  { codi: "uk", nom: "Українська" },
  { codi: "ru", nom: "Русский" },
  { codi: "ro", nom: "Română" },
  { codi: "pt", nom: "Português" },
  { codi: "zh", nom: "中文" },
  { codi: "am", nom: "አማርኛ" },
];

const CONFIG = "/static/configuracio/index.html";
const CLAU_TORNA = "saltacontes.tornaConfig"; // the page that opened the settings: their back arrow returns there

/** Where the settings' back arrow goes: the page they were opened from (same origin, never the settings), else `perDefecte`. */
export function tornaDeConfiguracio(perDefecte = "/") {
  let on = null;
  try { on = sessionStorage.getItem(CLAU_TORNA); } catch { /* storage off */ }
  if (!on && document.referrer) on = document.referrer;
  const segura = urlSegura(on);
  return segura && !segura.startsWith(CONFIG) ? segura : perDefecte;
}
const obreConfiguracio = () => {
  if (!location.pathname.startsWith(CONFIG)) {
    try { sessionStorage.setItem(CLAU_TORNA, location.pathname + location.search + location.hash); } catch { /* storage off */ }
  }
  location.href = CONFIG;
};
const CTRL_RE = /[\x00-\x1f\x7f]/;

/** Allow only same-origin http(s) navigation URLs; reject javascript:, data:, and external hosts. */
export function urlSegura(url) {
  if (typeof url !== "string" || !url.trim() || CTRL_RE.test(url)) return null;
  try {
    const origin = typeof location !== "undefined" ? location?.origin : null;
    if (!origin) return null;
    const u = new URL(url, origin);
    if (u.origin !== origin || !["http:", "https:"].includes(u.protocol)) return null;
    return u.pathname + u.search + u.hash;
  } catch {
    return null;
  }
}
const nou = (tag, props = {}, ...fills) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (k === "text") e.textContent = v;
    else if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v);
  }
  e.append(...fills);
  return e;
};
const svgIcona = (d, extra = "") => {
  const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("width", "24");
  s.setAttribute("height", "24");
  for (const tros of d.split("|")) {
    const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
    p.setAttribute("d", tros);
    p.setAttribute("fill", "none");
    p.setAttribute("stroke", "currentColor");
    p.setAttribute("stroke-width", "2.2");
    p.setAttribute("stroke-linecap", "round");
    p.setAttribute("stroke-linejoin", "round");
    s.append(p);
  }
  if (extra) s.classList.add(extra);
  return s;
};
export const ICONES = {
  enrere: "M15 5 L8 12 L15 19",
  globus: "M12 3 a9 9 0 1 0 0.01 0 Z|M3.5 12 H20.5|M12 3 C8.5 7 8.5 17 12 21|M12 3 C15.5 7 15.5 17 12 21",
};

/** A menu button + popup list with full keyboard support. `elements()` returns the focusable items. */
export function desplegable(boto, llista, { elements = () => [...llista.querySelectorAll("[role^=menuitem]")] } = {}) {
  const obert = () => boto.getAttribute("aria-expanded") === "true";
  const tanca = (retorna = true) => {
    if (!obert()) return;
    boto.setAttribute("aria-expanded", "false");
    llista.hidden = true;
    if (retorna) boto.focus();
  };
  const obre = (quin = 0) => {
    for (const altre of document.querySelectorAll(".desplegable [aria-expanded=true]")) if (altre !== boto) altre.click();
    boto.setAttribute("aria-expanded", "true");
    llista.hidden = false;
    const els = elements();
    const marcat = els.findIndex((e) => e.getAttribute("aria-checked") === "true" && e.getAttribute("role") === "menuitemradio");
    (els.at(quin === "marcat" ? Math.max(0, marcat) : quin) || els[0])?.focus();
  };
  boto.setAttribute("aria-expanded", "false");
  llista.hidden = true;
  boto.addEventListener("click", () => (obert() ? tanca() : obre("marcat")));
  boto.addEventListener("keydown", (e) => {
    if (e.key === "ArrowDown") { e.preventDefault(); obre(0); }
    if (e.key === "ArrowUp") { e.preventDefault(); obre(-1); }
  });
  llista.addEventListener("keydown", (e) => {
    const els = elements();
    const i = els.indexOf(document.activeElement);
    const mou = (j) => { e.preventDefault(); els.at(j % els.length)?.focus(); };
    if (e.key === "ArrowDown") mou(i + 1);
    else if (e.key === "ArrowUp") mou(i - 1);
    else if (e.key === "Home") mou(0);
    else if (e.key === "End") mou(-1);
    else if (e.key === "Escape") { e.preventDefault(); tanca(); }
    else if (e.key === "Tab") tanca(false);
    else if (e.key.length === 1 && /\S/.test(e.key)) { // type-ahead
      const k = els.findIndex((el, n) => n > i && el.textContent.trim().toLowerCase().startsWith(e.key.toLowerCase()));
      if (k >= 0) mou(k);
    }
  });
  document.addEventListener("pointerdown", (e) => { if (obert() && !boto.contains(e.target) && !llista.contains(e.target)) tanca(false); });
  return { obre, tanca };
}

function selectorLlengua() {
  const codi = nou("span", { class: "codi-llengua" });
  const boto = nou("button", { type: "button", class: "boto-icona globus", "aria-haspopup": "menu" }, svgIcona(ICONES.globus), codi);
  const llista = nou("ul", { role: "menu", class: "llista", "aria-label": "La meva llengua de casa" });
  const pinta = () => {
    const actual = ajust("llengua");
    const l = LLENGUES.find((x) => x.codi === actual) || LLENGUES[0];
    codi.textContent = l.codi.toUpperCase();
    boto.setAttribute("aria-label", `La meva llengua de casa: ${l.nom}`);
    for (const li of llista.children) li.setAttribute("aria-checked", String(li.dataset.codi === l.codi));
  };
  for (const l of LLENGUES) {
    const li = nou("li", { role: "menuitemradio", tabindex: "-1", lang: l.codi, dir: l.dir || "ltr", "data-codi": l.codi },
      nou("span", { text: l.nom }), nou("span", { class: "codi", text: l.codi.toUpperCase(), "aria-hidden": "true" }));
    const tria = () => {
      desa("llengua", l.codi);
      pinta();
      menu.tanca();
      anuncia(`Ajuda en ${l.nom}`);
    };
    li.addEventListener("click", tria);
    li.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); tria(); } });
    llista.append(li);
  }
  const menu = desplegable(boto, llista);
  pinta();
  escolta((_, canvis) => { if ("llengua" in canvis) pinta(); });
  return nou("div", { class: "desplegable" }, boto, llista);
}

function menuPerfil() {
  const cara = nou("span", { class: "cara" });
  const pintaCara = () => { cara.innerHTML = capSVG(ajust("avatar")); }; // fixed markup: only the colour map varies
  const nom = ajust("alumne") || "Saltacontes";
  const boto = nou("button", { type: "button", class: "avatar", "aria-haspopup": "menu", "aria-label": `El meu perfil: ${nom}` }, cara);
  const nomEl = nou("strong", { text: nom });
  const item = (text, accio) => {
    const li = nou("li", { role: "menuitem", tabindex: "-1" }, nou("span", { text }));
    const fes = () => { menu.tanca(false); accio(); };
    li.addEventListener("click", fes);
    li.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); fes(); } });
    return li;
  };
  const surt = (on) => { try { localStorage.removeItem("sessio"); } catch { /* */ } location.href = urlSegura(on) || "/"; };
  const llista = nou("ul", { role: "menu", class: "llista dreta", "aria-label": "Menú del perfil" },
    nou("li", { class: "qui", role: "presentation" }, nomEl, nou("span", { text: `Classe ${ajust("classe")}` })),
    item("Configuració", obreConfiguracio), // one door: profile, look, help all live there (#289)
    item("Canvia d'usuari", () => surt("/static/entrar/index.html")),
    item("Surt", () => surt("/static/benvinguda/index.html")),
  );
  const menu = desplegable(boto, llista);
  pintaCara();
  escolta((a, canvis) => {
    const tot = !Object.keys(canvis).length; // a section reset or another tab
    if (tot || "avatar" in canvis) pintaCara();
    if (tot || "alumne" in canvis) { // the settings page renames the child live
      nomEl.textContent = a.alumne || "Saltacontes";
      boto.setAttribute("aria-label", `El meu perfil: ${nomEl.textContent}`);
    }
  });
  return nou("div", { class: "desplegable" }, boto, llista);
}

/**
 * Fill `<header class="capcalera">`: `{ tornar: url | null, etiquetaTornar, centre: Element | null }`.
 * Returns { capcalera, tornar } (the back link, so pages can hook the iris on it).
 */
export function muntaCapcalera(capcalera = document.querySelector(".capcalera"), { tornar = null, etiquetaTornar = "Torna", centre = null } = {}) {
  if (!capcalera) return { capcalera: null, tornar: null };
  capcalera.replaceChildren();
  let enrere = null;
  const tornarSegur = tornar ? urlSegura(tornar) : null;
  if (tornarSegur) {
    enrere = nou("a", { href: tornarSegur, class: "boto-icona enrere", "aria-label": etiquetaTornar, "data-iris": "" }, svgIcona(ICONES.enrere));
    capcalera.append(enrere);
  }
  const logo = nou("a", { href: "/", class: "logo", "aria-label": "Saltacontes, a l'inici", "data-iris": "" });
  for (const [i, lletra] of [..."Saltacontes"].entries()) logo.append(nou("span", { text: lletra, style: `--i:${i}`, "aria-hidden": "true" }));
  capcalera.append(logo);
  if (centre) capcalera.append(nou("div", { class: "centre" }, centre));
  capcalera.append(nou("div", { class: "accions" }, botoTema(), selectorLlengua(), menuPerfil()));
  return { capcalera, tornar: enrere };
}
