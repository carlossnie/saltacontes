// Example page: text or voice -> /api/exemple/pregunta -> answer shown and spoken (Matxa).
// Plain JS, no build. Inline scripts are blocked by the CSP (core/security.py): keep code in files like this one.
const $ = (id) => document.getElementById(id);

async function estat() {
  try {
    const j = await (await fetch("/api/estat")).json();
    const proves = Object.values(j.models).includes("mock");
    $("estat").textContent = proves ? "Models de proves (mock): respon amb regles." : `Models AINA: ${j.models.llm}, ${j.models.asr}, ${j.models.tts}`;
    $("estat").className = "estat " + (proves ? "proves" : "reals");
  } catch {
    $("estat").textContent = "No trobo el servidor.";
  }
}

async function digues(text) {
  const r = await fetch("/api/tts", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
  if (r.ok) new Audio(URL.createObjectURL(await r.blob())).play().catch(() => {});
}

async function pregunta(text) {
  $("resposta").textContent = "…";
  $("via").textContent = "";
  const r = await fetch("/api/exemple/pregunta", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) });
  const j = await r.json();
  if (!r.ok) { $("resposta").textContent = j.detail || j.error || "Error"; return; }
  $("resposta").textContent = j.resposta;
  $("via").textContent = j.via === "model" ? "Resposta del model" : "Resposta per regles (sense model)";
  digues(j.resposta);
}

$("form").addEventListener("submit", (e) => {
  e.preventDefault();
  const text = $("text").value.trim();
  if (text) pregunta(text);
});

// Hold to talk: record while pressed, then /api/transcriu.
let rec = null, trossos = [];
async function comenca() {
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    trossos = [];
    rec = new MediaRecorder(stream);
    rec.ondataavailable = (e) => trossos.push(e.data);
    rec.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(trossos, { type: rec.mimeType || "audio/webm" });
      const fd = new FormData();
      fd.append("audio", blob, "veu.webm");
      const r = await fetch("/api/transcriu", { method: "POST", body: fd });
      const j = await r.json();
      if (!r.ok) { $("resposta").textContent = j.error || "No t'he entès."; return; }
      $("text").value = j.text;
      pregunta(j.text);
    };
    rec.start();
    $("parla").setAttribute("aria-pressed", "true");
  } catch {
    $("resposta").textContent = "Cal permís per fer servir el micròfon.";
  }
}
function para() {
  if (rec && rec.state === "recording") rec.stop();
  $("parla").setAttribute("aria-pressed", "false");
}
$("parla").addEventListener("pointerdown", comenca);
$("parla").addEventListener("pointerup", para);
$("parla").addEventListener("pointerleave", para);

estat();
