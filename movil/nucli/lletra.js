// Photo of the child's own writing → text. The phone cleans the photo; the team's server reads it (POST
// /api/escriure/foto: Tesseract in memory, nothing stored, ALIA fixes only reading errors) and the child checks the
// text before it goes on, exactly as if typed (same /api/escriure/escenes path).
//
// prepara(file) → a canvas ready to read: oriented (EXIF), at most 1600 px, the paper estimated by a grey closing (so
// light, shadows, the table and big drawings drop out), ink taken relative to its own paper, faint marks and a
// notebook's ruled lines erased, and the page straightened (tilt found from the lines). Checked by
// scripts/check_ocr_foto.py on tests/fixtures/ocr (0.69-0.92 → 0.95-0.99 of the text read back).
// llegeix(canvas) → { text, via } or { error } (no server, no OCR installed, not a photo).

import { api } from "./api.js";
const MAX = 1600;

export async function prepara(file) {
  const bmp = await createImageBitmap(file, { imageOrientation: "from-image" });
  const k = Math.min(1, MAX / Math.max(bmp.width, bmp.height));
  const w = Math.round(bmp.width * k), hgt = Math.round(bmp.height * k);
  const c = document.createElement("canvas");
  c.width = w; c.height = hgt;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.drawImage(bmp, 0, 0, w, hgt);
  bmp.close?.();
  const d = g.getImageData(0, 0, w, hgt).data;
  const lum = new Float32Array(w * hgt);
  for (let i = 0, p = 0; i < d.length; i += 4, p++) lum[p] = 0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2];

  // the paper (with its light, shadows, the table and the drawings): a grey closing on a quarter-size copy. Strokes
  // thinner than the window vanish into the paper; the table, a hand's shadow and big filled drawings stay as they
  // are, so only the writing is darker than its own background.
  const q = 4, sw = Math.ceil(w / q), sh = Math.ceil(hgt / q);
  let petit = new Float32Array(sw * sh);
  for (let y = 0; y < sh; y++) for (let x = 0; x < sw; x++) {
    let m = 0;
    for (let yy = y * q; yy < Math.min(hgt, y * q + q); yy++) for (let xx = x * q; xx < Math.min(w, x * q + q); xx++) m = Math.max(m, lum[yy * w + xx]);
    petit[y * sw + x] = m;
  }
  const r = Math.max(4, Math.round(Math.max(sw, sh) / 45));
  petit = filtre(filtre(petit, sw, sh, r, Math.max), sw, sh, r, Math.min);
  const fons = new Float32Array(w * hgt);
  for (let y = 0; y < hgt; y++) for (let x = 0; x < w; x++) {
    // bilinear, so the paper has no quarter-size steps
    const fx = Math.min(sw - 1.001, Math.max(0, x / q - 0.5)), fy = Math.min(sh - 1.001, Math.max(0, y / q - 0.5));
    const x0 = fx | 0, y0 = fy | 0, ax = fx - x0, ay = fy - y0, i0 = y0 * sw + x0;
    fons[y * w + x] = (petit[i0] * (1 - ax) + petit[i0 + 1] * ax) * (1 - ay) + (petit[i0 + sw] * (1 - ax) + petit[i0 + sw + 1] * ax) * ay;
  }
  // ink = how much darker than its own paper, relative to the paper's brightness (a dim corner reads like a bright one)
  const tinta = new Float32Array(w * hgt);
  for (let p = 0; p < tinta.length; p++) tinta[p] = Math.max(0, fons[p] - lum[p]) / Math.max(40, fons[p]);
  const hist = new Uint32Array(256);
  for (const v of tinta) hist[Math.min(255, Math.round(v * 255))]++;
  let acc = 0, top = 255;
  for (let b = 255; b > 0; b--) { acc += hist[b]; if (acc > tinta.length * 0.01) { top = b; break; } }
  const fort = Math.max(0.12, top / 255); // the strokes' own darkness
  // faint marks (notebook lines, paper grain, jpeg noise) under a third of the strokes' darkness go white
  const blanc = new Uint8ClampedArray(w * hgt);
  for (let p = 0; p < tinta.length; p++) {
    const v = tinta[p] / fort;
    blanc[p] = v < 0.38 ? 255 : 255 - Math.min(255, Math.round(((v - 0.38) / 0.37) * 255));
  }
  const angle = inclinacio(blanc, w, hgt);
  const img = g.createImageData(w, hgt), o = img.data;
  for (let i = 0, p = 0; p < blanc.length; i += 4, p++) { o[i] = o[i + 1] = o[i + 2] = blanc[p]; o[i + 3] = 255; }
  g.putImageData(img, 0, 0);
  let recte = c;
  if (Math.abs(angle) >= 0.3) {
    // straighten the lines: Tesseract reads a page tilted more than a few degrees badly
    recte = document.createElement("canvas");
    recte.width = w; recte.height = hgt;
    const gr = recte.getContext("2d", { willReadFrequently: true });
    gr.fillStyle = "#fff"; gr.fillRect(0, 0, w, hgt);
    gr.translate(w / 2, hgt / 2); gr.rotate((-angle * Math.PI) / 180); gr.drawImage(c, -w / 2, -hgt / 2);
  }
  treuRatlles(recte);
  return recte;
}

/** Erases a notebook's ruled lines (long thin horizontal runs) and keeps the letters that cross them. */
function treuRatlles(cv) {
  const w = cv.width, h = cv.height, g = cv.getContext("2d", { willReadFrequently: true });
  const img = g.getImageData(0, 0, w, h), d = img.data, fosc = (x, y) => d[(y * w + x) * 4] < 170;
  const llarg = Math.round(w * 0.12), gruix = Math.max(3, Math.round(h / 300));
  const esborra = [];
  for (let y = 0; y < h; y++) {
    let x0 = -1;
    for (let x = 0; x <= w; x++) {
      // a run may hop one-pixel gaps (a line drawn faintly or bent by the paper)
      const f = x < w && (fosc(x, y) || (x + 1 < w && fosc(x + 1, y) && x0 >= 0));
      if (f && x0 < 0) x0 = x;
      else if (!f && x0 >= 0) { if (x - x0 >= llarg) esborra.push(y, x0, x); x0 = -1; }
    }
  }
  for (let i = 0; i < esborra.length; i += 3) {
    const y = esborra[i];
    for (let x = esborra[i + 1]; x < esborra[i + 2]; x++) {
      // a letter's stroke goes on above or below the line's thickness: keep it
      const dalt = y - gruix >= 0 && fosc(x, y - gruix), baix = y + gruix < h && fosc(x, y + gruix);
      if (!(dalt && baix)) { const k = (y * w + x) * 4; d[k] = d[k + 1] = d[k + 2] = 255; }
    }
  }
  g.putImageData(img, 0, 0);
}

/** Running max or min over a (2r+1)² window, separable (van Herk / Gil-Werman: three steps per pixel per pass). */
function filtre(src, w, h, r, op) {
  const pas = (a, n, stride, count, base) => {
    const k = 2 * r + 1, out = new Float32Array(n), f = new Float32Array(n + k), b = new Float32Array(n + k);
    const at = (i) => a[base + Math.min(n - 1, Math.max(0, i - r)) * stride];
    for (let i = 0; i < n + k - 1; i++) f[i] = i % k === 0 ? at(i) : op(f[i - 1], at(i));
    for (let i = n + k - 2; i >= 0; i--) b[i] = (i + 1) % k === 0 || i === n + k - 2 ? at(i) : op(b[i + 1], at(i));
    for (let i = 0; i < n; i++) out[i] = op(b[i], f[i + k - 1]);
    return out;
  };
  const t = new Float32Array(w * h), o = new Float32Array(w * h);
  for (let y = 0; y < h; y++) { const row = pas(src, w, 1, 0, y * w); t.set(row, y * w); }
  for (let x = 0; x < w; x++) { const col = pas(t, h, w, 0, x); for (let y = 0; y < h; y++) o[y * w + x] = col[y]; }
  return o;
}

/** The tilt of the lines in degrees (positive: they go down to the right), from the dark pixels' row profile. */
function inclinacio(px, w, h) {
  const pts = [], salt = Math.max(1, Math.round(Math.max(w, h) / 500));
  for (let y = 0; y < h; y += salt) for (let x = 0; x < w; x += salt) if (px[y * w + x] < 128) pts.push(x, y);
  if (pts.length < 40) return 0;
  const puntua = (a) => {
    const s = Math.sin((a * Math.PI) / 180), co = Math.cos((a * Math.PI) / 180), bins = new Map();
    for (let i = 0; i < pts.length; i += 2) { const k = Math.round((pts[i + 1] * co - pts[i] * s) / salt); bins.set(k, (bins.get(k) || 0) + 1); }
    let e = 0; for (const v of bins.values()) e += v * v; return e;
  };
  let millor = 0, max = -1;
  for (let a = -15; a <= 15; a += 0.5) { const e = puntua(a); if (e > max) { max = e; millor = a; } }
  const base = millor;
  for (let a = base - 0.5; a <= base + 0.5; a += 0.1) { const e = puntua(a); if (e > max) { max = e; millor = a; } }
  return millor;
}

/** Sends the cleaned page (JPEG, ≤ 1600 px) to the server's reader. */
export async function llegeix(canvas) {
  const blob = await new Promise((r) => canvas.toBlob(r, "image/jpeg", 0.9));
  if (!blob) return { error: "No he pogut preparar la foto." };
  const res = await api("/api/escriure/foto", { form: { imatge: new File([blob], "pagina.jpg", { type: "image/jpeg" }) } });
  if (!res.ok) return { error: res.status === 503 ? "Ara no puc llegir fotos. Escriu-ho o dicta-ho." : "No he pogut llegir la foto. Torna-ho a provar." };
  return { text: res.data.text || "", via: res.data.via };
}
