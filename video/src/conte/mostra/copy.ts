// Every word on screen in the Conte sample, in one place for a native speaker to review (Catalan only).
import {T} from '../kit/theme';
import type {Phrase} from '../kit/fx';

export const C = {
  hook1: 'Aquest conte no es mou…',
  hook2: '…fins que algú el llegeix.',
  notaLlegir: 'Llegeix-lo en veu alta.',
  notaEscriure: 'Si ho escrius, passa.',
  notaExacte: '…exactament com ho escrius.',
  simulacio: 'Simulació',
  guio: {
    titol: 'El guió que fa la IA',
    files: [
      {k: 'personatge', v: 'drac', color: T.tomaquet},
      {k: 'acció', v: 'volar', color: T.cel},
      {k: 'camí', v: 'per sobre del castell', color: T.pruna},
      {k: 'emoció', v: 'content', color: T.fulla},
    ],
  },
  titol: 'Saltacontes',
  lema: 'Contes que es mouen amb la teva veu.',
  equip: 'EQUIP 15 · AinaHack 2026',
};

/** Nur's own sentence, phrase by phrase: each phrase's colour marks the part of the picture it makes. */
export const ESCRIU: Phrase[] = [
  {text: 'El drac', color: T.tomaquet},
  {text: ' vola', color: T.cel},
  {text: ' per sobre del castell', color: T.pruna, wait: 46},
  {text: '.'},
];
