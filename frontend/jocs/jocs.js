// Jocs: comprehension questions of any tale (curated + corpus), and words the child looked up or missed.
import { $, api, digues, estat, perfil } from "/static/comu/api.js";
import { botoLliura, demanaNom, enllacSaltacontes } from "/static/comu/classroom.js";

demanaNom();
const p = perfil();
const norm = (s) => String(s || "").toLowerCase().normalize("NFD").replace(/[\u0300-\u036f]/g, "");
const params = new URLSearchParams(location.search);
let totsContes = [];

function mostraPortada(id) {
  const c = totsContes.find((x) => x.id === id);
  const img = $("portada");
  if (c && c.portada) {
    img.src = c.portada;
    img.hidden = false;
  } else {
    img.hidden = true;
  }
}

async function preguntes(id) {
  mostraPortada(id);
  const { data } = await api(`/api/jocs/preguntes/${encodeURIComponent(id)}`);
  $("preguntes").replaceChildren();
  $("classroom").hidden = true;
  const qs = data?.preguntes || [];
  let respostes = 0;
  qs.forEach((q, n) => {
    const t = document.createElement("div");
    t.className = "targeta";
    t.style.margin = "1rem 0";
    const pq = document.createElement("p");
    pq.textContent = q.pregunta;
    const fila = document.createElement("div");
    fila.className = "fila";
    const nota = document.createElement("p");
    nota.className = "nota";
    q.opcions.forEach((o, k) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "secundari";
      b.textContent = o;
      b.onclick = async () => {
        const r = await api("/api/jocs/resposta", { json: { conte: id, pregunta: n, opcio: k, alumne: p.alumne, classe: p.classe } });
        nota.textContent = r.data.correcta ? "Molt bé!" : `Era: ${q.opcions[r.data.solucio]}`;
        fila.querySelectorAll("button").forEach((x) => (x.disabled = true));
        if (++respostes === qs.length) lliura(id);
      };
      fila.appendChild(b);
    });
    t.append(pq, fila, nota);
    $("preguntes").appendChild(t);
  });
}

// Every question answered: «Lliura a Classroom» (the link to the games of that tale; the answers stay in Mestres).
function lliura(id) {
  const c = totsContes.find((x) => x.id === id);
  const titol = c ? c.titol : id;
  $("classroom").replaceChildren(botoLliura({ url: enllacSaltacontes("/static/jocs/index.html", { conte: id, classe: p.classe }),
    titol: `Jocs de «${titol}»`, text: `He fet els jocs de «${titol}» a Saltacontes.` }));
  $("classroom").hidden = false;
}

async function repas() {
  const q = new URLSearchParams({ alumne: p.alumne, classe: p.classe });
  const { data } = await api(`/api/jocs/repas?${q}`);
  const ws = [...new Set([...(data?.consultades || []), ...(data?.encallades || [])])];
  $("repas").replaceChildren();
  if (!ws.length) {
    $("repas").textContent = "Encara no hi ha paraules per repassar.";
    return;
  }
  for (const w of ws) {
    const b = document.createElement("button");
    b.type = "button";
    b.className = "secundari";
    b.textContent = `🔊 ${w}`;
    b.onclick = () => digues(w);
    $("repas").appendChild(b);
  }
}

function ompleSelect(filtre = "", selecciona = null) {
  const q = norm(filtre);
  const actual = selecciona || $("conte").value;
  const sel = $("conte");
  sel.replaceChildren();
  const llista = q ? totsContes.filter((c) => norm(`${c.titol} ${c.autor || ""}`).includes(q)) : totsContes;
  for (const c of llista) sel.add(new Option(c.titol, c.id));
  if (llista.some((c) => c.id === actual)) sel.value = actual;
  if (sel.value) preguntes(sel.value);
}

const { data } = await api("/api/llegir/contes");
totsContes = data?.contes || [];
const inicial = params.get("conte");
ompleSelect("", inicial && totsContes.some((c) => c.id === inicial) ? inicial : totsContes[0]?.id);
$("conte").onchange = () => preguntes($("conte").value);
$("cerca-conte").oninput = (e) => ompleSelect(e.target.value);
repas();
estat($("estat"));
