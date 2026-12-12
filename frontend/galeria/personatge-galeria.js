// Review page for comu/personatge.js (not a feature): every action on a button, every avatar side by side.
import { crearPersonatge, AVATARS, rellotgeDeProves } from "../comu/personatge.js";
window.rellotge = rellotgeDeProves;
import { muntaCapcalera } from "../comu/capcalera.js";
import { arriba } from "../comu/transicio.js";

muntaCapcalera(document.querySelector(".capcalera"), { tornar: "/static/galeria/index.html", etiquetaTornar: "Torna a la galeria" });
arriba();
const esc = document.getElementById("escenari");
const terra = () => esc.clientHeight * 0.1;
const mida = () => Math.min(esc.clientHeight * 0.62, 260);
const p = crearPersonatge(esc, { mida: mida(), x: esc.clientWidth * 0.3, y: terra(), mirant: "front" });
window.personatge = p;
addEventListener("resize", () => { p.mesura(mida()); p.y = terra(); });
let costat = 1;
const accions = {
  "Camina": () => { costat = -costat; return p.camina(esc.clientWidth * (costat > 0 ? 0.7 : 0.3)); },
  "Corre": () => { costat = -costat; return p.corre(esc.clientWidth * (costat > 0 ? 0.75 : 0.25)); },
  "Gira a la dreta": () => p.gira("dreta"),
  "Mira'm": () => p.gira("front"),
  "Empeny amb la dreta": () => p.empeny("ma-dreta"),
  "Empeny amb l'esquerra": () => p.empeny("ma-esquerra"),
  "Puny": () => p.celebra("puny"),
  "Salt obert": () => p.celebra("salt-obert"),
  "Voltereta": () => p.celebra("voltereta"),
  "Ballet": () => p.celebra("ballet"),
  "Content": () => p.reacciona("content"),
  "Sorprès": () => p.reacciona("sorpres"),
  "Ànims": () => p.reacciona("anima"),
  "Parla": () => p.parla("Hola! Quin conte llegim avui?"),
  "Salta": () => p.salta(esc.clientWidth * (Math.random() * 0.6 + 0.2), terra()),
  "Micro": () => p.sosté(p.objecte === "micro" ? null : "micro"),
  "Llibre": () => p.sosté(p.objecte === "llibre" ? null : "llibre"),
  "Entra i surt": async () => { const x = p.x; await p.entra({ x: esc.clientWidth / 2, y: esc.clientHeight * 0.5 }); await p.surt({ x: esc.clientWidth / 2, y: esc.clientHeight * 0.5 }, { x, y: terra() }); },
};
for (const [nom, f] of Object.entries(accions)) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "boto-paper";
  b.textContent = nom;
  b.addEventListener("click", f);
  document.getElementById("accions").append(b);
}
esc.addEventListener("pointermove", (e) => p.mira(e.clientX, e.clientY));
esc.addEventListener("pointerleave", () => p.miraEndavant());
for (const [i, nom] of Object.keys(AVATARS).entries()) {
  const d = document.createElement("div");
  document.getElementById("mides").append(d);
  const q = crearPersonatge(d, { mida: 150 + i * 10, x: 72, y: 0, mirant: ["front", "dreta", "esquerra", "front"][i], avatar: nom });
  q.aplicaAvatar(nom);
}
