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
| ☐ | Arrencar el servidor (memòria neta: un reinici buida l'informe de mestres; afegeix `DEMO_SEED=1` si vols la classe `DEMO` precarregada amb 8 alumnes i tasques) | `python scripts/serve.py` | Imprimeix `http://127.0.0.1:<port>`; `GET /api/salut` → `{"ok": true}` |
| ☐ | Perfil de navegador net (finestra privada o perfil nou, sense extensions, sense `localStorage` vell) | Chrome/Edge → finestra d'incògnit (o `/?sessio=0` / menú d'avatar → **Surt**) | Obrir `/` redirigeix a **Benvinguda** (`/static/benvinguda/index.html`) amb el camp `Codi de la classe` buit |
| ☐ | Micròfon | Permet el micròfon per a `127.0.0.1`; prova a `/static/llegir/index.html?conte=drac-petit` amb **Llegeix en veu alta** | Apareix el halo blau i la barra guia a la paraula en parlar |
| ☐ | So | Volum de l'ordinador alt; prova **Escolta el conte** | Se sent la veu de Matxa |
| ☐ | Pestanyes preparades (en aquest ordre) | `/`, `/static/llegir/biblioteca.html`, `/static/llegir/index.html?conte=drac-petit`, `/static/escriure/index.html`, `/static/jocs/index.html`, `/static/parlar/index.html`, `/static/mestre/index.html?classe=DEMO`, `/static/familia/index.html` | Totes carreguen (Jocs, Parlar, Mestres i Famílies són més ràpids en pestanya pròpia, ja que `/` mostra només les dues portes infantils) |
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
1. A la **Biblioteca** (`/static/llegir/biblioteca.html`): ensenya breument el carrusel de quadres (`#sala`) amb els xips ràpids (`#coleccions`, incloent-hi **✨ Per a tu** amb els contes de la mestra), el selector de mode a la capçalera (**🎤 En veu alta** / **📖 Al meu aire** — deixa **🎤 En veu alta** actiu) i, a sota amb **Mira tots els contes** (`#obre-tots`), els **222 contes actius** amb **Cerca un conte** (`#obre-cerca` / `#q`) i **Filtres** (`#obre-filtres` → `Quins contes vols veure?`: `Nivell`, `De què va?`, `Quant dura?`, `Ordena`). Obre «El drac petit» (drecera: `/static/llegir/index.html?conte=drac-petit`).
2. La **portada** s'obre sola (o tocant-la) a la pàgina 1 (escenari a la pàgina esquerra, text a la dreta).
3. Prem el botó rodó del micròfon **Llegeix en veu alta** (`#llegeix`: `Toca o prem Espai` / `Toca i llegeix`, o prem `Espai`; passa a `T'escolto. Toca per acabar`, no cal mantenir-lo premut).
   Llegeix en veu alta la primera pàgina frase a frase tal com surt a pantalla (`#frase`): *«Hi havia una vegada un drac petit que vivia al bosc. El drac estava trist perquè no tenia amics.»*
4. Assenyala: **halo blau** immediat (VAD local ≤ 40 ms) i barra guia provisional sota la paraula mentre parles → **paraules en verd** quan Whisper confirma (~1,5–2,5 s). Toca per acabar (o `Espai`) després de cada frase; en completar la pàgina, l'escena es mou a la pàgina esquerra (el drac petit al bosc) i la **cantonada inferior dreta** del llibre es desbloqueja.
   - *Si falta alguna paraula:* les ja llegides queden en **verd** i les pendents es marquen en **vermell** (`Digues només: «…».` o `Digues només les paraules vermelles.`). Prem el micròfon (o `Espai`) i digues només les paraules vermelles (al 4t intent o després de 2 fallades seguides d'ASR la pàgina avança igualment perquè l'infant no quedi mai encallat).
5. **Toca una paraula** (p. ex. *trist*) en qualsevol moment → pista en ucraïnès (`trist → сумний`, SalamandraTA; il·limitades i sense haver d'intentar llegir abans).
6. Prem el botó d'altaveu **Escolta el conte** (`#escolta`: Matxa llegeix la pàgina i il·lumina cada paraula).
7. Passa pàgina tocant la **cantonada inferior dreta** del llibre (`Pàgina següent`, o `→` / lliscant; la **cantonada inferior esquerra** torna a `Pàgina anterior`). Si la pàgina encara no està llegida, la cantonada inferior dreta surt tènue i bloquejada: tocar-la la fa tremolar i recorda `Primer llegeix la pàgina en veu alta 🎤` (o `Primer digues les paraules vermelles 🎤`).
8. *Només si hi ha temps:* obre **Opcions de lectura** (`#obre-opcions`, icona de reguladors a la **cantonada superior dreta** del llibre obert) per ensenyar **Al meu aire, sense micròfon** (`#lliure`) o marcar **Pràctica de pronunciació** (`#pronunciacio`, desactivada per defecte: repàs d'una paraula amb **Escolta la paraula** + **Mantén i repeteix**; digues: «no puntua fonemes ni fa diagnòstic»).

**Pla B (soroll del recinte / micròfon / cantonada bloquejada — flux pensat per a veu):**
- Soroll, el micròfon no recull o Whisper falla i la **cantonada inferior dreta continua bloquejada**: obre **Opcions de lectura** (cantonada superior dreta del llibre, `#obre-opcions`) i marca **Al meu aire, sense micròfon** (`#lliure`) — la cantonada inferior dreta es desbloqueja a l'instant i l'escena s'anima —, o prem **Escolta el conte** (`#escolta`) mentre narres tu la lectura. Si cal mostrar el seguiment en directe amb veu, canvia a **`video/out/demo.mp4`** (o **`video/out/pla-b.mp4`**). En mode **`mock`** (`*_PROVIDER=mock`), el micròfon simulat confirma la frase 1 de *El drac petit*, però la frase 2 deixa paraules en vermell i la cantonada bloquejada: activa **Al meu aire, sense micròfon** per passar pàgina.
- Queden paraules en vermell i no vols repetir en directe: explica que l'app demana només les paraules pendents (mai bloqueja definitivament: al 4t intent avança sola) i activa **Al meu aire, sense micròfon** a **Opcions de lectura** per continuar.
- Pista en ucraïnès no arriba (passarel·la caiguda): el **glossari** local respon igualment (`trist → сумний`); digues que hi ha alternativa per regles.
- «Escolta el conte» sense veu: les paraules s'il·luminen en silenci (~0,5 s per paraula); és el comportament previst.

### Pas 3 — Escriure (3:40–4:10)
1. Clica el logo `Saltacontes` a la capçalera → **Inici** (`/`) → entra per la porta **Escriure** (`/static/escriure/index.html`).
2. Escriu al quadern de la pàgina dreta (`La teva història, pàgina 1`): **`El drac vola per sobre del castell.`** (el punt i l'espai, una pausa de 0,8 s, `Enter`, `Ctrl`/`Cmd+Enter` o el botó **Fes-ho moure** `#mou` animen la frase) → el drac vola pel damunt del castell a la pàgina esquerra, narrat per Matxa amb efectes sonors.
3. Escriu: **`Hi havia un unicorn.`** → apareix l'adhesiu 🦄 (no cal que el catàleg el conegui).
4. *Si hi ha temps:* obre **He acabat** (`#obre-eines`, botó amb estrella a la **cantonada superior dreta** del llibre obert) → **Fes-ne un vídeo** (`#video`: narració + sons; el vídeo queda al navegador, **Baixa el vídeo** `#baixa`) i **Veu i sons** (`#so`: silencia veu i efectes). Les **cantonades inferiors** del llibre (`Pàgina anterior` a baix a l'esquerra / `Pàgina següent` a baix a la dreta, o `←`/`→`) permeten continuar el conte en una pàgina nova un cop hi ha una frase animada (en una pàgina buida, tocar la cantonada inferior dreta bloquejada avisa: *«Escriu una frase i fes-la moure: després tindràs una pàgina nova.»*).

**Pla B:**
- Sense gateway (ALIA caiguda): el mateix flux funciona **per regles** sobre el catàleg i els adhesius CLDR; les dues frases de dalt s'animen igualment.
- Matxa/veu caiguda: la narració queda muda i l'escena s'anima igualment; pots obrir **He acabat** (cantonada superior dreta) i desactivar **Veu i sons**.
- Una paraula fora del catàleg surt subratllada en ambre (`Encara no entenc …` amb xips suggerits `salta`, `vola`, `corre`, `balla`): torna a les dues frases de dalt (no improvisis amb el jurat).
- No s'anima res: ensenya `video/out/demo.mp4` a partir del fragment d'Escriure (~66 s) o `video/out/pla-b.mp4`.

### Pas 4 — Jocs i Parlar (4:10–4:20, opcional i breu)
*(Usa les pestanyes preparades: `/` mostra només les dues portes infantils.)*
- **Jocs** (`/static/jocs/index.html`): quatre jocs de vocabulari (**Troba-la a l'escena**, **Pont de llengües**, **Memory parlant**, **Completa la frase**) i a baix **Paraules per repassar** (recull les paraules consultades o encallades a Llegir). El més vistós és **Troba-la a l'escena** (Matxa diu una paraula i la toquem al dibuix). Pla B: **Pont de llengües** (funciona sense TTS ni SalamandraTA) o saltar-ho si falta temps.
- **Parlar** (`/static/parlar/index.html`): cerca o tria «El drac petit» i reexplica'l amb **🎙 Parla · Espai o un toc**; ALIA respon en personatge i Matxa ho llegeix (**🔊 Escolta**). Pla B: desplegable **⌨️ Sense micròfon** → camp «Escriu-ho aquí» → **Envia**, o saltar-ho si falta temps.

### Pas 5 — Mestres i Famílies (4:20–4:40)
1. **Mestres** (sense autenticació externa de Google/Classroom): obre la pestanya `/static/mestre/index.html?classe=DEMO` (o `/static/mestre/index.html`, que carrega `DEMO` automàticament després del pas 1; també s'hi arriba des d'**Entrar** → peu `Mestres` o `Entra com a docent` amb qualsevol usuari i contrasenya de demostració).
2. Mostra la **pantalla única** de la classe `DEMO` (si cal canviar de classe o crear-ne una, desplega el selector superior `#tria-classe` → **+ Nova classe**):
   - **Taula d'alumnes** (`#informe`) i resum superior (`#resum`): coincidència amb el text, paraules/min, pàgines llegides i última lectura; cerca (`#cerca`), filtre per grup (`#filtre-grup`), **+ Afegeix alumnes** (`#mostra-afegeix`), **Baixa CSV** (`#csv`) i **Imprimeix** (`#imprimeix`).
   - **Fitxa lateral** (`#p-fitxa`): clica la fila de *Nur* (o d'un alumne si el servidor té `DEMO_SEED=1`) per ensenyar l'evolució, les **Paraules on s'encalla**, els **Contes llegits** i la **Valoració** (`Imprimeix la fitxa`).
   - **Columna de Tasques** (a la dreta): tasques actives i botó **+ Nova tasca** (`#nova-tasca`, permet assignar un conte en mode `En veu alta` o `Al seu aire` sense Classroom).
   - **Refresc i opcions**: si el que acabes de fer amb *Nur* no ha sortit encara, prem la roda de **Configuració** (`#obre-ajustos`, a dalt a la dreta) → **Dades** → **Actualitza ara** (`#actualitza`) o marca **En directe** (`#auto`, refresc cada 20 s). Al mateix diàleg hi ha el `Curs` (amb barem orientatiu), `Accessibilitat` i l'apartat opcional de `Google Classroom` (no cal connectar-lo ni obrir-lo durant la demo).
3. **Famílies** (`/static/familia/index.html`, o des del peu `Famílies` d'**Entrar**): **Nom** `Nur` + **Codi de classe** `DEMO` → **Mira l'informe** (només lectura, **Imprimeix o desa en PDF**).
4. Tanca amb la diapositiva 8.

**Pla B:** Mestres i Famílies no fan servir IA ni requereixen Classroom (només estat en RAM del servidor, o dades precarregades amb `DEMO_SEED=1`), així que funcionen fins i tot amb la passarel·la caiguda. Si l'informe de `DEMO` és buit perquè el servidor s'ha reiniciat sense `DEMO_SEED=1`, llegeix una frase al pas 2 (o en mode `mock`) i obre **Configuració** (`#obre-ajustos`) → **Actualitza ara** (`#actualitza`); si no hi ha temps, mostra l'última escena de `video/out/demo.mp4` (~86 s, informe de mestres) o `video/out/pla-b.mp4`.

## 3. Plans B globals

| Fallada | Què fer | Què dir |
| --- | --- | --- |
| **Soroll / micròfon** | Pas 2: si la cantonada inferior dreta queda bloquejada, obre **Opcions de lectura** (cantonada superior dreta, `#obre-opcions`) → marca **Al meu aire, sense micròfon** (`#lliure`) per passar pàgina i animar l'escena, o prem **Escolta el conte** (`#escolta`); si cal ensenyar el seguiment amb veu, reprodueix `video/out/demo.mp4` / `video/out/pla-b.mp4` o passa a mode `mock` | «El micròfon no ajuda amb tant de soroll; passo al mode al meu aire / escolta o us ensenyo la gravació de suport.» |
| **Passarel·la AINA caiguda o lenta** | Segueix: l'app respon amb **alternativa per regles** (catàleg + glossari local per a les pistes; Escriure per regles; Mestres/Famílies sense IA). No esperis més de ~5 s per cap resposta | «Cada crida a un model té alternativa per regles: l'infant mai es queda penjat.» |
| **Wi-Fi caigut** | 1) prova el punt d'accés del mòbil; 2) si no, reprodueix `video/out/demo.mp4` (subtítols en català, sense àudio per narrar en directe) o `video/out/pla-b.mp4` (amb veu de Matxa); 3) si cal demostrar l'app interactivament, `python scripts/serve.py` amb `*_PROVIDER=mock` (és el valor per defecte sense `.env`): tot funciona sense xarxa, **indicant-ho transparentment** | «Sense xarxa, això va amb models simulats; les latències reals les vam mesurar ahir amb Aina.» |
| **Servidor caigut** | Torna a executar `python scripts/serve.py` (o amb `DEMO_SEED=1` per recuperar una classe `DEMO` plena); el perfil és al navegador, però **l'informe de mestres en RAM es perd** | — |
| **Fora de temps** | Salta Pas 4 i els extres (**Configuració**, **Opcions de lectura** / **Pràctica de pronunciació**, **He acabat → Fes-ne un vídeo**) | — |

## 4. Referència ràpida (verificada al repositori)

| Pàgina | URL | Elements clau (id / selector) |
| --- | --- | --- |
| Benvinguda | `/static/benvinguda/index.html` | `#llengua`, `#classe` (botó «Comença», enllaç «Entra») |
| Entrar | `/static/entrar/index.html` | `#alumne`, `#classe`, `#boto-entra`, `#a-docent` |
| Inici | `/` | `#porta-llegir`, `#porta-escriure` (capçalera: selector de llengua i menú d'avatar) |
| Configuració | `/static/configuracio/index.html` | `#cerca`, `#perfil`, `#lectura`, `#so`, `#idioma`, `#aparenca`, `#accessibilitat`, `#privacitat`, `#ajuda`, `#sobre` |
| Biblioteca | `/static/llegir/biblioteca.html` | `#coleccions`, `#sala`, `#obre-tots`, `#obre-filtres`, `#obre-cerca` / `#q`, `#graella` (`?nivell=` opcional) |
| Llegir | `/static/llegir/index.html?conte=drac-petit` | `#llegeix`, `#escolta`, `#frase`, `.passa.cantonada` (cantonades inferiors), `#obre-opcions` (cantonada superior dreta), `#lliure`, `#pronunciacio`, `#practica-escolta`, `#practica-grava` |
| Escriure | `/static/escriure/index.html` | `#text`, `#mou`, `.passa.cantonada` (cantonades inferiors), `#obre-eines` (cantonada superior dreta, «He acabat»), `#video`, `#baixa`, `#so` |
| Jocs | `/static/jocs/index.html` | `[data-joc]` (`troba`, `pont`, `memory`, `completa`), `#repas` |
| Parlar | `/static/parlar/index.html` | `#cerca-conte`, `#conte`, `#parla`, `#escolta`, `#torna`, `#text`, `#envia` |
| Mestres | `/static/mestre/index.html?classe=DEMO` | `#tria-classe`, `#nova-classe`, `#copia-codi`, `#obre-ajustos` (`#auto`, `#actualitza`, `#curs`, `#cr-api`), `#cerca`, `#filtre-grup`, `#mostra-afegeix`, `#csv`, `#imprimeix`, `#informe`, `#p-fitxa`, `#nova-tasca` |
| Famílies | `/static/familia/index.html` | `#alumne`, `#classe`, `#imprimeix` |
| Salut / Estat | `/api/salut`, `/api/estat` | `{"ok": true}` / models, accents i features actives |

Frases de la demo (idèntiques a la diapositiva 7): **«El drac vola per sobre del castell.»** · **«Hi havia un unicorn.»**
(Llegir: la primera pàgina de «El drac petit» tal com apareix a pantalla.) Límits a reconèixer si pregunten: veu
només en català central a la passarel·la, memòria RAM, alineació sobre transcripció (sense fonemes), lectura provada
en viu només amb veu de Matxa (`docs/estat.md` → *Known limits*).
