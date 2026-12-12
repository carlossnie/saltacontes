// Google Classroom without OAuth or keys: the official «Share to Classroom» link
// (https://classroom.google.com/share?url=…). The browser only *navigates* there when the teacher or the child clicks:
// no script, no request from our pages. Classroom receives a Saltacontes link (+ the class code) only; a child's own
// story travels inside its link only when the child hands it in. Who shares decides what it becomes: a teacher creates
// an assignment/material/announcement, a pupil attaches it to an assignment and hands it in.

const SHARE = "https://classroom.google.com/share";

// Absolute link to a Saltacontes page carrying the class code, so a child arriving from Classroom lands in the right
// class (comu/api.js stores `?classe=`). Array values become repeated params.
export function enllacSaltacontes(path, params = {}) {
  const u = new URL(path, location.origin);
  if (u.origin !== location.origin || !["http:", "https:"].includes(u.protocol)) throw new TypeError("Enllaç no vàlid");
  for (const [k, v] of Object.entries(params)) {
    for (const x of Array.isArray(v) ? v : [v]) if (x != null && x !== "") u.searchParams.append(k, x);
  }
  return u.href;
}

// tipus: "assignment" | "material" | "announcement" | "question" (Classroom's itemtype; ignored for pupils).
export function enllacClassroom({ url, titol, text, tipus } = {}) {
  const u = new URL(SHARE);
  u.searchParams.set("url", url);
  if (titol) u.searchParams.set("title", titol);
  if (text) u.searchParams.set("body", text);
  if (tipus) u.searchParams.set("itemtype", tipus);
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
  if (!/^[\p{L}\p{N}_-]{1,20}$/u.test(classe) || (localStorage.alumne || "").trim()) return;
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
    localStorage.alumne = nom;
    location.reload(); // the page reads the profile once, at start
  };
  const main = document.querySelector("main");
  main.insertBefore(f, main.children[1] || null);
  i.focus();
}
