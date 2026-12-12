# Guió de la demo en viu — dissabte 12 de desembre (Equip 15, MondongoTV)

Runbook per a qui presenta: **diapositiva 7 («Demo en viu», 2:30–4:40)** de `docs/entrega/diapositives.md`. El
text a escriure o dir és en català; la resta és guia interna. Cada pas té el seu **Pla B**. Regla d'or: **si un pas
falla, no ho depuris en directe: aplica el Pla B i continua** (transparència: digues què passa).

Ports: `python scripts/serve.py` imprimeix l'URL (8000 per defecte; en una branca `tarea/<n>-…` el port és 8000 + n).
Aquí s'escriu `http://127.0.0.1:8000`; canvia'l si cal.

## 1. Llista de comprovació (5 minuts abans)

| ☐ | Què | Comanda / com | Correcte si… |
| --- | --- | --- | --- |
| ☐ | Models reals (`.env` al checkout principal amb `*_PROVIDER=aina` i la clau a `HELMCODE_API_KEY`; la posa una persona, mai al xat) | `python scripts/aina_check.py --live` | Tots els models en OK (0,5–1 s cadascun) |
| ☐ | Arrencar el servidor (memòria neta: un reinici buida l'informe de mestres) | `python scripts/serve.py` | Imprimeix `http://127.0.0.1:<port>`; `GET /api/salut` → `{"ok": true}` |
| ☐ | Perfil de navegador net (finestra privada o perfil nou, sense extensions, sense `localStorage` vell) | Chrome/Edge → finestra d'incògnit | La pàgina d'inici mostra els camps buits |
| ☐ | Micròfon | Permet el micròfon per a `127.0.0.1`; escull el dispositiu correcte; digues «Hi havia una vegada» | El halo blau apareix a la paraula en parlar |
| ☐ | So | Volum de l'ordinador alt; prova «🔊 Escolta el conte» | Se sent la veu de Matxa |
| ☐ | Pestanyes preparades (en aquest ordre) | `/`, `/static/llegir/index.html?conte=drac-petit`, `/static/escriure/index.html`, `/static/mestre/index.html`, `/static/familia/index.html` | Totes carreguen |
| ☐ | **Vídeo Pla B a punt** (no depèn de la xarxa) | Obre `video/out/pla-b.mp4` al reproductor local, aturat al primer fotograma | El fitxer existeix. Si no: `cd video && npm install && npm run render:pla-b` (cal fer-ho **abans**; `video/out/` no és al repositori). Alternativa més llarga: `npm run render:demo` → `video/out/demo.mp4` (≈ 105 s, tota l'app amb models `mock`) |
| ☐ | Cronòmetre | Demo: màxim 2 min 10 s (2:30 → 4:40) | — |
| ☐ | Xarxa | Wi-Fi del recinte provat; **punt d'accés del mòbil** com a reserva | `aina_check.py --live` OK |

> `video/out/pla-b.mp4` i `video/out/demo.mp4` són generats i ignorats pel git: renderitza'ls i desa'n còpia local
> abans de la presentació. Instruccions: `video/pla-b.md` i `docs/estat.md` (secció *Plan-B demo video*).

## 2. Guió, pas a pas

Sempre explica en veu alta què fas. Temps orientatius dins de la diapositiva 7.

### Pas 1 — Inici (2:30–2:50)
1. Obre `http://127.0.0.1:8000/` (pàgina d'inici amb el menú: 📖 Llegir, ✏️ Escriure, 🎲 Jocs, 🗣 Parlar, 🍎 Mestres, 🏠 Famílies).
2. Omple: **Nom** = `Nur` (nom inventat, mai dades reals) · **Codi de classe** = `DEMO` · **La meva llengua** = ucraïnès ·
   **El meu accent** = central · **Com es dibuixen els contes** = el per defecte (previsualització a la mateixa pàgina).
3. Frase: *«Sense comptes ni àudio desat: només un sobrenom i un codi de classe.»*

**Pla B:** si un camp no desa, recarrega i torna a escriure'l (es guarda només al navegador). Si l'estil no es veu, deixa el per defecte.

### Pas 2 — Llegir «El drac petit» (2:50–3:40)
1. Clica **📖 Llegir** → biblioteca (`/static/llegir/biblioteca.html`) i obre «El drac petit». Drecera: `/static/llegir/index.html?conte=drac-petit`.
2. Prem **🎙 Llegeix · Espai o un toc** (el botó passa a **🟢 Parla · Prem per acabar**; no cal mantenir-lo premut).
   Llegeix en veu alta la primera frase de la pàgina tal com surt a pantalla (la mostra `#frase`).
3. Assenyala: **halo blau** a la paraula objectiu mentre parles (senyal local immediat) → **paraules en verd** quan Whisper
   retorna (~1,5–2,5 s). Toca per acabar; l'escena es mou (el drac petit).
4. **Toca una paraula** → pista en ucraïnès (SalamandraTA).
5. Prem **🔊 Escolta el conte** (Matxa llegeix la pàgina i il·lumina cada paraula).
6. Passa pàgina amb **Següent ▶**.
7. *Només si hi ha temps:* marca **🎯 Pràctica de pronunciació** (desactivada per defecte), llegeix i obre el repàs d'una
   paraula (**🔊 Escolta la paraula** + **🎙 Mantén i repeteix**). Digues: «no puntua fonemes ni fa diagnòstic».

**Pla B (soroll del recinte / micròfon):**
- Soroll o el micròfon no recull: obre el desplegable **Sense micròfon** i escriu la frase al camp «Escriu el que has llegit» → **Comprova**. L'escena es mou igualment.
- Cap dels dos va: **Següent ▶** o **🔊 Escolta el conte** (mode escolta: no necessita micròfon) i narra tu la lectura.
- Una paraula no es confirma en verd: no repeteixis; l'ambre és suau per disseny («mai creu vermella»). Digues-ho i continua.
- Pista en ucraïnès no arriba (passarel·la caiguda): el **glossari** local respon igualment; si no la tria, digues que hi ha alternativa per regles.
- «Escolta» sense veu: les paraules s'il·luminen en silenci (~0,5 s per paraula); és el comportament previst.

### Pas 3 — Escriure (3:40–4:10)
1. Menú → **✏️ Escriure** (`/static/escriure/index.html`).
2. Escriu al quadre «La teva història»: **`El drac vola per sobre del castell.`** (el punt i l'espai envien la frase; Enter afegeix el punt) → el drac vola pel damunt del castell, tal com diu el text.
3. Escriu: **`Hi havia un unicorn.`** → apareix l'adhesiu 🦄 (no cal que el catàleg el conegui).
4. *Si hi ha temps:* **🎬 He acabat: fes-ne un vídeo** (narració + sons; el vídeo queda al navegador, **⬇️ Baixa el vídeo**). **🔊 Veu i sons** silencia veu i efectes.

**Pla B:**
- Sense gateway (ALIA caiguda): el mateix flux funciona **per regles** sobre el catàleg; les dues frases de dalt estan al catàleg/CLDR, així que s'animen igual.
- Matxa/veu caiguda: la narració queda muda i l'escena s'anima igualment; pot passar-se a **🔊 Veu i sons** apagat.
- Un verb fora de la taula mostra «Encara no sé animar: …»: torna a les dues frases de dalt (no improvisis amb el jurat).
- No s'anima res: ensenya el vídeo Pla B a partir del fragment «drac que vola per sobre del castell».

### Pas 4 — Parlar / Jocs (4:10–4:20, opcional i breu)
- **🗣 Parlar** (`/static/parlar/index.html`): tria «El drac petit» i reexplica'l amb **🎙 Parla · Espai o un toc**; el personatge respon. Pla B: desplegable **Sense micròfon** → escriu al camp «Escriu-ho aquí» → **Envia**.
- **🎲 Jocs** (`/static/jocs/index.html`): quatre jocs de vocabulari; el més vistós és «Troba-la a l'escena» (la veu diu una paraula i la toquem al dibuix). Pla B: saltar-ho (és el pas més prescindible).

### Pas 5 — Mestres i Famílies (4:20–4:40)
1. **🍎 Mestres** (`/static/mestre/index.html`): obre la classe `DEMO`. Mostra **Resum** i **Alumnes**: coincidència amb el text, paraules/min (paraules correctes per minut, creixement i barem orientatiu del curs), pistes demanades, encallaments, escriptura. Marca **En directe** o prem **Actualitza** perquè surti el que acabes de fer amb *Nur*. **Imprimeix** per a «Imprimeix / desa en PDF».
2. Pestanya **Classroom**: enllaços de «Comparteix a Classroom» i, en mode `mock`, el flux d'inici de sessió/vinculació és simulat (cal un client OAuth de l'escola per al real: `docs/classroom.md`). No l'obris si no hi ha temps.
3. **🏠 Famílies** (`/static/familia/index.html`): Nom `Nur` + Codi `DEMO` → **Mira l'informe** (només lectura).
4. Tanca amb la diapositiva 8.

**Pla B:** si l'informe és buit, el servidor s'ha reiniciat (el progrés viu en RAM): repeteix una frase al pas 2 i torna a prémer **Actualitza**; si no hi ha temps, mostra la captura del vídeo Pla B (última escena de `demo.mp4`: informe de mestres).

## 3. Plans B globals

| Fallada | Què fer | Què dir |
| --- | --- | --- |
| **Soroll / micròfon** | Pas 2: **Sense micròfon** + «Comprova»; o **🔊 Escolta el conte** / **Següent ▶** | «El micròfon no ajuda amb tant de soroll; l'app té camí alternatiu.» |
| **Passarel·la AINA caiguda o lenta** | Segueix: l'app respon amb **alternativa per regles** (catàleg + glossari local per a les pistes; Escriure per regles). No esperis més de ~5 s per cap resposta | «Cada crida a un model té alternativa per regles: l'infant mai es queda penjat.» |
| **Wi-Fi caigut** | 1) prova el punt d'accés del mòbil; 2) si no, reprodueix `video/out/pla-b.mp4` i narra'l en directe (els subtítols en català es poden seguir sense so); 3) si cal demostrar l'app, `python scripts/serve.py` amb `*_PROVIDER=mock` (és el valor per defecte sense `.env`): tot funciona sense xarxa, **indicant-ho transparentment** | «Sense xarxa, això va amb models simulats; les latències reals les vam mesurar ahir amb Aina.» |
| **Servidor caigut** | Torna a executar `python scripts/serve.py`; el perfil és al navegador, però **l'informe de mestres es perd** | — |
| **Fora de temps** | Salta Pas 4 i els extres (🎯, 🎬) | — |

## 4. Referència ràpida (verificada al repositori)

| Pàgina | URL | Elements clau (id) |
| --- | --- | --- |
| Inici | `/` | `#alumne`, `#classe`, `#llengua`, `#accent`, `#estil` |
| Biblioteca | `/static/llegir/biblioteca.html` | `?nivell=` opcional |
| Llegir | `/static/llegir/index.html?conte=drac-petit` | `#llegeix`, `#escolta`, `#seguent`, `#conte`, `#lliure`, `#pronunciacio`, `#practica-escolta`, `#practica-grava`, `#text` (Sense micròfon) |
| Escriure | `/static/escriure/index.html` | `#text`, `#nova`, `#enrere`, `#so`, `#video`, `#baixa` |
| Parlar | `/static/parlar/index.html` | `#parla`, `#escolta`, `#torna`, `#text` |
| Jocs | `/static/jocs/index.html` | `[data-joc]` |
| Mestres | `/static/mestre/index.html` | `#actualitza`, `#auto`, `#imprimeix`, `#csv`, `#tab-classroom` |
| Famílies | `/static/familia/index.html` | `#alumne`, `#classe` |
| Salut | `/api/salut` | `{"ok": true}` |

Frases de la demo (idèntiques a la diapositiva 7): **«El drac vola per sobre del castell.»** · **«Hi havia un unicorn.»**
(Llegir: la primera frase de «El drac petit» tal com apareix a pantalla.) Límits a reconèixer si pregunten: veu
només en català central a la passarel·la, memòria RAM, alineació sobre transcripció (sense fonemes), lectura provada
en viu només amb veu de Matxa (`docs/estat.md` → *Known limits*).
