// Every word on screen (Catalan), in story order. One real figure, with its source; the rest is a labelled example.
// Story: a number → why it happens → the turn (what if rights went looking for people?) →
// one right travelling from open data to one person (Trobar → Arribar → Acompanyar) → made with Aina → promise.

export const COPY = {
  xifra: {
    pre: 'A Catalunya,',
    line: "de les llars amb dret a l'ingrés mínim vital no l'han demanat.",
    source: "Font: AIReF, 5a Opinió sobre l'IMV (2026), gràfic 11. Dades de 2025.",
  },
  perque: ['No és que no el necessitin.', 'És que ningú no els ho ha dit.', 'I el tràmit fa por.'],
  gir: {
    q: 'I si fossin els drets els que anessin a buscar les persones?',
    name: 'Acompanya',
    nameEnd: "'m",
    sub: 'Radar de drets',
    tag: 'Trobem on es perden els drets i acompanyem cada persona a recuperar-los.',
  },
  header: 'Com funciona',
  trobar: {
    title: 'Trobar on es perden els drets',
    body: 'Serveis socials pregunta amb la veu. Aina tria la consulta; el codi respon amb dades obertes.',
    ask: 'A quins municipis hi ha més gent sota el llindar i menys perceptors?',
    label: 'Municipi A',
    labelNote: 'Molta gent sota el llindar, pocs perceptors.',
    note: 'Dades il·lustratives',
  },
  arribar: {
    title: 'Arribar a qui no ho sap',
    body: 'Un cartell en lectura fàcil, en les llengües del barri, amb àudio i un QR.',
    poster: [
      {code: 'CA', text: 'Pots tenir dret a ajuts.', sub: 'Escaneja el codi. T’hi acompanyem.'},
      {code: 'ES', text: 'Puedes tener derecho a ayudas.', sub: 'Escanea el código. Te acompañamos.'},
      {code: 'RO', text: 'Poți avea dreptul la ajutoare.', sub: 'Scanează codul. Te însoțim.'},
    ],
    listen: 'Escolta',
  },
  acompanyar: {
    title: "Acompanyar fins a l'últim clic",
    body: 'La Laia escaneja el QR i parla. Tres preguntes, no quaranta camps.',
    said: 'Visc sola amb la meva filla de 8 anys i ara no tinc feina.',
    ask: 'Quants diners entren a casa cada mes?',
    answer: 'Uns 600 euros.',
    result: 'Pots tenir dret al títol de família monoparental.',
    resultSource: 'Cada requisit, amb la seva font.',
    formTitle: 'Sol·licitud · Títol de família monoparental',
    fields: [
      ['Persones a la llar', '2'],
      ['Fills menors', '1'],
      ['Situació laboral', 'Sense feina'],
    ],
    button: 'Enviar sol·licitud',
    last: "L'últim clic és seu.",
    note: 'Exemple il·lustratiu',
  },
  aina: {
    head: 'Fet amb Aina',
    box: "MODELS D'AINA:",
    items: [
      ['Whisper Large v3 per a català', 'escolta'],
      ['Prelude-9B', 'tria la consulta'],
      ['CatDecide-1', 'sap quan ha de preguntar'],
      ['ALIA-40B', 'redacta'],
      ['SalamandraTA-7B', 'tradueix'],
      ['Matxa TTS', 'parla'],
    ],
    line: 'La IA escolta, entén i parla en català. Les regles decideixen.',
  },
  final: {
    name: 'Acompanya',
    nameEnd: "'m",
    sub: 'Radar de drets',
    motto: 'Cap dret sense reclamar.',
    box1: 'EQUIP 15 · REPTE 4',
    box2: 'AinaHack 2026 | 11 i 12 de desembre',
  },
};
