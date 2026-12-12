// Google Classroom without OAuth or keys: the official «Share to Classroom» link
// (https://classroom.google.com/share?url=…). The browser only *navigates* there when the teacher or the child clicks:
// no script, no request from our pages. Classroom receives a Saltacontes link (+ the class code) only; a child's own
// story travels inside its link only when the child hands it in. Who shares decides what it becomes: a teacher creates
// an assignment/material/announcement, a pupil attaches it to an assignment and hands it in.

const SHARE = "https://classroom.google.com/share";
const TIPUS_CLASSROOM = new Set(["assignment", "material", "announcement", "question"]);
const CTRL_RE = /[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]/g;

// Absolute link to a Saltacontes page carrying the class code, so a child arriving from Classroom lands in the right
// class (comu/api.js stores `?classe=`). Array values become repeated params.
export function enllacSaltacontes(path, params = {}) {
  if (typeof path !== "string" || !path.trim() || CTRL_RE.test(path)) throw new TypeError("Enllaç no vàlid");
  const u = new URL(path, location.origin);
  if (u.origin !== location.origin || !["http:", "https:"].includes(u.protocol)) throw new TypeError("Enllaç no vàlid");
  for (const [k, v] of Object.entries(params)) {
    for (const x of Array.isArray(v) ? v : [v]) if (x != null && x !== "") u.searchParams.append(k, String(x));
  }
  return u.href;
}

// tipus: "assignment" | "material" | "announcement" | "question" (Classroom's itemtype; ignored for pupils).
export function enllacClassroom({ url, titol, text, tipus } = {}) {
  if (typeof url !== "string" || !url.trim() || CTRL_RE.test(url)) throw new TypeError("Enllaç no vàlid");
  const base = typeof location !== "undefined" && location?.origin ? location.origin : undefined;
  const dest = new URL(url, base);
  if (!["http:", "https:"].includes(dest.protocol)) throw new TypeError("Enllaç no vàlid");
  const u = new URL(SHARE);
  u.searchParams.set("url", dest.href);
  if (titol) u.searchParams.set("title", String(titol).replace(CTRL_RE, ""));
  if (text) u.searchParams.set("body", String(text).replace(CTRL_RE, ""));
  if (TIPUS_CLASSROOM.has(tipus)) u.searchParams.set("itemtype", tipus);
  return u.href;
}

// opts: an object, or a function returning one (read at click time, for content that keeps changing).
export function botoClassroom(opts, etiqueta, cls = "boto secundari") {
  const a = document.createElement("a");
  a.className = `${cls} classroom`;
  const posa = () => { a.href = enllacClassroom(typeof opts === "function" ? opts() : opts); };
  posa();
  if (typeof opts === "function") a.addEventListener("click", posa);
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  a.textContent = etiqueta;
  return a;
}

// Pupil's «Lliura a Classroom» (hand in) button.
export const botoLliura = (opts) => botoClassroom(opts, "🎓 Lliura a Classroom");

// A child who arrives from a Classroom link (`?classe=`) without a nickname is asked for one first, so the teacher's
// report shows them instead of «anonim». Nickname only, stored in this browser (like the home page).
export function demanaNom() {
  const classe = new URLSearchParams(location.search).get("classe")?.trim() || "";
  let actual = "";
  try { actual = (localStorage.alumne || "").trim(); } catch { /* private mode */ }
  if (!/^[\p{L}\p{N}_-]{1,20}$/u.test(classe) || actual) return;
  const main = document.querySelector("main");
  if (!main) return;
  const f = document.createElement("form");
  f.className = "targeta fila nom-classroom";
  const l = document.createElement("label");
  l.textContent = "Hola! Com et dius? ";
  const i = document.createElement("input");
  i.autocomplete = "off";
  i.size = 10;
  i.required = true;
  l.append(i);
  const b = document.createElement("button");
  b.textContent = "Som-hi!";
  f.append(l, b);
  f.onsubmit = (e) => {
    e.preventDefault();
    const nom = i.value.trim().slice(0, 30);
    if (!nom || /[\x00-\x1f\x7f<>]/.test(nom)) return;
    try { localStorage.alumne = nom; } catch { /* private mode */ }
    location.reload(); // the page reads the profile once, at start
  };
  main.insertBefore(f, main.children[1] || null);
  i.focus();
}
