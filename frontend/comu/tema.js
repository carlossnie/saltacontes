// Applies the child's settings (comu/ajustos.js) to <html> before the first paint: theme, motion, text size,
// contrast, the character... Classic script loaded in <head> of every paper page, next to comu/porta.js, so a dark
// page never flashes light. Also paints the night when an iris transition (comu/transicio.js) is arriving.
(function () {
  var CLAU = "saltacontes.ajustos";
  var MIDES = [0.85, 0.93, 1, 1.12, 1.25]; // text size steps 1-5 (3 = normal)
  var INTERFICIE = { petita: 0.92, normal: 1, gran: 1.1 };

  function llegeix() {
    try { return JSON.parse(localStorage.getItem(CLAU) || "{}") || {}; } catch (e) { return {}; }
  }
  var fosc = window.matchMedia ? matchMedia("(prefers-color-scheme: dark)") : null;
  var quiet = window.matchMedia ? matchMedia("(prefers-reduced-motion: reduce)") : null;

  function aplica(a) {
    a = a || llegeix();
    var h = document.documentElement, d = h.dataset;
    var tema = a.tema === "fosc" || (a.tema === "auto" && fosc && fosc.matches) ? "fosc" : "clar"; // default light
    d.tema = tema;
    h.style.colorScheme = tema === "fosc" ? "dark" : "light";
    var redueix = a.moviment === "redueix" || (a.moviment !== "ple" && quiet && quiet.matches);
    d.moviment = redueix ? "redueix" : "ple";
    d.personatge = a.personatge === false ? "amagat" : "visible";
    d.celebracions = a.celebracions === false ? "no" : "si";
    d.contrast = a.contrast ? "alt" : "normal";
    d.textures = a.textures === false ? "no" : "si";
    d.lletra = ["dislexia", "pal", "lligada"].indexOf(a.lletra) >= 0 ? a.lletra : "andika";
    d.cursor = a.cursorGran ? "gran" : "normal";
    d.regla = a.regla ? "si" : "no";
    d.simple = a.modeSimple ? "si" : "no";
    d.marques = a.marques || "tot";
    d.llibre = a.midaLlibre || "normal";
    d.direccio = a.direccio || "auto";
    var s = h.style;
    s.setProperty("--escala-text", String(MIDES[(a.midaText || 3) - 1] || 1));
    s.setProperty("--escala-ui", String(INTERFICIE[a.midaInterficie] || 1));
    s.setProperty("--interlineat", String(a.interlineat || 1.7));
    s.setProperty("--espai-lletres", (a.espaiLletres || 0) + "em");
    s.setProperty("--espai-paraules", (a.espaiParaules || 0) + "em");
    s.setProperty("--velocitat", String(a.velocitat || 1));
    return a;
  }

  aplica();
  function torna() { aplica(); }
  if (fosc && fosc.addEventListener) fosc.addEventListener("change", torna);
  if (quiet && quiet.addEventListener) quiet.addEventListener("change", torna);
  addEventListener("storage", function (e) { if (e.key === CLAU) torna(); });

  // an iris transition is arriving: the page starts in the night and comu/transicio.js opens it
  try {
    var t = JSON.parse(sessionStorage.getItem("saltacontes.transicio") || "null");
    if (t && Date.now() - t.t < 6000) {
      document.documentElement.classList.add("iris-arriba");
      // safety net: if the page never calls arriba() (a script failed) or is slow, lift the night after 2 s with no
      // animation, and drop the note so a late arriba() does not close the night again over a visible page
      setTimeout(function () {
        var html = document.documentElement;
        if (!html.classList.contains("iris-arriba")) return;
        html.classList.remove("iris-arriba");
        try { sessionStorage.removeItem("saltacontes.transicio"); } catch (e) { /* private mode */ }
      }, 2000);
    }
  } catch (e) { /* private mode */ }

  // reading ruler (Accessibilitat, paper.css .regla): a band that follows the pointer, or the focused control when
  // moving with the keyboard. Created on every paper page; shown only while data-regla="si".
  function regla() {
    if (!document.body || document.querySelector(".regla")) return;
    var r = document.createElement("div");
    r.className = "regla";
    r.setAttribute("aria-hidden", "true");
    document.body.appendChild(r);
    function mou(y) {
      if (document.documentElement.dataset.regla !== "si") return;
      var mig = (parseFloat(getComputedStyle(r).fontSize) || 18) * 1.8;
      r.style.setProperty("--regla-y", Math.max(0, y - mig) + "px");
    }
    addEventListener("pointermove", function (e) { mou(e.clientY); }, { passive: true });
    addEventListener("focusin", function (e) {
      var b = e.target && e.target.getBoundingClientRect ? e.target.getBoundingClientRect() : null;
      if (b && b.height) mou(b.top + b.height / 2);
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", regla); else regla();

  window.SaltacontesTema = { aplica: aplica, llegeix: llegeix };
  // Touch help for small children: hold a button to hear it, no accidental double taps (comu/tactil.js).
  // Adult pages (mestre/) opt out with <html data-sense-tactil>.
  if (!document.documentElement.hasAttribute("data-sense-tactil")) import("/static/comu/tactil.js").catch(function () { /* the page still works without it */ });
})();
