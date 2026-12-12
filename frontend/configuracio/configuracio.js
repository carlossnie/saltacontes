// Settings page (docs/disseny-app.md §4 Settings, §6): every setting of comu/ajustos.js as a real form control, grouped
// in sections (tabs on a laptop, chips on a phone), a search that filters and jumps (accent-insensitive), live preview
// (each change goes through ajustos.desa, which re-applies the theme at once) and a «Restableix» per section.
// Everything stays in this browser's localStorage: this page sends nothing to the server (the voice test only asks
// /api/tts for a sample, like the reader does; the wardrobe reads the child's progress to count coins).
// #288: sections grouped in four families, each section its own sheet; the wardrobe (comu/armari.js) with a
// showroom; previews that move; a size change keeps the control under the finger; voice and sound code load on
// first use, the engine only near Aparença, the boy only while on screen.
import { capSVG, crearPersonatge } from "/static/comu/personatge.js";
import { desa, escolta, esborraTot, llegeix, restableix } from "/static/comu/ajustos.js";
import { LLENGUES, muntaCapcalera, tornaDeConfiguracio } from "/static/comu/capcalera.js";
import { arriba, enllacos, surt } from "/static/comu/transicio.js";
import { anuncia } from "/static/comu/anuncia.js";
import * as armari from "/static/comu/armari.js";

const $ = (s, el = document) => el.querySelector(s);
const nou = (tag, props = {}, ...fills) => {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(props)) {
    if (v == null || v === false) continue;
    if (k === "text") e.textContent = v;
    else if (k === "class") e.className = v;
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else e.setAttribute(k, v === true ? "" : v);
  }
  e.append(...fills.filter(Boolean));
  return e;
};
const NS = "http://www.w3.org/2000/svg";
function icona(d, classe = "icona") {
  const s = document.createElementNS(NS, "svg");
  s.setAttribute("viewBox", "0 0 24 24");
  s.setAttribute("aria-hidden", "true");
  s.setAttribute("class", classe);
  for (const tros of d.split("|")) {
    const p = document.createElementNS(NS, "path");
    p.setAttribute("d", tros);
    s.append(p);
  }
  return s;
}
const ICONES = {
  perfil: "M12 3a9 9 0 1 0 .01 0Z|M8.3 14.2c2.1 2.2 5.3 2.2 7.4 0|M9 9.6v.2|M15 9.6v.2",
  armari: "M12 6.2a2.2 2.2 0 1 1 2.2 2.2c-1.2 0-2.2.8-2.2 2v.6|M12 11 3.6 17.4c-.9.7-.4 2 .7 2h15.4c1.1 0 1.6-1.3.7-2Z",
  lectura: "M3 5.6c3.2-1.1 6.2-.8 9 1.2v13c-2.8-2-5.8-2.3-9-1.2Z|M21 5.6c-3.2-1.1-6.2-.8-9 1.2v13c2.8-2 5.8-2.3 9-1.2Z",
  so: "M4 9.4h3.6L12.2 5.6v12.8L7.6 14.6H4Z|M15.6 9.2a4 4 0 0 1 0 5.6|M18.2 6.6a7.6 7.6 0 0 1 0 10.8",
  idioma: "M12 3a9 9 0 1 0 .01 0Z|M3.5 12h17|M12 3c-3.5 4-3.5 14 0 18|M12 3c3.5 4 3.5 14 0 18",
  aparenca: "M12 3.2a8.8 8.8 0 1 0 0 17.6c1.4 0 1.9-1.1 1.3-2.1-.7-1.2.1-2.6 1.5-2.6h1.9a4.3 4.3 0 0 0 4.3-4.3C21 7 17 3.2 12 3.2Z|M7.6 11.2v.1|M10.2 7.4v.1|M14.6 7.6v.1",
  accessibilitat: "M12 3.6a1.7 1.7 0 1 0 .01 0Z|M4.8 8.6c4.8 1.3 9.6 1.3 14.4 0|M12 9.9v4.3|M12 14.2 9 20.4|M12 14.2l3 6.2",
  privacitat: "M6.3 10.8h11.4v9.2H6.3Z|M8.8 10.8V8a3.2 3.2 0 0 1 6.4 0v2.8|M12 14.4v2",
  ajuda: "M12 3a9 9 0 1 0 .01 0Z|M9.4 9.4a2.7 2.7 0 1 1 3.7 2.5c-.7.3-1.1.9-1.1 1.6v.6|M12 17.2v.2",
  sobre: "M12 3.6l2.5 5.2 5.7.8-4.1 4 1 5.7L12 16.6l-5.1 2.7 1-5.7-4.1-4 5.7-.8Z",
  restableix: "M4.6 12a7.4 7.4 0 1 0 2.2-5.3|M4.2 3.8v3.6h3.6",
  altaveu: "M4 9.4h3.6L12.2 5.6v12.8L7.6 14.6H4Z|M15.6 9.2a4 4 0 0 1 0 5.6",
  espurna: "M12 3.5v4|M12 16.5v4|M3.5 12h4|M16.5 12h4|M6 6l2.6 2.6|M15.4 15.4 18 18|M18 6l-2.6 2.6|M8.6 15.4 6 18",
  micro: "M9.2 4.6a2.8 2.8 0 0 1 5.6 0v6.2a2.8 2.8 0 0 1-5.6 0Z|M6 10.8a6 6 0 0 0 12 0|M12 16.8v3.4",
  llibre: "M3 5.6c3.2-1.1 6.2-.8 9 1.2v13c-2.8-2-5.8-2.3-9-1.2Z|M21 5.6c-3.2-1.1-6.2-.8-9 1.2v13c2.8-2 5.8-2.3 9-1.2Z",
  check: "M5 12.5l4.2 4.2L19 7",
};

// ── the sections and their settings ──
const SECCIONS = [
  { id: "perfil", nom: "Perfil" },
  { id: "armari", nom: "Armari", restableix: "armari" },
  { id: "lectura", nom: "Lectura", restableix: "lectura" },
  { id: "so", nom: "Veu i so", restableix: "so", soltes: { accent: "central", so: true } },
  { id: "idioma", nom: "Idioma", restableix: "idioma" },
  { id: "aparenca", nom: "Aparença", restableix: "aparenca", soltes: { estil: "vectorial" } },
  { id: "accessibilitat", nom: "Accessibilitat", restableix: "accessibilitat" },
  { id: "privacitat", nom: "Privacitat" },
  { id: "ajuda", nom: "Ajuda" },
  { id: "sobre", nom: "Sobre Saltacontes" },
];
const NOM_SECCIO = Object.fromEntries(SECCIONS.map((s) => [s.id, s.nom]));

const ACCENTS = [["central", "Central"], ["balear", "Balear"], ["nord-occidental", "Nord-occidental"], ["valencia", "Valencià"]];
// styles offered to children (inici.js used the same four; «Plastilina» stays in the gallery)
const ESTILS_APP = [["vectorial", "Món vectorial"], ["drac_pintat", "Drac pintat"], ["dibuixat", "Conte dibuixat"], ["paper", "Paper retallat"], ["ombres", "Ombres xineses"]];
// "drac" in each home language (as entrar/ shows it): the preview of the word help
const DRAC = { es: "dragón", en: "dragon", fr: "dragon", ar: "تنين", uk: "дракон", ro: "dragon", ru: "дракон",
  zh: "龙", pt: "dragão", ur: "اژدہا", am: "ዘንዶ" };

const graus = (noms, valors) => (v) => {
  let i = 0;
  for (let k = 0; k < valors.length; k++) if (Math.abs(v - valors[k]) < Math.abs(v - valors[i])) i = k;
  return noms[i];
};
const percent = (v) => (v <= 0 ? "Sense so" : `${Math.round(v * 100)} %`);
const op = (valor, text, extra = {}) => ({ valor, text, ...extra });

const AJUSTOS = [
  // Perfil
  { s: "perfil", clau: "alumne", tipus: "text", nom: "El meu sobrenom", pista: "Un nom de joc. Mai el nom i els cognoms de veritat.",
    paraules: "nom nick usuari" },
  { s: "perfil", clau: "classe", tipus: "nomes-lectura", nom: "Codi de la classe", pista: "Te'l dona la mestra. Per canviar-lo, torna a entrar.",
    paraules: "classe codi escola mestra" },
  { s: "perfil", clau: "llengua", tipus: "enllac", nom: "Llengua de casa", pista: "La llengua de les ajudes de les paraules.",
    paraules: "idioma llengua casa traduccio", boto: "Canvia-la", a: "idioma" },

  // Lectura
  { s: "lectura", clau: "mode", tipus: "opcions", nom: "Com llegeixo", pista: "El mode amb què s'obren els contes.",
    paraules: "mode veu alta lliure al meu aire microfon",
    opcions: [op("veu", "En veu alta", { icona: "micro" }), op("lliure", "Al meu aire", { icona: "llibre" })] },
  { s: "lectura", clau: "midaLlibre", tipus: "opcions", nom: "Mida del llibre", pista: "Com de gran es veu el llibre obert.",
    paraules: "llibre mida gran petit", opcions: [op("petit", "Petit"), op("normal", "Normal"), op("gran", "Gran")] },
  { s: "lectura", clau: "velocitatEscolta", tipus: "rang", nom: "Velocitat de l'escolta", pista: "Com de ràpid llegeix la veu quan toques l'altaveu.",
    paraules: "escolta velocitat veu lenta rapida", min: 0.6, max: 1.4, pas: 0.2, extrems: ["Més lenta", "Més ràpida"],
    valorText: graus(["Molt lenta", "Lenta", "Normal", "Ràpida", "Molt ràpida"], [0.6, 0.8, 1, 1.2, 1.4]), prova: "escolta" },
  { s: "lectura", clau: "marques", tipus: "opcions", nom: "Com es marquen les paraules", pista: "Les paraules llegides i les que cal repassar.",
    paraules: "marques colors subratllat verd ambre paraules",
    opcions: [op("tot", "Color i ratlla"), op("ratlla", "Només la ratlla"), op("cap", "Sense marques")] },
  { s: "lectura", clau: "traduccio", tipus: "opcions", nom: "Ajuda en la meva llengua", pista: "Com fas sortir la paraula traduïda.",
    paraules: "traduccio ajuda paraula tocar mantenir llengua",
    opcions: [op("toc", "Toco la paraula"), op("mante", "Mantinc el dit a sobre")] },
  { s: "lectura", clau: "micro", tipus: "opcions", nom: "El micròfon", pista: "Com l'encens per llegir.",
    paraules: "microfon gravar parlar premut tocar",
    opcions: [op("toca", "Toco per començar i acabar"), op("mante", "Mantinc premut mentre parlo")] },

  // Veu i so
  { s: "so", clau: "so", tipus: "interruptor", nom: "Sons i veus", pista: "Apagat, el Saltacontes no fa cap so.",
    paraules: "so silenci mut apaga volum" },
  { s: "so", clau: "volumVeu", tipus: "rang", nom: "Volum de la veu", pista: "La veu que llegeix els contes i les paraules.",
    paraules: "volum veu narracio fort fluix", min: 0, max: 1, pas: 0.1, extrems: ["Fluix", "Fort"], valorText: percent, prova: "veu" },
  { s: "so", clau: "volumEfectes", tipus: "rang", nom: "Volum dels efectes", pista: "Els sons de les escenes: salts, passos, música.",
    paraules: "volum efectes sons musica", min: 0, max: 1, pas: 0.1, extrems: ["Fluix", "Fort"], valorText: percent, prova: "efectes" },
  { s: "so", clau: "accent", tipus: "opcions", nom: "Accent de la veu", pista: "Amb quin accent et llegeix els contes.",
    paraules: "accent veu central balear valencia nord occidental matxa", prova: "veu",
    opcions: ACCENTS.map(([v, t]) => op(v, t)) },

  // Idioma
  { s: "idioma", clau: "llengua", tipus: "opcions", nom: "La meva llengua de casa", pista: "Les ajudes de les paraules surten en aquesta llengua.",
    paraules: "llengua casa idioma traduccio", estil: "llengues",
    opcions: LLENGUES.map((l) => op(l.codi, l.nom, { lang: l.codi, dir: l.dir || "ltr", codi: l.codi.toUpperCase() })) },
  { s: "idioma", clau: "direccio", tipus: "opcions", nom: "Direcció de l'ajuda", pista: "«Com la llengua» fa servir la direcció de la teva llengua.",
    paraules: "direccio esquerra dreta rtl ltr arab urdu",
    opcions: [op("auto", "Com la llengua"), op("ltr", "D'esquerra a dreta"), op("rtl", "De dreta a esquerra")] },

  // Aparença
  { s: "aparenca", clau: "tema", tipus: "opcions", nom: "Clar o fosc", pista: "«Com l'aparell» segueix el que tria el teu ordinador o tauleta.",
    paraules: "tema fosc clar nit dia mode", opcions: [op("auto", "Com l'aparell"), op("clar", "Clar"), op("fosc", "Fosc")] },
  { s: "aparenca", clau: "estil", tipus: "opcions", nom: "Com es dibuixen els contes", pista: "L'estil de les escenes. Mira el drac de la mostra.",
    paraules: "estil dibuix escenes drac paper ombres", opcions: ESTILS_APP.map(([v, t]) => op(v, t)), mostra: "estil" },
  { s: "aparenca", clau: "midaInterficie", tipus: "opcions", nom: "Mida dels botons i menús", pista: "Fa més grans o més petites totes les pàgines.",
    paraules: "mida interficie botons zoom gran", opcions: [op("petita", "Petita"), op("normal", "Normal"), op("gran", "Gran")] },

  // Accessibilitat
  { s: "accessibilitat", grup: "El text", clau: "midaText", tipus: "opcions", nom: "Mida de la lletra", pista: "La mida del text de tota l'aplicació.",
    paraules: "mida lletra text gran petita zoom", num: true, estil: "mides",
    opcions: [1, 2, 3, 4, 5].map((n, i) => op(n, ["Molt petita", "Petita", "Normal", "Gran", "Molt gran"][i], { mostraA: [0.85, 0.93, 1, 1.12, 1.25][i] })) },
  { s: "accessibilitat", grup: "El text", clau: "interlineat", tipus: "rang", nom: "Espai entre línies", pista: "Més espai ajuda a no perdre la línia.",
    paraules: "interlineat linies espai", min: 1.4, max: 2.2, pas: 0.1, extrems: ["Juntes", "Separades"],
    valorText: graus(["Juntes", "Normal", "Separades", "Molt separades"], [1.4, 1.7, 1.9, 2.2]) },
  { s: "accessibilitat", grup: "El text", clau: "espaiLletres", tipus: "rang", nom: "Espai entre lletres", pista: "Separa una mica cada lletra.",
    paraules: "espai lletres separacio dislexia", min: 0, max: 0.12, pas: 0.02, extrems: ["Normal", "Molt"],
    valorText: graus(["Normal", "Una mica", "Més", "Molt"], [0, 0.04, 0.08, 0.12]) },
  { s: "accessibilitat", grup: "El text", clau: "espaiParaules", tipus: "rang", nom: "Espai entre paraules", pista: "Separa més cada paraula.",
    paraules: "espai paraules separacio", min: 0, max: 0.4, pas: 0.05, extrems: ["Normal", "Molt"],
    valorText: graus(["Normal", "Una mica", "Més", "Molt"], [0, 0.15, 0.25, 0.4]) },
  { s: "accessibilitat", grup: "El text", clau: "lletra", tipus: "opcions", nom: "Tipus de lletra", pista: "La lletra de pal ho escriu tot en majúscules. La lletra lligada és la d'escriure a mà a l'escola. La lletra espaiada separa més les lletres i les paraules.",
    paraules: "lletra font dislexia opendyslexic andika pal majuscules impremta lligada cursiva manuscrita", opcions: [op("andika", "Andika"),
      op("pal", "Lletra de pal", { sub: "En majúscules" }),
      op("lligada", "Lletra lligada", { sub: "Com a l'escola" }), op("dislexia", "Lletra espaiada", { sub: "Per a la dislèxia" })] },
  { s: "accessibilitat", grup: "Veure-hi millor", clau: "contrast", tipus: "interruptor", nom: "Contrast alt", pista: "Colors més forts i vores més marcades.",
    paraules: "contrast colors veure vista" },
  { s: "accessibilitat", grup: "Veure-hi millor", clau: "regla", tipus: "interruptor", nom: "Regle de lectura", pista: "Una franja de llum segueix el dit o el ratolí i enfosqueix la resta.",
    paraules: "regle regla linia franja enfosqueix lectura" },
  { s: "accessibilitat", grup: "Veure-hi millor", clau: "cursorGran", tipus: "interruptor", nom: "Fletxa del ratolí grossa", pista: "Per trobar-la de seguida a la pantalla.",
    paraules: "cursor ratoli fletxa gran" },
  { s: "accessibilitat", grup: "Veure-hi millor", clau: "textures", tipus: "interruptor", nom: "Textura del paper", pista: "Les fibres del paper al fons de les pàgines.",
    paraules: "textura paper fons transparencia" },
  { s: "accessibilitat", grup: "Moviment", clau: "moviment", tipus: "opcions", nom: "Animacions", pista: "«Com l'aparell» segueix el que tria el teu ordinador o tauleta.",
    paraules: "moviment animacions redueix mareig",
    opcions: [op("auto", "Com l'aparell"), op("redueix", "Menys moviment"), op("ple", "Tot el moviment")] },
  { s: "accessibilitat", grup: "Moviment", clau: "velocitat", tipus: "rang", nom: "Velocitat de les animacions", pista: "Com de ràpid es mouen el Saltacontes i les escenes.",
    paraules: "velocitat animacions lent rapid", min: 0.5, max: 1.5, pas: 0.25, extrems: ["Més lentes", "Més ràpides"],
    valorText: graus(["Molt lentes", "Lentes", "Normals", "Ràpides", "Molt ràpides"], [0.5, 0.75, 1, 1.25, 1.5]) },
  { s: "accessibilitat", grup: "Moviment", clau: "celebracions", tipus: "interruptor", nom: "Celebracions", pista: "El Saltacontes salta i balla quan llegeixes bé.",
    paraules: "celebracions festa ball salt" },
  { s: "accessibilitat", grup: "Moviment", clau: "personatge", tipus: "interruptor", nom: "Mostra el Saltacontes", pista: "Si l'amagues, tot funciona igual.",
    paraules: "personatge amaga saltacontes nen ninot" },
  { s: "accessibilitat", grup: "Més senzill", clau: "modeSimple", tipus: "interruptor", nom: "Mode senzill", pista: "Només es veuen els botons que calen.",
    paraules: "simple senzill facil botons" },
];

// ── building the controls ──
const norm = (s) => String(s).normalize("NFD").replace(/\p{M}/gu, "").toLowerCase();
const controls = new Map(); // clau → { def, sincronitza(a) }
let ajustos = llegeix();

function textValor(def, v) {
  if (def.tipus === "interruptor") return v ? "activat" : "desactivat";
  if (def.tipus === "rang") return def.valorText(Number(v));
  const o = def.opcions?.find((x) => String(x.valor) === String(v));
  return o ? o.text : String(v);
}

const MOU_PAGINA = new Set(["midaText", "midaInterficie", "interlineat", "espaiLletres", "espaiParaules", "lletra", "modeSimple", "midaLlibre"]);
function canvia(def, valor, { avisa = true } = {}) {
  // a size change re-flows the whole page: keep this control where the finger is (it used to jump away)
  const ancla = MOU_PAGINA.has(def.clau) ? controls.get(`${def.s}:${def.clau}`)?.el : null;
  const abans = ancla?.getBoundingClientRect().top;
  ajustos = desa(def.clau, valor);
  if (ancla) {
    const despres = ancla.getBoundingClientRect().top;
    if (Math.abs(despres - abans) > 0.5) scrollBy({ top: despres - abans, behavior: "instant" });
  }
  if (avisa) {
    anuncia(`${def.nom}: ${textValor(def, valor)}`);
    segell(def.s);
  }
}

let num = 0;
const uid = (p) => `${p}-${++num}`;

function filaOpcions(def) {
  const pista = uid("p");
  const fs = nou("fieldset", { class: `ajust opcions${def.estil ? ` ${def.estil}` : ""}`, "aria-describedby": pista });
  fs.append(nou("legend", { class: "nom", text: def.nom }), nou("p", { class: "pista", id: pista, text: def.pista }));
  const xips = nou("div", { class: "xips" });
  const inputs = [];
  for (const o of def.opcions) {
    const id = uid("o");
    const input = nou("input", { type: "radio", name: def.clau, value: String(o.valor), id });
    input.addEventListener("change", () => { if (input.checked) canvia(def, def.num ? Number(o.valor) : o.valor); });
    inputs.push(input);
    const xip = nou("label", { class: "xip", for: id }, input);
    if (o.icona) xip.append(icona(ICONES[o.icona]));
    if (o.mostraA) xip.append(nou("span", { class: "a-mostra", "aria-hidden": "true", style: `font-size:${(o.mostraA * 1.35).toFixed(2)}em`, text: "Aa" }));
    const text = nou("span", { class: "xip-text", text: o.text });
    if (o.lang) { text.lang = o.lang; text.dir = o.dir; }
    xip.append(text);
    if (o.codi) xip.append(nou("span", { class: "xip-sub codi", "aria-hidden": "true", text: o.codi }));
    if (o.sub) xip.append(nou("span", { class: "xip-sub", text: o.sub }));
    xip.append(nou("span", { class: "marca-xip", "aria-hidden": "true" }, icona(ICONES.check)));
    xips.append(xip);
  }
  fs.append(xips);
  if (def.prova) fs.append(botoProva(def));
  if (def.mostra === "estil") fs.append(nou("div", { class: "mostra-estil", id: "mostra-estil", role: "img", "aria-label": "Mostra: el drac salta content" }));
  return { el: fs, sincronitza: (a) => { for (const i of inputs) i.checked = i.value === String(a[def.clau]); } };
}

function filaInterruptor(def) {
  const id = uid("i"), nomId = uid("n"), pista = uid("p");
  const input = nou("input", { type: "checkbox", role: "switch", id, class: "commutador", "aria-labelledby": nomId, "aria-describedby": pista });
  input.addEventListener("change", () => canvia(def, input.checked));
  const el = nou("label", { class: "ajust interruptor-fila", for: id },
    nou("span", { class: "text-ajust" }, nou("span", { class: "nom", id: nomId, text: def.nom }), nou("span", { class: "pista", id: pista, text: def.pista })),
    input);
  return { el, sincronitza: (a) => { input.checked = !!a[def.clau]; } };
}

function filaRang(def) {
  const id = uid("r"), pista = uid("p");
  const input = nou("input", { type: "range", id, min: def.min, max: def.max, step: def.pas, "aria-describedby": pista });
  const sortida = nou("output", { class: "valor", for: id, "aria-hidden": "true" });
  const pinta = (v) => {
    const t = def.valorText(v);
    sortida.textContent = t;
    input.setAttribute("aria-valuetext", t);
    input.style.setProperty("--pct", `${((v - def.min) / (def.max - def.min)) * 100}%`);
  };
  input.addEventListener("input", () => { const v = Math.round(Number(input.value) * 100) / 100; pinta(v); canvia(def, v, { avisa: false }); });
  input.addEventListener("change", () => { anuncia(`${def.nom}: ${def.valorText(Number(input.value))}`); segell(def.s); });
  const el = nou("div", { class: "ajust rang" },
    nou("div", { class: "cap-rang" }, nou("label", { class: "nom", for: id, text: def.nom }), sortida),
    nou("p", { class: "pista", id: pista, text: def.pista }),
    nou("div", { class: "pista-rang" },
      nou("div", { class: "rang-cos" }, input,
        nou("div", { class: "extrems no-essencial", "aria-hidden": "true" }, nou("span", { text: def.extrems[0] }), nou("span", { text: def.extrems[1] }))),
      def.prova ? botoProva(def) : null));
  return { el, sincronitza: (a) => { const v = Number(a[def.clau]); if (document.activeElement !== input) input.value = String(v); pinta(v); } };
}

function filaText(def) {
  const id = uid("t"), pista = uid("p");
  const input = nou("input", { type: "text", id, class: "camp", maxlength: "20", autocomplete: "nickname", spellcheck: "false",
    "aria-describedby": pista, enterkeyhint: "done" });
  let espera = 0;
  input.addEventListener("input", () => {
    clearTimeout(espera);
    espera = setTimeout(() => { const v = input.value.trim(); if (v) canvia(def, v, { avisa: false }); }, 250);
  });
  input.addEventListener("change", () => {
    const v = input.value.trim();
    if (!v) { input.value = ajustos.alumne; return; } // a nickname is needed: keep the last one
    canvia(def, v);
    personatge?.parla(`Hola, ${v}!`);
  });
  input.addEventListener("keydown", (e) => { if (e.key === "Enter") input.blur(); });
  const el = nou("div", { class: "ajust text" }, nou("label", { class: "nom", for: id, text: def.nom }),
    nou("p", { class: "pista", id: pista, text: def.pista }), input);
  return { el, sincronitza: (a) => { if (document.activeElement !== input) input.value = a.alumne || ""; } };
}

function filaNomesLectura(def) {
  const nomId = uid("n"), pista = uid("p");
  const valor = nou("output", { class: "valor-fix", "aria-labelledby": nomId, "aria-describedby": pista });
  const el = nou("div", { class: "ajust fix" }, nou("div", { class: "text-ajust" }, nou("span", { class: "nom", id: nomId, text: def.nom }),
    nou("span", { class: "pista", id: pista, text: def.pista })), valor);
  return { el, sincronitza: (a) => { valor.textContent = a[def.clau] || "DEMO"; } };
}

function filaEnllac(def) {
  const nomId = uid("n"), pista = uid("p");
  const valor = nou("span", { class: "valor-fix" });
  const boto = nou("button", { type: "button", class: "boto-paper petit", "aria-describedby": `${nomId} ${pista}`, text: def.boto });
  boto.addEventListener("click", () => {
    vesA(def.a, { focus: false });
    const marcat = $(`#${def.a} input[name="${def.clau}"]:checked`) || $(`#${def.a} input`);
    marcat?.focus({ preventScroll: true });
  });
  const el = nou("div", { class: "ajust fix" },
    nou("div", { class: "text-ajust" }, nou("span", { class: "nom", id: nomId, text: def.nom }), nou("span", { class: "pista", id: pista, text: def.pista })),
    nou("div", { class: "fix-dreta" }, valor, boto));
  return {
    el,
    sincronitza: (a) => {
      const l = LLENGUES.find((x) => x.codi === a.llengua) || LLENGUES[0];
      valor.textContent = l.nom;
      valor.lang = l.codi;
      valor.dir = l.dir || "ltr";
    },
  };
}

const FABRICA = { opcions: filaOpcions, interruptor: filaInterruptor, rang: filaRang, text: filaText, "nomes-lectura": filaNomesLectura, enllac: filaEnllac };

// ── the voice / effects / Escolta tests ──
// The voice and sound code (comu/api.js + micro.js, comu/so.js) loads on the first test, not with the page.
// «Prova la veu» used to do nothing visible: without the AINA voice (mock models) /api/tts answers silence and the
// message only reached screen readers. Now every test shows what happens next to its button.
const so$ = () => import("/static/comu/so.js");
let estatModels = null;
const veuDeProves = async () => {
  estatModels = estatModels || fetch("/api/estat").then((r) => (r.ok ? r.json() : null)).catch(() => null);
  const e = await estatModels;
  return !e || String(e.models?.tts || "").includes("mock");
};
function avis(boto, text, tipus = "info") {
  if (!boto) { anuncia(text); return; }
  const lloc = boto.closest(".pista-rang, .ajust, .mostra-llibre") || boto.parentElement;
  let p = lloc.querySelector(":scope > .avis-prova");
  if (!p) { p = nou("p", { class: "avis-prova", role: "status" }); lloc.append(p); }
  p.dataset.tipus = tipus;
  p.textContent = text;
  clearTimeout(p.temps);
  p.temps = setTimeout(() => { p.textContent = ""; }, 7000);
}
let veuSonant = null;
async function provaVeu(text, { rate = 1, boto } = {}) {
  veuSonant?.pause();
  if (!ajustos.so) { avis(boto, "Ara el so està apagat. Encén «Sons i veus» per sentir-la.", "atencio"); return false; }
  boto?.classList.add("carregant");
  boto?.setAttribute("aria-busy", "true");
  try {
    const [{ veu }, { reprodueix, so }, proves] = await Promise.all([import("/static/comu/api.js"), so$(), veuDeProves()]);
    if (proves) {
      so("espurna");
      avis(boto, "Ara funciona sense els models AINA i la veu no sona: has sentit un so de prova. Amb la veu Matxa, el Saltacontes et llegirà amb l'accent que triïs.");
      return false;
    }
    const a = await veu(text, ajustos.accent);
    if (!a) { avis(boto, "Ara mateix la veu no respon. Torna-ho a provar d'aquí a una estona.", "atencio"); return false; }
    a.playbackRate = rate;
    veuSonant = a;
    boto?.classList.add("sonant");
    avis(boto, `«${text}»`);
    await reprodueix(a);
    return true;
  } finally {
    boto?.classList.remove("carregant");
    boto?.removeAttribute("aria-busy");
    setTimeout(() => boto?.classList.remove("sonant"), 300);
  }
}
function botoProva(def) {
  const etiqueta = { veu: "Prova la veu", efectes: "Prova els efectes", escolta: "Escolta-la" }[def.prova];
  const b = nou("button", { type: "button", class: "boto-paper petit prova" }, icona(def.prova === "efectes" ? ICONES.espurna : ICONES.altaveu),
    nou("span", { text: etiqueta }), nou("span", { class: "ones", "aria-hidden": "true" }, nou("i"), nou("i"), nou("i")));
  b.addEventListener("click", async () => {
    b.classList.remove("sona");
    void b.offsetWidth;
    b.classList.add("sona");
    if (def.prova === "efectes") {
      if (!ajustos.so) { avis(b, "Ara el so està apagat. Encén «Sons i veus» per sentir-los.", "atencio"); return; }
      const { so } = await so$();
      b.classList.add("sonant");
      so("espurna");
      setTimeout(() => so("salta"), 380);
      setTimeout(() => b.classList.remove("sonant"), 900);
      avis(b, `Efectes al ${Math.round((ajustos.volumEfectes ?? 1) * 100)} %.`);
    } else if (def.prova === "escolta") {
      karaoke($("#mostra-lectura"), ajustos.velocitatEscolta || 1);
      await provaVeu("El drac petit volia volar.", { rate: ajustos.velocitatEscolta || 1, boto: b });
    } else await provaVeu("Hola! Sóc el Saltacontes. Llegim un conte?", { boto: b });
  });
  return b;
}
// the page preview follows the words at the listening speed, with or without sound
let karaokeTemps = 0;
function karaoke(fig, rate = 1) {
  if (!fig) return;
  const ws = [...fig.querySelectorAll(".text-mostra .w")];
  clearInterval(karaokeTemps);
  let i = 0;
  const pas = () => {
    ws.forEach((w, k) => w.classList.toggle("sona", k === i));
    if (i++ >= ws.length) clearInterval(karaokeTemps);
  };
  pas();
  karaokeTemps = setInterval(pas, 420 / rate);
}

// ── page structure: sections, tabs, reset buttons, saved stamp ──
const main = $("#configuracio");
const llistaPestanyes = $("#pestanyes");
// laptop: the index fits the window from where it starts to the bottom edge, whatever the page scroll, so the last
// tabs are always visible (or reachable by scrolling the index itself), never only at the end of the page
const ajustaIndex = () => {
  const ul = llistaPestanyes;
  if (matchMedia("(max-width: 60rem)").matches) { ul.style.maxHeight = ""; return; }
  const dalt = Math.max(0, ul.getBoundingClientRect().top);
  ul.style.maxHeight = `${Math.max(160, innerHeight - dalt - 12)}px`;
};
let indexPendent = false;
const demanaIndex = () => { if (!indexPendent) { indexPendent = true; requestAnimationFrame(() => { indexPendent = false; ajustaIndex(); }); } };
addEventListener("scroll", demanaIndex, { passive: true });
addEventListener("resize", demanaIndex);
requestAnimationFrame(ajustaIndex);
const pestanyes = new Map();
const segells = new Map();
const etiquetesFamilia = new Map();
let familiaAnterior = null;

for (const s of SECCIONS) {
  const sec = $(`#${s.id}`);
  // the families («Jo i el meu Saltacontes», «Llegir i escoltar»…) label the tabs too
  const fam = sec.closest(".familia");
  if (fam && fam !== familiaAnterior) {
    familiaAnterior = fam;
    const li = nou("li", { class: "nom-familia", "aria-hidden": "true", text: $(".titol-familia", fam).textContent });
    llistaPestanyes.append(li);
    etiquetesFamilia.set(fam, li);
  }
  const cap = $(".cap-seccio", sec);
  cap.prepend(nou("span", { class: "segell-seccio", "aria-hidden": "true" }, icona(ICONES[s.id])));
  const h2 = $("h2", cap);
  h2.setAttribute("tabindex", "-1");
  const segellEl = nou("span", { class: "desat", "aria-hidden": "true" }, icona(ICONES.check), nou("span", { text: "Desat" }));
  h2.after(segellEl);
  segells.set(s.id, segellEl);
  if (s.restableix) {
    const b = nou("button", { type: "button", class: "boto-icona restableix" }, icona(ICONES.restableix),
      nou("span", { text: "Restableix" }), nou("span", { class: "visualment-amagat", text: ` ${s.nom}` }));
    b.addEventListener("click", () => restableixSeccio(s, b));
    cap.append(b);
  }
  const a = nou("a", { href: `#${s.id}`, class: "pestanya", "data-color": sec.dataset.color }, icona(ICONES[s.id]), nou("span", { text: s.nom }));
  a.addEventListener("click", (e) => { e.preventDefault(); vesA(s.id); });
  const li = nou("li", {}, a);
  llistaPestanyes.append(li);
  pestanyes.set(s.id, li);

  // the settings of this section, in groups when they have one
  const caixa = $(`[data-ajustos="${s.id}"]`, sec);
  if (!caixa) continue;
  let grup = null, nomGrup = null;
  for (const def of AJUSTOS.filter((d) => d.s === s.id)) {
    if (def.grup && def.grup !== nomGrup) {
      nomGrup = def.grup;
      const hId = uid("g");
      grup = nou("div", { class: "grup", role: "group", "aria-labelledby": hId }, nou("h3", { id: hId, text: def.grup }));
      caixa.append(grup);
    }
    const c = FABRICA[def.tipus](def);
    c.el.dataset.clau = def.clau;
    c.el.dataset.cerca = `${def.nom} ${def.pista} ${def.paraules || ""} ${def.grup || ""} ${(def.opcions || []).map((o) => `${o.text} ${o.sub || ""}`).join(" ")}`;
    (def.grup ? grup : caixa).append(c.el);
    controls.set(`${s.id}:${def.clau}`, { def, ...c });
  }
}
$(".armari").classList.add("ajust"); // the whole wardrobe is one searchable block
for (const f of document.querySelectorAll(".ajust")) {
  const sec = f.closest(".seccio");
  // words separated by spaces: a search word matches the start of a word («alta» finds «veu alta», not «Saltacontes»)
  f.dataset.index = ` ${norm(`${f.dataset.cerca} ${NOM_SECCIO[sec.id]} ${f.textContent}`).replace(/[^\p{L}\p{N}]+/gu, " ")} `;
}

function segell(seccio, text = "Desat") {
  const s = segells.get(seccio);
  if (!s) return;
  s.lastElementChild.textContent = text;
  s.classList.remove("mostra");
  void s.offsetWidth;
  s.classList.add("mostra");
  clearTimeout(s.temps);
  s.temps = setTimeout(() => s.classList.remove("mostra"), 1600);
}

function restableixSeccio(s, boto) {
  ajustos = restableix(s.restableix);
  if (s.soltes) ajustos = desa(s.soltes);
  boto.classList.remove("gira");
  void boto.offsetWidth;
  boto.classList.add("gira");
  segell(s.id, "Com al principi");
  anuncia(`${s.nom}: tot com al principi`);
  if (s.id === "armari") { treuProva(); personatge?.reacciona("content"); pintaArmari(); }
}

function sincronitzaTot(a) {
  ajustos = a;
  for (const c of controls.values()) c.sincronitza(a);
  pintaMostres(a);
}

// ── previews ──
const PARAULES = [["El", "ok"], ["drac", "ok"], ["petit", "ok"], ["volia", "ok"], ["volar", "repassa"], ["però", ""], ["tenia", ""], ["por.", ""]];
function omplirMostra(fig) {
  const p = $(".text-mostra", fig);
  for (const [w, estat] of PARAULES) {
    p.append(nou("span", { class: `w${estat ? ` ${estat}` : ""}`, text: w }), " ");
  }
  const escolta = nou("button", { type: "button", class: "boto-icona escolta-mostra", "aria-label": "Escolta la frase" }, icona(ICONES.altaveu));
  escolta.addEventListener("click", () => {
    karaoke(fig, ajustos.velocitatEscolta || 1);
    provaVeu("El drac petit volia volar però tenia por.", { rate: ajustos.velocitatEscolta || 1, boto: escolta });
  });
  p.append(escolta);
  // the home-language hint over «drac», as the reader shows it
  const pista = nou("span", { class: "pista-mostra", "aria-hidden": "true" });
  p.children[1].append(pista);
}
for (const f of document.querySelectorAll(".mostra-llibre")) omplirMostra(f);

function pintaMostres(a) {
  for (const p of document.querySelectorAll(".pista-mostra")) {
    const l = LLENGUES.find((x) => x.codi === a.llengua) || LLENGUES[0];
    p.textContent = DRAC[l.codi] || DRAC.es;
    p.lang = l.codi;
    p.dir = a.direccio === "auto" || !a.direccio ? l.dir || "ltr" : a.direccio;
  }
  const retrat = $("#retrat");
  if (retrat) retrat.innerHTML = capSVG(a.avatar, a.vestit); // fixed markup from personatge.js (ids validated there)
}

// the drawing style preview: the engine is loaded only when Aparença comes near
const MOSTRA = { text: "El drac salta content.", lloc: "bosc", personatges: [{ id: "drac", emocio: "content" }], accions: [{ qui: "drac", fa: "saltar" }] };
let motor = null;
async function pintaEstil(estil = ajustos.estil) {
  const el = $("#mostra-estil");
  if (!el) return;
  motor = motor || await import("/static/comu/escena.js");
  motor.triaEstil(estil);
  el.replaceChildren(); // a new stage, in the chosen style
  el.dataset.estil = estil;
  try { await motor.pinta(el, MOSTRA); } catch { /* a preview never breaks the page */ }
}
// painted when Aparença comes near, repainted when the style changes; its engine pauses while off screen
let estilPintat = null, estilVisible = false;
new IntersectionObserver((entrades) => {
  estilVisible = entrades.some((e) => e.isIntersecting);
  const e = motor && $("#mostra-estil") && motor.escenaDe($("#mostra-estil"));
  if (!estilVisible) { e?.atura(); return; }
  if (estilPintat !== ajustos.estil) { estilPintat = ajustos.estil; pintaEstil(); }
  else if (e?.aturat) { e.aturat = false; e.engega(); }
}, { rootMargin: "200px 0px" }).observe($("#mostra-estil") || $("#aparenca"));
escolta((a) => { if (estilVisible && motor && a.estil !== estilPintat) { estilPintat = a.estil; pintaEstil(a.estil); } });

// ── Armari: the showroom (a stage where the boy turns, waves, jumps) and the wardrobe with coins ──
const escenari = $("#escenari");
let personatge = null;
const midaPersonatge = () => Math.round(Math.min(230, Math.max(130, escenari.clientHeight * 0.74)));
const terra = () => escenari.clientHeight * 0.12;
let zoomCap = false;
function situa() {
  if (!personatge) return;
  if (zoomCap) { // closer on the head: bigger, feet below the floor, the head in the middle of the stage
    const mida = Math.round(escenari.clientHeight * 1.6);
    personatge.mesura(mida);
    personatge.posa({ x: escenari.clientWidth / 2, y: escenari.clientHeight * 0.46 - mida * 0.6 });
    return;
  }
  personatge.mesura(midaPersonatge());
  personatge.posa({ x: escenari.clientWidth / 2, y: terra() });
}
// follows the settings (avatar + vestit) by itself; paused while the stage is off screen
personatge = crearPersonatge(escenari, { mida: midaPersonatge(), x: escenari.clientWidth / 2, y: terra(), mirant: "front", pausaFora: true });
new ResizeObserver(situa).observe(escenari);

// a turntable: the arrows step a quarter of the way, a finger (or the mouse) dragging on the stage turns him live
const PASSOS_GIR = [-1, -0.5, 0, 0.5, 1];
let angle = 0;
const botonsGir = [...document.querySelectorAll("[data-gir]")];
const giraA = (v, { suau = true } = {}) => {
  angle = Math.max(-1, Math.min(1, v));
  personatge.giraA(angle);
  escenari.style.setProperty("--gir", angle.toFixed(3));
  for (const b of botonsGir) b.disabled = b.dataset.gir === "esquerra" ? angle <= -0.99 : angle >= 0.99;
  if (!suau) escenari.classList.add("arrossegant"); else escenari.classList.remove("arrossegant");
};
for (const b of botonsGir) {
  b.append(icona(b.dataset.gir === "esquerra" ? "M15 5 8 12l7 7" : "M9 5l7 7-7 7"));
  b.addEventListener("click", () => {
    const seguent = b.dataset.gir === "esquerra" ? PASSOS_GIR.findLast((p) => p < angle - 0.05) : PASSOS_GIR.find((p) => p > angle + 0.05);
    if (seguent != null) giraA(seguent);
  });
}
giraA(0);
const POSES = { saluda: () => personatge.saluda(), salta: () => personatge.celebra("salt-obert"), balla: () => personatge.celebra("ballet") };
for (const b of document.querySelectorAll("[data-pose]")) b.addEventListener("click", () => POSES[b.dataset.pose]());
// drag on the stage turns him; a tap makes him smile
let arrossega = null;
escenari.addEventListener("pointerdown", (e) => {
  arrossega = { x: e.clientX, angle, mogut: false };
  escenari.setPointerCapture?.(e.pointerId);
});
escenari.addEventListener("pointermove", (e) => {
  if (!arrossega) return;
  const dx = e.clientX - arrossega.x;
  if (Math.abs(dx) > 6) arrossega.mogut = true;
  if (arrossega.mogut) giraA(arrossega.angle + dx / (escenari.clientWidth * 0.45), { suau: false });
});
const deixa = () => {
  if (!arrossega) return;
  if (!arrossega.mogut) personatge.reacciona("content");
  else giraA(PASSOS_GIR.reduce((a, p) => (Math.abs(p - angle) < Math.abs(a - angle) ? p : a))); // settle on the nearest step
  arrossega = null;
};
escenari.addEventListener("pointerup", deixa);
escenari.addEventListener("pointercancel", deixa);

let partActual = armari.PARTS[0].clau;
let prova = null; // an item tried on, not bought or not worn yet
const plural = (n, u, m) => `${n} ${n === 1 ? u : m}`;
const monedes = (n) => plural(n, "moneda", "monedes");
const cercle = (color) => nou("span", { class: "mostra-color", style: `--m:${color}` });
const ICONES_PECA = { // little drawings for the shapes that are not a colour or a head
  "estampat:llisa": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z",
  "estampat:ratlles": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M7 11h10|M7 14h10|M7 17h10",
  "estampat:cor": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M12 16c-3-2-3.5-3.5-2.5-4.5s2-.5 2.5.3c.5-.8 1.5-1.3 2.5-.3s.5 2.5-2.5 4.5Z",
  "estampat:estrella": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M12 10.5l1 2 2.2.3-1.6 1.5.4 2.2-2-1.1-2 1.1.4-2.2-1.6-1.5 2.2-.3Z",
  "estampat:llamp": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M13 10l-2.5 3.5h2.5L11 17",
  "estampat:lluna": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M13.5 10.5a3 3 0 1 0 0 5 2.4 2.4 0 1 1 0-5Z",
  "estampat:flor": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M12 11.5a1.2 1.2 0 1 1 0 .1|M12 10v-.5|M10.3 12.6l-.5.3|M13.7 12.6l.5.3|M11 14.6l-.3.5|M13 14.6l.3.5",
  "estampat:nota": "M7 5h10l3 4-3 1v9H7v-9l-3-1Z|M11 16.5a1.3 1 0 1 1 0-.1V11l3 1",
  "pantalo:curt": "M7 6h10l1 8h-4.5L12 10l-1.5 4H6Z",
  "pantalo:llarg": "M7 4h10l1 16h-4L12 9l-2 11H6Z",
  "pantalo:faldilla": "M8 6h8l3 9H5Z",
  "complement:cap": "M8 8l8 8|M16 8l-8 8",
  "complement:capa": "M8 5h8l3 15H5Z|M10 5l2 3 2-3",
  "complement:bufanda": "M6 9c4 2 8 2 12 0v3c-4 2-8 2-12 0Z|M14 12l1 7h-3l-.5-6",
  "complement:ales": "M11 9C7 4 2 7 4 11c-2 2 1 5 4 3 0 2 2 2 3 0Z|M13 9c4-5 9-2 7 2 2 2-1 5-4 3 0 2-2 2-3 0Z",
  "complement:llacet": "M12 12L6 9v6Z|M12 12l6-3v6Z",
  "complement:motxilla": "M8 7h8a2 2 0 0 1 2 2v10H6V9a2 2 0 0 1 2-2Z|M10 7V5h4v2|M9 13h6",
  "barret:cap": "M8 8l8 8|M16 8l-8 8",
  "ulleres:cap": "M8 8l8 8|M16 8l-8 8",
};
const CAP = new Set(["pell", "cabell", "colorCabell", "barret", "ulleres", "pigues", "celles"]);

function miniatura(p) {
  const m = nou("span", { class: "miniatura", "aria-hidden": "true" });
  if (ICONES_PECA[p.id]) m.append(icona(ICONES_PECA[p.id], "icona dibuix-peca"));
  else if (CAP.has(p.part) || p.part === "avatar" || p.part === "conjunt") {
    const { avatar, vestit } = armari.vestitDe(p.id);
    m.innerHTML = capSVG(avatar, vestit); // fixed markup from personatge.js (ids validated there)
  } else if (p.color) m.append(cercle(p.color));
  if (p.color && CAP.has(p.part) && p.part !== "cabell") m.append(cercle(p.color));
  return m;
}

const elParts = $("#parts"), elPeces = $("#peces"), emprovador = $("#emprovador");
function pintaParts() {
  const estat = armari.saldo();
  elParts.replaceChildren();
  for (const [g, nomG] of armari.GRUPS) {
    const fila = nou("div", { class: "grup-parts" }, nou("span", { class: "nom-grup", text: nomG }));
    for (const part of armari.PARTS.filter((x) => x.grup === g)) {
      const noves = armari.PECES.filter((p) => p.part === part.clau && armari.obert(p.id, estat)
        && armari.preuDe(p.id, estat) > 0 && armari.preuDe(p.id, estat) <= estat.saldo).length;
      const b = nou("button", { type: "button", role: "tab", class: "part", "aria-selected": String(part.clau === partActual), "aria-controls": "peces",
        tabindex: part.clau === partActual ? "0" : "-1", "data-part": part.clau }, nou("span", { text: part.nom }),
        noves ? nou("span", { class: "punt-nou", title: "Pots comprar-ne", "aria-label": `, ${plural(noves, "peça que pots comprar", "peces que pots comprar")}` }) : null);
      b.addEventListener("click", () => { partActual = part.clau; treuProva(); pintaArmari(); });
      fila.append(b);
    }
    elParts.append(fila);
  }
}
elParts.addEventListener("keydown", (e) => { // arrow keys move between the parts (tabs)
  if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(e.key)) return;
  const tots = [...elParts.querySelectorAll(".part")];
  let i = tots.indexOf(document.activeElement);
  if (i < 0) return;
  e.preventDefault();
  i = e.key === "Home" ? 0 : e.key === "End" ? tots.length - 1 : (i + (e.key === "ArrowRight" ? 1 : -1) + tots.length) % tots.length;
  tots[i].click();
  elParts.querySelector(`[data-part="${tots[i].dataset.part}"]`)?.focus();
});

function pintaPeces() {
  const estat = armari.saldo();
  const part = armari.PARTS.find((x) => x.clau === partActual);
  // choosing something for the head: the camera comes closer to it, so the detail is easy to see
  const zoom = CAP.has(partActual) && partActual !== "pell";
  escenari.classList.toggle("zoom-cap", zoom);
  if (zoom !== zoomCap) {
    zoomCap = zoom;
    situa();
    const el = escenari.querySelector(".personatge"); // a quick cut, like a camera changing shot
    el?.classList.remove("canvi-pla"); void el?.offsetWidth; el?.classList.add("canvi-pla");
  }
  elPeces.setAttribute("aria-label", part.nom);
  elPeces.replaceChildren();
  const capcalera = (text) => nou("p", { class: "titol-peces", role: "presentation", text });
  const totes = armari.PECES.filter((x) => x.part === partActual);
  const meves = totes.filter((p) => armari.teLa(p.id, estat));
  const botiga = totes.filter((p) => !armari.teLa(p.id, estat) && armari.obert(p.id, estat));
  const tancades = totes.filter((p) => !armari.teLa(p.id, estat) && !armari.obert(p.id, estat));
  const ordre = [];
  for (const [llista, titol] of [[meves, "Les teves"], [botiga, "A la botiga"], [tancades, "Per descobrir llegint"]]) {
    if (!llista.length) continue;
    ordre.push(titol, ...llista);
  }
  for (const p of ordre) {
    if (typeof p === "string") { elPeces.append(capcalera(p)); continue; }
    const meva = armari.teLa(p.id, estat), posada = armari.posat(p.id), preu = armari.preuDe(p.id, estat);
    const tancada = !meva && !armari.obert(p.id, estat);
    const etiqueta = meva ? (posada ? "La portes" : p.preu ? "Ja és teva" : "Gratis") : tancada ? "Llegeix-lo" : monedes(preu);
    const b = nou("button", { type: "button", role: "radio", class: `peca${meva ? " meva" : " botiga"}${tancada ? " tancada" : ""}${prova === p.id ? " provant" : ""}`,
      "aria-checked": String(posada), "data-id": p.id, "aria-label": `${p.nom}, ${etiqueta}` },
      miniatura(p), nou("span", { class: "nom-peca", text: p.nom }),
      p.titol ? nou("span", { class: "conte-peca", text: `«${p.titol}»` }) : null,
      nou("span", { class: "preu" }, tancada ? icona(ICONES.privacitat) : !meva ? nou("span", { class: "moneda", "aria-hidden": "true" }) : null,
        nou("span", { text: meva || tancada ? etiqueta : String(preu) })),
      posada ? nou("span", { class: "segell-posat", "aria-hidden": "true", text: "✓" }) : null);
    b.addEventListener("click", () => tria(p));
    elPeces.append(b);
  }
}

function tria(p) {
  if (armari.teLa(p.id)) {
    treuProva();
    armari.posa(p.id);
    personatge.reacciona("content");
    anuncia(`${p.nom}: posat`);
    segell("armari", "Posat");
    return pintaArmari();
  }
  // not ours yet: try it on (nothing saved, nothing spent) and say what it costs
  prova = p.id;
  const { avatar, vestit } = armari.vestitDe(p.id);
  personatge.aplicaAvatar(avatar);
  personatge.vesteix(vestit);
  personatge.reacciona("sorpres");
  pintaPeces();
  pintaEmprovador(p);
}

function pintaEmprovador(p) {
  const estat = armari.saldo(), { saldo } = estat, preu = armari.preuDe(p.id, estat);
  emprovador.hidden = false;
  emprovador.replaceChildren();
  const conjunt = Boolean(p.peces);
  const text = nou("p", { class: "text-emprovador" }, nou("strong", { text: conjunt ? `Conjunt ${p.nom}` : p.nom }),
    conjunt ? ` (${p.peces.map((id) => armari.peca(id).nomLlarg).join(", ")}) costa ${monedes(preu)}, menys que les peces soltes.` : ` costa ${monedes(preu)}.`);
  const treu = nou("button", { type: "button", class: "boto-paper petit", text: "Treu-t'ho" });
  treu.addEventListener("click", () => { treuProva(); pintaPeces(); });
  if (!armari.obert(p.id, estat)) {
    const llegeix = nou("a", { class: "boto-paper petit compra", href: `/static/llegir/index.html?conte=${encodeURIComponent(p.conte)}`, text: "Llegeix-lo" });
    emprovador.append(text, nou("p", { class: "falten", text: `S'obre quan llegeixes una pàgina de «${p.titol}».` }),
      nou("div", { class: "botons-emprovador" }, llegeix, treu));
  } else if (saldo >= preu) {
    const compra = nou("button", { type: "button", class: "boto-paper petit compra" }, nou("span", { class: "moneda", "aria-hidden": "true" }),
      nou("span", { text: `${conjunt ? "Compra'l" : "Compra-la"} per ${preu}` }));
    compra.addEventListener("click", () => {
      const r = armari.compra(p.id);
      if (!r.ok) return pintaEmprovador(p);
      prova = null;
      emprovador.hidden = true;
      personatge.celebra();
      anuncia(`Ja és ${conjunt ? "teu el conjunt" : "teva"}: ${p.nom}. Et queden ${monedes(armari.saldo().saldo)}.`);
      segell("armari", conjunt ? "Ja és teu!" : "Ja és teva!");
      pintaArmari();
      $(`.peca[data-id="${CSS.escape(p.id)}"]`)?.focus();
    });
    emprovador.append(text, nou("div", { class: "botons-emprovador" }, compra, treu));
  } else {
    const falten = preu - saldo;
    emprovador.append(text, nou("p", { class: "falten", text: `Et falten ${monedes(falten)}. Llegeix ${falten <= armari.VALOR.pagina ? "una pàgina" : `unes ${Math.ceil(falten / armari.VALOR.pagina)} pàgines`} i ${conjunt ? "el podràs tenir" : "la podràs tenir"}.` }),
      nou("div", { class: "botons-emprovador" }, treu));
  }
  anuncia(emprovador.textContent);
}

function treuProva() {
  if (!prova) return;
  prova = null;
  emprovador.hidden = true;
  personatge.aplicaAvatar(ajustos.avatar);
  personatge.vesteix(ajustos.vestit || {});
}

function pintaMoneder(estat = armari.saldo()) {
  $("#saldo").textContent = String(estat.saldo);
  $("#saldo-nom").textContent = estat.saldo === 1 ? "moneda" : "monedes";
  const d = estat.desglos;
  $("#desglos").textContent = `Fins ara: ${monedes(d.benvinguda)} de benvinguda, ${monedes(d.pagina)} de pàgines, ${monedes(d.conte)} de contes acabats, ${monedes(d.resposta)} de preguntes i ${monedes(d.partida)} de jocs. Has gastat ${monedes(estat.gastades)}.`;
}
$("#com-guanyar").append(...armari.COM_ES_GUANYEN.map(([, t]) => nou("li", { text: t })));

function pintaArmari() {
  pintaMoneder();
  pintaParts();
  pintaPeces();
}
pintaArmari();
armari.escoltaArmari(() => pintaArmari());
// coins earned since the last visit fly into the purse
armari.actualitza().then((estat) => {
  pintaArmari();
  if (!estat.noves) return;
  const n = $("#noves");
  n.textContent = `+${estat.noves}`;
  n.hidden = false;
  anuncia(`Has guanyat ${monedes(estat.noves)} llegint i jugant!`);
  setTimeout(() => { n.hidden = true; armari.vistes(); }, 4200);
});

// ── search ──
const cerca = $("#cerca");
const estatCerca = $("#cerca-pista");
let esperaCerca = 0;
function filtra(q) {
  const toks = norm(q).replace(/[^\p{L}\p{N}]+/gu, " ").trim().split(" ").filter(Boolean);
  main.classList.toggle("cercant", toks.length > 0);
  let total = 0, primera = null;
  // whole words first («so» finds Veu i so, not «sobrenom»); word starts when no whole word matches
  const totes = [...document.querySelectorAll(".ajust")];
  const exacte = totes.some((f) => toks.every((t) => f.dataset.index.includes(` ${t} `)));
  const coincideix = (f) => toks.every((t) => f.dataset.index.includes(exacte ? ` ${t} ` : ` ${t}`));
  for (const s of SECCIONS) {
    const sec = $(`#${s.id}`);
    let n = 0;
    for (const f of sec.querySelectorAll(".ajust")) {
      const ok = coincideix(f);
      f.hidden = !ok;
      if (ok) { n++; primera = primera || f; }
    }
    for (const g of sec.querySelectorAll(".grup")) g.hidden = !g.querySelector(".ajust:not([hidden])");
    sec.hidden = n === 0;
    pestanyes.get(s.id).hidden = sec.hidden;
    total += n;
  }
  for (const [fam, li] of etiquetesFamilia) li.hidden = fam.hidden = !fam.querySelector(".seccio:not([hidden])");
  $("#sense-resultats").hidden = !toks.length || total > 0;
  if (!toks.length) { estatCerca.textContent = ""; return null; }
  estatCerca.textContent = total
    ? `${total === 1 ? "Un ajust" : `${total} ajustos`} amb «${q.trim()}». Prem retorn per anar-hi.`
    : `Cap ajust amb «${q.trim()}».`;
  return primera;
}
for (const paraula of ["lletra", "so", "fosc", "micròfon", "llengua", "moviment"]) {
  const b = nou("button", { type: "button", class: "boto-paper petit", text: paraula });
  b.addEventListener("click", () => { cerca.value = paraula; filtra(paraula); cerca.focus(); });
  $("#suggeriments").append(b);
}
cerca.addEventListener("input", () => {
  clearTimeout(esperaCerca);
  esperaCerca = setTimeout(() => filtra(cerca.value), 140);
});
cerca.addEventListener("keydown", (e) => {
  if (e.key === "Enter") {
    e.preventDefault();
    const f = filtra(cerca.value);
    if (!f) return;
    f.scrollIntoView({ block: "center", behavior: movimentSuau() });
    const control = f.querySelector("input:checked, input:not([type=radio]), button, input");
    control?.focus({ preventScroll: true });
    f.classList.remove("trobat");
    void f.offsetWidth;
    f.classList.add("trobat");
  } else if (e.key === "Escape" && cerca.value) {
    e.preventDefault();
    e.stopPropagation();
    cerca.value = "";
    filtra("");
  }
});
cerca.addEventListener("search", () => { if (!cerca.value) filtra(""); });
addEventListener("keydown", (e) => {
  if (e.key !== "/" || e.ctrlKey || e.metaKey || e.altKey) return;
  const t = e.target;
  if (t instanceof HTMLInputElement && !["radio", "checkbox", "range"].includes(t.type)) return;
  if (t instanceof HTMLTextAreaElement || t.isContentEditable) return;
  e.preventDefault();
  cerca.focus();
  cerca.select();
});

// ── moving between sections: tabs, #hash (profile menu: #perfil, #ajuda), current tab while scrolling ──
const movimentSuau = () => (document.documentElement.dataset.moviment === "redueix" ? "auto" : "smooth");
function vesA(id, { focus = true } = {}) {
  const sec = document.getElementById(id);
  if (!sec || !sec.classList.contains("seccio")) return;
  if (sec.hidden) { cerca.value = ""; filtra(""); }
  sec.scrollIntoView({ block: "start", behavior: movimentSuau() });
  if (focus) $("h2", sec).focus({ preventScroll: true });
  marcaActual(id);
  history.replaceState(null, "", `#${id}`);
}
function marcaActual(id) {
  for (const [sid, li] of pestanyes) {
    const a = li.firstElementChild;
    if (sid === id) {
      a.setAttribute("aria-current", "true");
      // keep the current chip in view on a phone, without moving the page
      const nav = llistaPestanyes;
      if (nav.scrollWidth > nav.clientWidth) {
        const r = li.getBoundingClientRect(), rn = nav.getBoundingClientRect();
        if (r.left < rn.left || r.right > rn.right) nav.scrollBy({ left: r.left - rn.left - 16, behavior: movimentSuau() });
      } else if (nav.scrollHeight > nav.clientHeight) { // laptop: the index scrolls on its own when the window is short
        const r = li.getBoundingClientRect(), rn = nav.getBoundingClientRect();
        if (r.top < rn.top || r.bottom > rn.bottom) nav.scrollBy({ top: r.top - rn.top - rn.height / 3, behavior: movimentSuau() });
      }
    } else a.removeAttribute("aria-current");
  }
}
const visibles = new Map();
const obsSeccions = new IntersectionObserver((entrades) => {
  for (const e of entrades) visibles.set(e.target.id, e.isIntersecting);
  const primer = SECCIONS.find((s) => visibles.get(s.id));
  if (primer) marcaActual(primer.id);
}, { rootMargin: "-25% 0px -70% 0px" });
for (const s of SECCIONS) obsSeccions.observe($(`#${s.id}`));
addEventListener("hashchange", () => vesA(location.hash.slice(1)));

// ── erase this device ──
const dialeg = $("#dialeg-esborra");
$("#esborra").addEventListener("click", () => dialeg.showModal());
dialeg.addEventListener("close", () => {
  if (dialeg.returnValue !== "si") { $("#esborra").focus(); return; }
  esborraTot();
  anuncia("Dades esborrades. Fins aviat!", { urgent: true });
  const r = $("#esborra").getBoundingClientRect();
  surt("/static/benvinguda/index.html", { x: r.left + r.width / 2, y: r.top + r.height / 2 });
});

// ── start ──
{ // back to the page the settings were opened from (comu/capcalera.js remembers it), else home
  const tornar = tornaDeConfiguracio("/");
  muntaCapcalera(undefined, { tornar, etiquetaTornar: tornar === "/" ? "Torna a l'inici" : "Torna enrere" });
}
enllacos();
sincronitzaTot(ajustos);
escolta((a) => sincronitzaTot(a));
const hash = location.hash.slice(1);
await arriba($("h1"));
if (hash && document.getElementById(hash)?.classList.contains("seccio")) vesA(hash);
else marcaActual("perfil");
// a hint for the keyboard shortcut only where there is a keyboard
if (matchMedia("(hover: hover) and (pointer: fine)").matches) $(".tecla-cerca").classList.add("visible");
