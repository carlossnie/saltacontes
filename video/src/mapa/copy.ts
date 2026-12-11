// Every word on screen in the effects showcase, in Catalan, for a native speaker to review.
export const COPY = {
  ganxo: {count: 'municipis', l1: 'Totes les xifres oficials hi són.', l2: 'Però ningú no les troba quan les necessita.'},
  pregunta: {who: 'Periodista local', q: 'Quant costa el lloguer a Tremp?'},
  resposta: {title: 'Lloguer mitjà', unit: '€/mes'},
  accent: {line: "Respon amb l'accent de la zona.", veus: {central: 'Central', 'nord-occidental': 'Nord-occidental', valencia: 'Valencià'} as Record<string, string>},
  verifica: {
    header: 'Ple municipal',
    tag: 'Text inventat per a la demo',
    // Each claim: words before, the claim itself (highlighted), words after.
    parts: [
      ['«A ', 'Vic ja som més de 50.000 veïns', ','],
      [' i a ', 'Olot el lloguer mitjà supera els 700 euros', '.'],
      [' Per això, ', "l'any que ve farem un pavelló nou a Balaguer", '.»'],
    ],
    verdicts: ['Coincideix', 'Difereix', 'No verificable'],
  },
  final: {name: 'Acompanya', apos: "'m", motto: 'Cada xifra, amb la seva font.', team: 'EQUIP 15 · AinaHack 2026'},
  fontEmex: 'Font: Idescat, EMEX',
};
