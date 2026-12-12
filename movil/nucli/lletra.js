// Photo of the child's own writing → text. The phone cleans the photo; the team's server reads it (POST
// /api/escriure/foto: Tesseract in memory, nothing stored, ALIA fixes only reading errors) and the child checks the
// text before it goes on, exactly as if typed (same /api/escriure/escenes path).
//
// prepara(file) → a canvas ready to read: oriented (EXIF), at most 1600 px, greyscale, contrast stretched and
// lined-paper / shadow flattened (a big blur subtracted), so pencil on any paper reads as dark ink on white.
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
  // the background (paper, shadows, lines): the same image very blurred
  const fons = document.createElement("canvas");
  fons.width = w; fons.height = hgt;
  const gf = fons.getContext("2d", { willReadFrequently: true });
  gf.filter = `blur(${Math.max(8, Math.round(w / 60))}px)`;
  gf.drawImage(c, 0, 0);
  const img = g.getImageData(0, 0, w, hgt), bg = gf.getImageData(0, 0, w, hgt).data, d = img.data;
  const lum = (a, i) => 0.299 * a[i] + 0.587 * a[i + 1] + 0.114 * a[i + 2];
  // ink = how much darker than its own background; then stretch so the darkest 2 % is black
  const tinta = new Float32Array(w * hgt);
  let max = 1;
  for (let i = 0, p = 0; i < d.length; i += 4, p++) {
    const v = Math.max(0, lum(bg, i) - lum(d, i));
    tinta[p] = v;
    if (v > max) max = v;
  }
  const hist = new Uint32Array(256);
  for (const v of tinta) hist[Math.min(255, Math.round((v / max) * 255))]++;
  let acc = 0, top = 255;
  for (let b = 255; b > 0; b--) { acc += hist[b]; if (acc > tinta.length * 0.02) { top = b; break; } }
  const escala = 255 / Math.max(8, (top / 255) * max);
  for (let i = 0, p = 0; i < d.length; i += 4, p++) {
    const v = 255 - Math.min(255, tinta[p] * escala);
    d[i] = d[i + 1] = d[i + 2] = v < 200 ? v * 0.6 : 255; // soft threshold: faint paper lines go white
    d[i + 3] = 255;
  }
  g.putImageData(img, 0, 0);
  return c;
}

/** Sends the cleaned page (JPEG, ≤ 1600 px) to the server's reader. */
export async function llegeix(canvas) {
  const blob = await new Promise((r) => canvas.toBlob(r, "image/jpeg", 0.9));
  if (!blob) return { error: "No he pogut preparar la foto." };
  const res = await api("/api/escriure/foto", { form: { imatge: new File([blob], "pagina.jpg", { type: "image/jpeg" }) } });
  if (!res.ok) return { error: res.status === 503 ? "Ara no puc llegir fotos. Escriu-ho o dicta-ho." : "No he pogut llegir la foto. Torna-ho a provar." };
  return { text: res.data.text || "", via: res.data.via };
}
