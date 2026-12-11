// Placeholder 2D engine: plays one scene (contracts/escena.md) on a stage element with emoji and CSS keyframes.
// The real engine (drawn characters, boiling lines) replaces this file and keeps the same function: pinta(el, escena).
let sprites = null;
async function carrega() {
  sprites = sprites || (await (await fetch("/static/comu/sprites.json")).json());
  return sprites;
}

const POS = { sobre: [0, 55], sota: [0, -10], dins: [0, 0], al_costat: [-18, 0], davant: [-8, -4], darrere: [8, 6], cap_a: [-10, 0] };

// Returns a Promise that resolves when the scene has played (~2.5 s).
export async function pinta(el, escena, { text = true } = {}) {
  const s = await carrega();
  el.innerHTML = "";
  el.classList.add("escenari");
  if (escena.lloc) el.insertAdjacentHTML("beforeend", `<div class="lloc">${s.llocs[escena.lloc] || ""}</div>`);
  const actors = {};
  escena.personatges.forEach((p, i) => {
    const d = document.createElement("div");
    d.className = "actor quiet";
    d.style.left = `${8 + i * 22}%`;
    d.textContent = s.personatges[p.id] || "❓";
    if (p.emocio) d.insertAdjacentHTML("beforeend", `<span class="emocio">${s.emocions[p.emocio] || ""}</span>`);
    el.appendChild(d);
    actors[p.id] = d;
  });
  if (text && escena.text) {
    const t = document.createElement("div");
    t.className = "text";
    t.textContent = escena.text;
    el.appendChild(t);
  }
  await new Promise((r) => setTimeout(r, 300));
  for (const a of escena.accions) {
    const d = actors[a.qui];
    if (!d) continue;
    d.className = `actor fa-${a.fa}`;
    if (a.fa === "arribar") d.style.left = "40%";
    if (a.desti) {
      const t = actors[a.desti];
      const [dx, dy] = POS[a.relacio] || [-12, 0];
      const left = t ? parseFloat(t.style.left) : 72;  // a place stands at the right of the stage
      d.style.left = `${left + dx}%`;
      d.style.bottom = `${12 + dy}%`;
    }
  }
  return new Promise((r) => setTimeout(r, 2500));
}
