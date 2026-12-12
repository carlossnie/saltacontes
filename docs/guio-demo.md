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
| ☐ | Smoke check de pantalles, estàtics i APIs | `python scripts/check_demo_smoke.py --http-only` (o sense `--http-only` per provar també Chromium; afegeix `--url http://127.0.0.1:8000` si vols validar el servidor ja en marxa) | Tot en `ok` (0 errors) |
| ☐ | Arrencar el servidor (memòria neta: un reinici buida l'informe de mestres) | `python scripts/serve.py` | Imprimeix `http://127.0.0.1:<port>`; `GET /api/salut` → `{"ok": true}` |
| ☐ | Perfil de navegador net (finestra privada o perfil nou, sense extensions, sense `localStorage` vell) | Chrome/Edge → finestra d'incògnit (o `/?sessio=0` / menú d'avatar → **Surt**) | Obrir `/` redirigeix a **Benvinguda** (`/static/benvinguda/index.html`) amb el camp `Codi de la classe` buit |
| ☐ | Micròfon | Permet el micròfon per a `127.0.0.1`; prova a `/static/llegir/index.html?conte=drac-petit` amb **Llegeix en veu alta** | Apareix el halo blau i la barra guia a la paraula en parlar |
| ☐ | So | Volum de l'ordinador alt; prova **Escolta el conte** | Se sent la veu de Matxa |
| ☐ | Pestanyes preparades (en aquest ordre) | `/`, `/static/llegir/biblioteca.html`, `/static/llegir/index.html?conte=drac-petit`, `/static/escriure/index.html`, `/static/jocs/index.html`, `/static/parlar/index.html`, `/static/mestre/index.html`, `/static/familia/index.html` | Totes carreguen (Jocs, Parlar, Mestres i Famílies són més ràpids en pestanya pròpia, ja que `/` mostra només les dues portes infantils) |
| ☐ | **Vídeos Pla B a punt** (no depenen de la xarxa) | Obre `video/out/demo.mp4` (≈ 106 s, subtítols en català, sense àudio per narrar en directe) i/o `video/out/pla-b.mp4` (amb veu de Matxa) al reproductor local, aturats al primer fotograma | Els fitxers existeixen. Si no: `cd video && npm ci && npm run render:demo` (i/o `npm run render:pla-b`); cal fer-ho **abans**, ja que `video/out/` no és al repositori |
| ☐ | Cronòmetre | Demo: màxim 2 min 10 s (2:30 → 4:40) | — |
| ☐ | Xarxa | Wi-Fi del recinte provat; **punt d'accés del mòbil** com a reserva | `aina_check.py --live` OK |

> `video/out/demo.mp4` i `video/out/pla-b.mp4` són generats i ignorats pel git: renderitza'ls i desa'n còpia local
> abans de la presentació. Instruccions: `video/pla-b.md` i `docs/estat.md` (secció *Plan-B demo video*).

## 2. Guió, pas a pas

Sempre explica en veu alta què fas. Temps orientatius dins de la diapositiva 7.

### Pas 1 — Benvinguda, Entrar i Inici (2:30–2:50)
1. Obre `http://127.0.0.1:8000/` en una finestra neta: sense sessió al navegador redirigeix a **Benvinguda** (`/static/benvinguda/index.html`).
2. A **Benvinguda**: tria **La meva llengua** = `ucraïnès` (a la capçalera; es pot canviar en qualsevol moment des del selector del globus), escriu **Codi de la classe** = `DEMO` i prem **Comença** (o prem **Entra**).
3. A **Entrar** (`/static/entrar/index.html`): escriu **El teu nom o sobrenom** = `Nur` (nom inventat, mai dades reals), confirma **Codi de la classe** = `DEMO` i prem **Entra**. (Al peu hi ha els enllaços `Biblioteca`, `Mestres`, `Famílies`, `Privadesa`, i `Entra com a docent`.)
4. S'obre **Inici** (`/`): ensenya les **dues portes animades** — **Llegir** (`/static/llegir/biblioteca.html`) i **Escriure** (`/static/escriure/index.html`), navegables amb clic/toc o `←`/`→` + `Enter` —, el **selector del globus** (`La meva llengua de casa`) a la capçalera i el **menú d'avatar** (`El meu perfil`, `Configuració`, `Mode fosc`, `Ajuda`, `Canvia d'usuari`, `Surt`).
5. *Només si pregunten:* obre el menú d'avatar → **Configuració** (`/static/configuracio/index.html`) per ensenyar `Aparença` → `Com es dibuixen els contes` (amb previsualització en viu del drac), `Veu i so` (`Accent de la veu`) o `Accessibilitat` (`Lletra espaiada`, `Contrast alt`, `Regle de lectura`, `Mode senzill`).
6. Frase: *«Sense comptes ni àudio desat: només un sobrenom i un codi de classe.»*
7. Entra per la porta **Llegir** (clic o `Enter`).

**Pla B:** si Benvinguda, Entrar o Inici falla, navega directament a `/static/llegir/biblioteca.html` o `/static/llegir/index.html?conte=drac-petit`; si el servidor local cau, passa a `video/out/demo.mp4` (o `video/out/pla-b.mp4`).

### Pas 2 — Biblioteca i Llegir «El drac petit» (2:50–3:40)
1. A la **Biblioteca** (`/static/llegir/biblioteca.html`): ensenya breument els **226 contes actius** en prestatges paginats, el selector de mode a la capçalera (**🎤 En veu alta** / **📖 Al meu aire** — deixa **🎤 En veu alta** actiu), el carrusel **De la mestra** (si hi ha contes assignats), la cerca (**Cerca un conte**) i **Filtres** (`Quins contes vols veure?`: `Edat`, `De què va?`, `Quant dura?`, `Ja l'has llegit?`). Obre «El drac petit» (drecera: `/static/llegir/index.html?conte=drac-petit`).
2. Toca la **portada** del llibre per obrir la pàgina 1 (escenari a la pàgina esquerra, text a la dreta).
3. Prem el botó rodó del micròfon **Llegeix en veu alta** (`Toca o prem Espai` / `Toca i llegeix`, o prem `Espai`; passa a `T'escolto. Toca per acabar`, no cal mantenir-lo premut).
   Llegeix en veu alta la primera pàgina tal com surt a pantalla (`#frase`): *«Hi havia una vegada un drac petit que vivia al bosc. El drac estava trist perquè no tenia amics.»*
4. Assenyala: **halo blau** immediat (VAD local ≤ 40 ms) i barra guia provisional sota la paraula mentre parles → **paraules en verd** quan Whisper confirma (~1,5–2,5 s). Toca per acabar (o `Espai`); l'escena es mou a la pàgina esquerra (el drac petit al bosc).
5. **Toca una paraula** (p. ex. *trist*) en qualsevol moment → pista en ucraïnès (`trist → сумний`, SalamandraTA; il·limitades i sense haver d'intentar llegir abans).
6. Prem el botó d'altaveu **Escolta el conte** (Matxa llegeix la pàgina i il·lumina cada paraula).
7. Passa pàgina amb la fletxa **Pàgina següent**.
8. *Només si hi ha temps:* obre **Opcions de lectura** (icona de reguladors entre les fletxes de pàgina) per ensenyar **Al meu aire, sense micròfon**, **Ajuda per avançar** (`Estàndard` / `Flexible` / `Acompanyat`) o marca **Pràctica de pronunciació** (desactivada per defecte: repàs d'una paraula amb **Escolta la paraula** + **Mantén i repeteix**; digues: «no puntua fonemes ni fa diagnòstic»).

**Pla B (soroll del recinte / micròfon — flux pensat per a veu):**
- Soroll o el micròfon no recull / Whisper falla: prem **Escolta el conte** (mode escolta: no necessita micròfon) i passa pàgina amb **Pàgina següent** (o activa **Al meu aire, sense micròfon** a **Opcions de lectura**) mentre narres tu la lectura. Si cal mostrar el seguiment en directe amb l'escena animada, canvia a **`video/out/demo.mp4`** (o **`video/out/pla-b.mp4`**) o arrenca en mode **`mock`** (`*_PROVIDER=mock`, on el micròfon simulat reconeix automàticament la frase 1).
- Una paraula no es confirma en verd: no repeteixis; l'ambre és suau per disseny («mai creu vermella»). Digues-ho i continua.
- Pista en ucraïnès no arriba (passarel·la caiguda): el **glossari** local respon igualment (`trist → сумний`); digues que hi ha alternativa per regles.
- «Escolta el conte» sense veu: les paraules s'il·luminen en silenci (~0,5 s per paraula); és el comportament previst.

### Pas 3 — Escriure (3:40–4:10)
1. Clica el logo `Saltacontes` a la capçalera → **Inici** (`/`) → entra per la porta **Escriure** (`/static/escriure/index.html`).
2. Escriu al quadern de la pàgina dreta (`La teva història, pàgina 1`): **`El drac vola per sobre del castell.`** (el punt i l'espai, una pausa de 0,8 s, `Enter`, `Ctrl`/`Cmd+Enter` o el botó **Fes-ho moure** animen la frase) → el drac vola pel damunt del castell a la pàgina esquerra, narrat per Matxa amb efectes sonors.
3. Escriu: **`Hi havia un unicorn.`** → apareix l'adhesiu 🦄 (no cal que el catàleg el conegui).
4. *Si hi ha temps:* obre **He acabat** (entre les fletxes de pàgina) → **Fes-ne un vídeo** (narració + sons; el vídeo queda al navegador, **Baixa el vídeo**) i **Veu i sons** (silencia veu i efectes). Les fletxes **Pàgina anterior** / **Pàgina següent** (`Pàgina nova` a l'última) permeten continuar el conte.

**Pla B:**
- Sense gateway (ALIA caiguda): el mateix flux funciona **per regles** sobre el catàleg i els adhesius CLDR; les dues frases de dalt s'animen igualment.
- Matxa/veu caiguda: la narració queda muda i l'escena s'anima igualment; pots obrir **He acabat** i desactivar **Veu i sons**.
- Un verb fora de la taula mostra «Encara no sé animar: …»: torna a les dues frases de dalt (no improvisis amb el jurat).
- No s'anima res: ensenya `video/out/demo.mp4` a partir del fragment d'Escriure (~66 s) o `video/out/pla-b.mp4`.

### Pas 4 — Jocs i Parlar (4:10–4:20, opcional i breu)
*(Usa les pestanyes preparades: `/` mostra només les dues portes infantils.)*
- **Jocs** (`/static/jocs/index.html`): quatre jocs de vocabulari (**Troba-la a l'escena**, **Pont de llengües**, **Memory parlant**, **Completa la frase**) i a baix **Paraules per repassar** (recull les paraules consultades o encallades a Llegir). El més vistós és **Troba-la a l'escena** (Matxa diu una paraula i la toquem al dibuix). Pla B: **Pont de llengües** (funciona sense TTS ni SalamandraTA) o saltar-ho si falta temps.
- **Parlar** (`/static/parlar/index.html`): cerca o tria «El drac petit» i reexplica'l amb **🎙 Parla · Espai o un toc**; ALIA respon en personatge i Matxa ho llegeix (**🔊 Escolta**). Pla B: desplegable **⌨️ Sense micròfon** → camp «Escriu-ho aquí» → **Envia**, o saltar-ho si falta temps.

### Pas 5 — Mestres i Famílies (4:20–4:40)
1. **Mestres** (`/static/mestre/index.html`, o des de l'enllaç `Mestres` / `Entra com a docent` d'**Entrar**): obre la classe `DEMO` (o prem **+ Nova classe** si no és a la barra lateral). Mostra **Resum** i **Alumnes**: coincidència amb el text, paraules/min (paraules correctes per minut, creixement i barem orientatiu del curs), paraules consultades, encallaments, escriptura. Marca **En directe** o prem **Actualitza** perquè surti el que acabes de fer amb *Nur*. Assenyala les pestanyes **Tasques**, **Contes assignats** i **Classroom**, i els botons **Exporta CSV** i **Imprimeix**.
2. Pestanya **Classroom**: enllaços de «Comparteix a Classroom» i pla de lectura; en mode `mock`, el flux d'inici de sessió/vinculació és simulat (cal un client OAuth de l'escola per al real: `docs/classroom.md`). No l'obris si no hi ha temps.
3. **Famílies** (`/static/familia/index.html`, o des del peu `Famílies` d'**Entrar**): **Nom** `Nur` + **Codi de classe** `DEMO` → **Mira l'informe** (només lectura, **Imprimeix o desa en PDF**).
4. Tanca amb la diapositiva 8.

**Pla B:** Mestres i Famílies no fan servir IA (només estat en RAM del servidor), així que funcionen fins i tot amb la passarel·la caiguda. Si l'informe és buit perquè el servidor s'ha reiniciat, llegeix una frase al pas 2 (o en mode `mock`) i torna a prémer **Actualitza**; si no hi ha temps, mostra l'última escena de `video/out/demo.mp4` (~86 s, informe de mestres) o `video/out/pla-b.mp4`.

## 3. Plans B globals

| Fallada | Què fer | Què dir |
| --- | --- | --- |
| **Soroll / micròfon** | Pas 2: **Escolta el conte** + **Pàgina següent** (o **Al meu aire, sense micròfon** a **Opcions de lectura**); si cal ensenyar el seguiment amb veu, reprodueix `video/out/demo.mp4` / `video/out/pla-b.mp4` o passa a mode `mock` | «El micròfon no ajuda amb tant de soroll; us ensenyo el mode escolta / la gravació de suport.» |
| **Passarel·la AINA caiguda o lenta** | Segueix: l'app respon amb **alternativa per regles** (catàleg + glossari local per a les pistes; Escriure per regles; Mestres/Famílies sense IA). No esperis més de ~5 s per cap resposta | «Cada crida a un model té alternativa per regles: l'infant mai es queda penjat.» |
| **Wi-Fi caigut** | 1) prova el punt d'accés del mòbil; 2) si no, reprodueix `video/out/demo.mp4` (subtítols en català, sense àudio per narrar en directe) o `video/out/pla-b.mp4` (amb veu de Matxa); 3) si cal demostrar l'app interactivament, `python scripts/serve.py` amb `*_PROVIDER=mock` (és el valor per defecte sense `.env`): tot funciona sense xarxa, **indicant-ho transparentment** | «Sense xarxa, això va amb models simulats; les latències reals les vam mesurar ahir amb Aina.» |
| **Servidor caigut** | Torna a executar `python scripts/serve.py`; el perfil és al navegador, però **l'informe de mestres es perd** | — |
| **Fora de temps** | Salta Pas 4 i els extres (**Configuració**, **Opcions de lectura** / **Pràctica de pronunciació**, **Fes-ne un vídeo**) | — |

## 4. Referència ràpida (verificada al repositori)

| Pàgina | URL | Elements clau (id / selector) |
| --- | --- | --- |
| Benvinguda | `/static/benvinguda/index.html` | `#llengua`, `#classe` (botó «Comença», enllaç «Entra») |
| Entrar | `/static/entrar/index.html` | `#alumne`, `#classe`, `#boto-entra`, `#a-docent` |
| Inici | `/` | `#porta-llegir`, `#porta-escriure` (capçalera: selector de llengua i menú d'avatar) |
| Configuració | `/static/configuracio/index.html` | `#cerca`, `#perfil`, `#lectura`, `#so`, `#idioma`, `#aparenca`, `#accessibilitat`, `#privacitat`, `#ajuda`, `#sobre` |
| Biblioteca | `/static/llegir/biblioteca.html` | `#del-mestre`, `#obre-filtres`, `#obre-cerca` / `#q`, `#graella` (`?nivell=` opcional) |
| Llegir | `/static/llegir/index.html?conte=drac-petit` | `#llegeix`, `#escolta`, `#frase`, `#obre-opcions`, `#lliure`, `#pronunciacio`, `#suport`, `#practica-escolta`, `#practica-grava` |
| Escriure | `/static/escriure/index.html` | `#text`, `#mou`, `#obre-eines`, `#video`, `#baixa`, `#so` |
| Jocs | `/static/jocs/index.html` | `[data-joc]` (`troba`, `pont`, `memory`, `completa`), `#repas` |
| Parlar | `/static/parlar/index.html` | `#cerca-conte`, `#conte`, `#parla`, `#escolta`, `#torna`, `#text`, `#envia` |
| Mestres | `/static/mestre/index.html` | `#nova-classe`, `#actualitza`, `#auto`, `#csv`, `#imprimeix`, `#tab-resum`, `#tab-tasques`, `#tab-alumnes`, `#tab-contes`, `#tab-classroom` |
| Famílies | `/static/familia/index.html` | `#alumne`, `#classe`, `#imprimeix` |
| Salut / Estat | `/api/salut`, `/api/estat` | `{"ok": true}` / models, accents i features actives |

Frases de la demo (idèntiques a la diapositiva 7): **«El drac vola per sobre del castell.»** · **«Hi havia un unicorn.»**
(Llegir: la primera pàgina de «El drac petit» tal com apareix a pantalla.) Límits a reconèixer si pregunten: veu
només en català central a la passarel·la, memòria RAM, alineació sobre transcripció (sense fonemes), lectura provada
en viu només amb veu de Matxa (`docs/estat.md` → *Known limits*).
