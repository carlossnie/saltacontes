// The Saltacontes boy on a screen: the vendored rig (motor/personatge.js) in a box, paused when off screen.
import { crearPersonatge } from "../motor/personatge.js";

/** Put the boy in `caixa` (a positioned element); he stands centred on its floor. Returns the character. */
export function posaNen(caixa, { mida, mirant = "front" } = {}) {
  const r = caixa.getBoundingClientRect();
  const alt = mida || Math.max(80, r.height * 0.9);
  return crearPersonatge(caixa, { mida: alt, x: r.width / 2, y: 2, mirant, pausaFora: true });
}
