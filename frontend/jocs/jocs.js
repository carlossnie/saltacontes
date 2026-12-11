// Jocs: comprehension questions of a tale, and the words this child looked up or missed, to listen to again.
import { $, api, digues, estat, perfil } from "/static/comu/api.js";

const p = perfil();

async function preguntes(id) {
  const { data } = await api(`/api/jocs/preguntes/${id}`);
  $("preguntes").innerHTML = "";
  data.preguntes.forEach((q, n) => {
    const t = document.createElement("div");
    t.className = "targeta";
    t.style.margin = "1rem 0";
    t.innerHTML = `<p></p><div class="fila"></div><p class="nota"></p>`;
    t.querySelector("p").textContent = q.pregunta;
    q.opcions.forEach((o, k) => {
      const b = document.createElement("button");
      b.className = "secundari";
      b.textContent = o;
      b.onclick = async () => {
        const r = await api("/api/jocs/resposta", { json: { conte: id, pregunta: n, opcio: k, alumne: p.alumne, classe: p.classe } });
        t.querySelector(".nota").textContent = r.data.correcta ? "Molt bé!" : `Era: ${q.opcions[r.data.solucio]}`;
        t.querySelectorAll("button").forEach((x) => (x.disabled = true));
      };
      t.querySelector(".fila").appendChild(b);
    });
    $("preguntes").appendChild(t);
  });
}

async function repas() {
  const q = new URLSearchParams({ alumne: p.alumne, classe: p.classe });
  const { data } = await api(`/api/jocs/repas?${q}`);
  const ws = [...new Set([...data.consultades, ...data.encallades])];
  $("repas").textContent = ws.length ? "" : "Encara no hi ha paraules per repassar.";
  for (const w of ws) {
    const b = document.createElement("button");
    b.className = "secundari";
    b.textContent = `🔊 ${w}`;
    b.onclick = () => digues(w);
    $("repas").appendChild(b);
  }
}

const { data } = await api("/api/llegir/contes");
for (const c of data.contes) $("conte").add(new Option(c.titol, c.id));
$("conte").onchange = () => preguntes($("conte").value);
if (data.contes.length) preguntes(data.contes[0].id);
repas();
estat($("estat"));
