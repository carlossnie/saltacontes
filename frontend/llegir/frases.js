// Guided sentences: on a page with two or more sentences the reader shows which one to read now, so a young child never
// loses the place when the first one is done. Pure (no DOM): llegir.js paints what this returns.
//   - each sentence starts on its own line with its number in the margin (green ✓ once read, the current one bigger);
//   - the current sentence sits on a soft yellow band, the ones still to come are faded, the read ones keep their marks;
//   - a row of dots above the text says «Frase 1 de 2».
// The next sentence only becomes current when the reader finishes the previous one (llegir.js `completaFrase`).

/** @param {number[]} frases  sentence indices of the page, in reading order
 *  @param {number} focal     the sentence being read (or narrated) now
 *  @param {(j: number) => boolean} llegida  true once sentence j has its final result
 *  @param {boolean} lliure   «Al meu aire»: no guide, every sentence looks the same
 *  @returns {{ visible: boolean, total: number, ara: number, punts: {num: number, estat: "feta"|"ara"|"falta"}[], text: string }} */
export function guiaFrases(frases, focal, llegida = () => false, lliure = false) {
  const total = frases.length;
  const k = frases.indexOf(focal);
  const ara = k < 0 ? 0 : k + 1;
  const punts = frases.map((j, n) => ({ num: n + 1, estat: j === focal && !lliure ? "ara" : llegida(j) ? "feta" : "falta" }));
  const visible = total > 1 && !lliure && ara > 0;
  return { visible, total, ara, punts, text: visible ? `Frase ${ara} de ${total}` : "" };
}

/** The message after a sentence that is not the page's last: name the next one so the child looks for its number. */
export const missatgeSeguent = (num, total) =>
  num === total ? `Molt bé! Ara l'última frase, la número ${num}.` : `Molt bé! Ara la frase número ${num}.`;
