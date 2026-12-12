// Which sound a scene makes (#132, #283). Pure (no DOM, no WebAudio) so Node tests can check every catalogue action
// offline. comu/so.js synthesises the sounds named here; comu/escena.js asks what to play.

/** Every sound comu/so.js can make (tests/so.test.mjs checks the two lists match). */
export const NOMS_SONS = ["pop", "salta", "vola", "cau", "menja", "esquitx", "musica", "cor", "dorm", "passos",
  "espurna", "nega", "riu", "plora", "cop", "parla", "amaga", "seu", "mira", "espera", "moneda", "pagina"];

/** The sound an action makes. Every action of backend/app/data/cataleg.json has one (tested): a sound that fits it,
 * never an unrelated one; quiet actions get a soft one. */
export const SO_ACCIO = {
  volar: "vola", saltar: "salta", pujar: "salta", jugar: "salta", baixar: "pop", caure: "cau", menjar: "menja",
  nedar: "esquitx", rentar: "esquitx", pescar: "esquitx", ballar: "musica", cantar: "musica", musica: "musica",
  celebrar: "musica", abracar: "cor", donar: "cor", saludar: "pop", dormir: "dorm", arribar: "passos",
  caminar: "passos", correr: "passos", entrar: "passos", sortir: "passos", riure: "riu", plorar: "plora",
  empenyer: "cop", agafar: "pop", pensar: "espurna", buscar: "passos",
  parlar: "parla", telefonar: "parla", amagar: "amaga", seure: "seu", mirar: "mira", fotografiar: "mira",
  esperar: "espera", comprar: "moneda", llegir: "pagina", escriure: "espurna", estudiar: "pagina",
  pintar: "espurna", cuinar: "esquitx", construir: "cop", plantar: "espurna", cosir: "espurna",
};

/** The sound one action makes: «no» shakes the head, unknown actions with an activity icon sparkle. */
export const soAccio = (ac, ambIcona = false) => (ac?.no ? "nega" : SO_ACCIO[ac?.fa] ?? (ambIcona ? "espurna" : null));

/**
 * Will this scene sound by itself? `entren`: how many characters pop in (new or hidden ones that are not walking in).
 * When it would be silent (same place, same characters, no action, or an action with no sound) the engine plays the
 * soft page cue instead, so every page of every book has an audible, never unrelated, cue.
 */
export function escenaSona(escena, entren = 0, ambIcona = () => false) {
  if (entren > 0) return true;
  return (escena?.accions ?? []).some((a) => soAccio(a, ambIcona(a.fa)));
}
