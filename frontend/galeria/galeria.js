// Review page for the scene engine (not a feature): plays scene scripts in every style. Add ?moviment=ple to see full
// motion when the browser asks for reduced motion; ?estil=<id> picks the starting style.
import { $ } from "/static/comu/api.js";
import { ESTILS, pinta, triaEstil } from "/static/comu/escena.js";

const p = (id, emocio = null) => ({ id, emocio });
const fa = (qui, verb, relacio = null, desti = null) => ({ qui, fa: verb, relacio, desti });
const e = (text, lloc, personatges, accions = []) => ({ text, lloc, personatges, accions });

// The demo tale as the rules parse it (backend/app/data/contes/drac-petit.json), then one scene per action.
const MOSTRES = {
  "El drac petit": [
    e("Hi havia una vegada un drac petit que vivia al bosc.", "bosc", [p("drac")]),
    e("El drac estava trist perquè no tenia amics.", "bosc", [p("drac", "trist")]),
    e("Un dia, una nena va arribar al bosc.", "bosc", [p("nena")], [fa("nena", "arribar")]),
    e("La nena va riure i el drac es va posar content.", "bosc", [p("nena"), p("drac", "content")], [fa("nena", "riure")]),
    e("Llavors el drac va saltar molt alt.", "bosc", [p("drac")], [fa("drac", "saltar")]),
    e("Després, el drac va volar per sobre del castell.", "castell", [p("drac")], [fa("drac", "volar", "sobre", "castell")]),
    e("La nena mirava el drac des de la muntanya.", "muntanya", [p("nena"), p("drac")], [fa("nena", "mirar", null, "drac")]),
    e("El drac i la nena van ballar junts tota la tarda.", "muntanya", [p("drac"), p("nena")], [fa("drac", "ballar"), fa("nena", "ballar")]),
  ],
  "Accions noves i coses que actuen": [
    { ...e("El gat va pujar a l'avió.", "platja", [p("gat")], [fa("gat", "pujar", null, "extra:avió")]),
      extres: [{ paraula: "avió", emoji: "✈️", qui: null, on: "terra" }] },
    e("L'avió vola per sobre del mar.", "platja", [], [fa("extra:avió", "volar")]),
    e("La nena puja al drac i el drac vola.", "muntanya", [p("nena"), p("drac", "content")], [fa("nena", "pujar", null, "drac"), fa("drac", "volar")]),
    { ...e("La nena dona la pilota al gos.", "casa", [p("nena"), p("gos")], [fa("nena", "donar", null, "gos")]),
      extres: [{ paraula: "pilota", emoji: "⚽", qui: "nena", on: "ma" }] },
    { ...e("El gos agafa l'os i juga.", "casa", [p("gos", "content")], [fa("gos", "agafar", null, "extra:os"), fa("gos", "jugar")]),
      extres: [{ paraula: "os", emoji: "🦴", qui: null, on: "terra" }] },
    e("El cavaller entra al castell i la princesa saluda.", "castell", [p("cavaller"), p("princesa")], [fa("cavaller", "entrar", null, "castell"), fa("princesa", "saludar")]),
    e("El conill seu i pensa.", "bosc", [p("conill")], [fa("conill", "seure"), fa("conill", "pensar")]),
    e("La bruixa llegeix i el nen pinta.", "escola", [p("bruixa"), p("nen")], [fa("bruixa", "llegir"), fa("nen", "pintar")]),
    { ...e("El llop busca el pastís i se'l menja.", "bosc", [p("llop")], [fa("llop", "buscar", null, "extra:pastís"), fa("llop", "menjar", null, "extra:pastís")]),
      extres: [{ paraula: "pastís", emoji: "🎂", qui: null, on: "terra" }] },
  ],
  "Totes les accions": [
    e("El gat camina cap al gos.", "casa", [p("gat"), p("gos")], [fa("gat", "caminar", "cap_a", "gos")]),
    e("El conill corre al costat del gos.", "casa", [p("conill"), p("gos")], [fa("conill", "correr", "al_costat", "gos")]),
    e("El peix neda al riu.", "riu", [p("peix")], [fa("peix", "nedar")]),
    e("L'ocell vola per sobre de la nena.", "platja", [p("ocell"), p("nena")], [fa("ocell", "volar", "sobre", "nena")]),
    e("El cavaller salta per sobre del llop.", "bosc", [p("cavaller"), p("llop", "espantat")], [fa("cavaller", "saltar", "sobre", "llop")]),
    e("La bruixa parla i la princesa canta.", "castell", [p("bruixa"), p("princesa")], [fa("bruixa", "parlar"), fa("princesa", "cantar")]),
    e("El nen menja i el gos dorm.", "casa", [p("nen"), p("gos", "cansat")], [fa("nen", "menjar"), fa("gos", "dormir")]),
    e("La nena plora i el drac l'abraça.", "bosc", [p("nena"), p("drac")], [fa("nena", "plorar"), fa("drac", "abracar", null, "nena")]),
    e("El gat s'amaga darrere del drac.", "bosc", [p("gat", "espantat"), p("drac", "enfadat")], [fa("gat", "amagar", null, "drac")]),
    e("El drac entra dins del castell.", "castell", [p("drac", "sorpres")], [fa("drac", "volar", "dins", "castell")]),
    e("El nen cau i riu.", "escola", [p("nen")], [fa("nen", "caure"), fa("nen", "riure")]),
    e("La princesa arriba a la ciutat.", "ciutat", [p("princesa", "content")], [fa("princesa", "arribar")]),
    e("El llop balla davant de la cova.", "cova", [p("llop")], [fa("llop", "ballar", "davant", "cova")]),
    e("La bruixa mira l'ocell al cel.", "cel", [p("bruixa"), p("ocell")], [fa("ocell", "volar"), fa("bruixa", "mirar", null, "ocell")]),
    e("El peix salta al mar.", "mar", [p("peix", "sorpres")], [fa("peix", "saltar")]),
  ],
};

let actual = new URLSearchParams(location.search).get("estil");
if (!ESTILS[actual]) actual = "drac_pintat";
let torn = 0;

for (const [id, est] of Object.entries(ESTILS)) {
  const b = document.createElement("button");
  b.type = "button";
  b.className = "secundari";
  b.textContent = est.nom;
  b.setAttribute("aria-pressed", String(id === actual));
  b.onclick = () => {
    actual = id;
    for (const x of $("estils").children) x.setAttribute("aria-pressed", String(x === b));
    juga();
  };
  $("estils").appendChild(b);
}
for (const nom of Object.keys(MOSTRES)) $("mostra").add(new Option(nom, nom));

async function juga() {
  const meu = ++torn;
  triaEstil(actual);
  $("escenari").replaceChildren(); // a new stage in the chosen style
  for (const escena of MOSTRES[$("mostra").value]) {
    if (meu !== torn) return;
    $("frase").textContent = escena.text;
    await pinta($("escenari"), escena, { text: false });
  }
}
$("juga").onclick = juga;
$("mostra").onchange = juga;
juga();
