<div align="center">

<img src="docs/readme/saltacontes.svg" alt="Saltacontes" width="100%">

<h3>Una plataforma per aprendre a llegir i a escriure en català, feta amb els models del Projecte Aina.</h3>

<p>
<a href="#demo">Demo</a> ·
<a href="#posar-ho-en-marxa">Posar-ho en marxa</a> ·
<a href="#com-funciona">Com funciona</a> ·
<a href="#documentació">Documentació</a>
</p>

<p>
<a href="docs/event/challenges.md"><img src="https://img.shields.io/badge/AINA%20Hack%202026-Repte%201-e5452c" alt="AINA Hack 2026, Repte 1"></a>
<img src="https://img.shields.io/badge/Python-3.11+-3776AB?logo=python&logoColor=white" alt="Python 3.11+">
<img src="https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white" alt="FastAPI">
<img src="https://img.shields.io/badge/models-Projecte%20Aina-3c8f3a" alt="Models del Projecte Aina">
</p>

</div>

Saltacontes és una biblioteca de contes il·lustrats per aprendre a llegir i a escriure en català. Està pensada per a
infants de 3 a 12 anys i, en primer lloc, per a les aules d'acollida, on hi ha alumnes que acaben d'arribar i han
d'aprendre la llengua de pressa.

Quan l'infant llegeix una frase en veu alta, l'aplicació l'escolta i l'escena del conte s'anima. Quan escriu una
història, la veu dibuixada tal com l'ha escrita: si posa «el drac vola per sobre del castell», el drac vola per sobre
del castell. Si s'encalla amb una paraula, la pot tocar per sentir-la i veure-la traduïda a la seva llengua.

El projecte l'ha fet l'Equip 15 (MondongoTV) a l'[AINA Hack 2026](docs/event/README.md), dins del Repte 1: eines
d'IA per a la creació de continguts en català.

## Demo

<table>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/llegir.gif" alt="Lector: l'infant llegeix dues frases, les paraules es tornen verdes, l'escena s'anima i, en tocar «drac», apareix la traducció a l'ucraïnès">
      <p align="center"><b>Llegir.</b> Les paraules llegides es marquen en verd i la pàgina s'anima. Tocant «drac» surt la traducció a l'ucraïnès.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/escriure.gif" alt="Quadern: l'infant escriu «El drac vola per sobre del castell. La nena riu.» i l'escena es dibuixa">
      <p align="center"><b>Escriure.</b> «El drac vola per sobre del castell. La nena riu.» L'escena segueix el text frase a frase.</p>
    </td>
  </tr>
  <tr>
    <td width="50%" valign="top">
      <img src="docs/readme/inici.gif" alt="Entrada amb sobrenom i codi de classe i pantalla d'inici amb les portes Llegir i Escriure">
      <p align="center"><b>Entrada i inici.</b> Sobrenom i codi de classe, sense comptes. Després, dues portes.</p>
    </td>
    <td width="50%" valign="top">
      <img src="docs/readme/mestre.gif" alt="Espai del mestre: taula de la classe, tasques i fitxa d'un alumne amb l'evolució i les paraules on s'encalla">
      <p align="center"><b>Espai del mestre.</b> La taula de la classe, les tasques i la fitxa de cada alumne.</p>
    </td>
  </tr>
</table>

<sub>Gravat a l'aplicació actual amb els models de prova. Les dades de la classe són inventades.</sub>

## Funcionalitats

### Llegir

La biblioteca té 226 contes, amb un prestatge dels que ha assignat la mestra, filtres per edat, tema i durada, i un
cercador. Cada conte s'obre com un llibre: a l'esquerra hi ha l'escena i a la dreta el text amb el micròfon.

Mentre l'infant llegeix, la paraula on és queda ressaltada i les que ha dit bé passen a verd. Si se'n salta alguna,
l'aplicació li demana només aquella paraula, sense creus ni puntuacions. També pot escoltar la pàgina sencera amb la
veu de Matxa, llegir pel seu compte sense micròfon o practicar la pronunciació d'una paraula.

Qualsevol paraula es pot tocar en qualsevol moment per sentir-la i veure-la en la llengua de casa. N'hi ha onze:
castellà, anglès, francès, àrab, ucraïnès, romanès, rus, xinès, portuguès, urdú i amhàric.

### Escriure

Un quadern amb la mateixa forma de llibre. L'infant escriu i, quan prem el botó, l'escena dibuixa exactament el que
diu el text. El catàleg té 12 personatges, 11 llocs, 45 accions, 6 emocions i 7 relacions espacials («dins»,
«per sobre», «al costat»...). Els noms que no són al catàleg surten com un adhesiu o un dibuix senzill. Si l'infant
fa servir un verb que el motor encara no sap animar, la paraula queda subratllada i apareix un suggeriment amb verbs
que sí que coneix. Quan acaba, pot baixar la història com a vídeo o lliurar-la per Google Classroom.

### Parlar i jocs

A Parlar, l'infant explica el conte de paraula al protagonista, que li fa preguntes. Els jocs treballen 40 paraules
quotidianes: trobar-les a l'escena, aparellar-les amb la seva llengua, un memory amb veu i completar frases.

### Espai del mestre i famílies

L'espai del mestre no fa servir IA. Mostra una taula per classe amb la coincidència de lectura, les paraules per
minut i les pàgines llegides de cada alumne, i permet fer grups, assignar contes amb data de lliurament i seguir qui
els ha acabat. La fitxa de cada alumne inclou l'evolució, les paraules on s'encalla, els contes llegits i una
valoració NA/AS/AN/AE. Es pot exportar a CSV o imprimir. Les famílies tenen una vista de només lectura.

### Configuració i accessibilitat

Els ajustos es desen al navegador: perfil i roba del personatge, mode de lectura, veu i accent, llengua de casa,
mode fosc i cinc estils de dibuix (Món vectorial, Drac pintat, Conte dibuixat, Paper retallat i Ombres xineses).
Hi ha opcions de mida i espaiat de la lletra, contrast alt, regle de lectura, menys animacions i un mode senzill.
L'àrab i l'urdú es mostren de dreta a esquerra.

Hi ha també una [app per al mòbil](movil/AGENTS.md) per als més petits, que el mateix servidor publica a `/movil/`.

## Com funciona

```mermaid
flowchart LR
    V["Veu de l'infant"] --> W["Whisper<br/>veu → text"]
    W --> A["Alineació amb<br/>la frase esperada"]
    T["Text de l'infant"] --> L["ALIA<br/>text → guió d'escena"]
    L --> C["Validació contra<br/>el catàleg"]
    A --> E["Motor 2D<br/>al navegador"]
    C --> E
    P["Paraula tocada"] --> S["SalamandraTA<br/>traducció"]
    E --> M["Matxa<br/>veu en català"]
    classDef aina fill:#fde3c4,stroke:#e5452c,color:#3a2c25
    classDef codi fill:#e3f1d6,stroke:#3c8f3a,color:#3a2c25
    class W,L,S,M aina
    class A,C,E codi
```

<sub>En taronja, els models d'Aina. En verd, el nostre codi.</sub>

Els models omplen una peça concreta i el codi decideix què es fa amb el resultat. ALIA proposa un guió d'escena en
JSON, però és el codi qui el valida i descarta qualsevol personatge o acció que la frase no digui. Totes les crides
passen pel backend, i cada pas té una alternativa per regles per si el model no respon:

| Pas | Model (id a la passarel·la) | On s'usa | Si el model no respon |
| --- | --- | --- | --- |
| Escoltar la lectura | Whisper (`whisper-large-v3-ca`) | Llegir, Parlar | Escoltar el conte o llegir sense micròfon |
| Convertir text en escena | ALIA (`alia-40b`, o `prelude-9b`) | Escriure, Jocs, Parlar | Analitzador per regles sobre el catàleg |
| Traduir a la llengua de casa | SalamandraTA (`salamandra-ta-7b`) | Llegir, Jocs | Glossari fixat de cada conte |
| Llegir en veu alta | Matxa (`matxa-tts-ca`) | Llegir, Escriure, Jocs, Parlar | Text i ressaltat sense so |

Les escenes les dibuixa un motor 2D propi sobre una biblioteca d'elements fixada al repositori. No hi ha vídeo
generatiu, de manera que el resultat és ràpid i previsible.

**Límits.** La passarel·la de Whisper retorna només text, sense marques de temps ni confiança per paraula. Per això
l'aplicació compara paraules amb la frase esperada i no avalua la pronunciació. El progrés de la classe es guarda a la
memòria del servidor i es perd en reiniciar-lo, tret que s'activi la persistència opcional. L'estat detallat de cada
flux és a [`docs/estat.md`](docs/estat.md).

### Privadesa

Els infants entren amb un sobrenom i el codi de la classe, sense correu ni contrasenya. L'àudio es processa i es
descarta, mai es desa ni es registra. No hi ha analítiques ni peticions a tercers des del navegador, i la clau de
l'API d'Aina només és al backend.

## Posar-ho en marxa

Cal Python 3.11 o posterior i `ffmpeg`, que serveix per convertir l'àudio del navegador abans d'enviar-lo a Whisper.
Per defecte tot funciona amb models de prova, sense xarxa ni clau.

```bash
pip install -r requirements.txt
```

```bash
python scripts/serve.py
```

L'aplicació queda a http://127.0.0.1:8000. A Windows també es pot obrir amb `iniciar.bat`.

### Amb els models d'Aina

Copieu la configuració d'exemple:

```bash
cp .env.example .env
```

Al fitxer `.env`, poseu la clau a `HELMCODE_API_KEY` i canvieu els proveïdors `*_PROVIDER` a `aina`. Després
comproveu que els models responen:

```bash
python scripts/aina_check.py --live
```

Els detalls de la passarel·la són a [`docs/aina-models.md`](docs/aina-models.md).

### Proves

```bash
python -m pytest -q tests
```

```bash
node --test tests/*.test.mjs
```

Les proves fan servir els models de prova i no necessiten xarxa. Els scripts `scripts/check_*.py` recorren fluxos
sencers en un navegador real amb Playwright.

### Desplegament

Hi ha una imatge Docker amb Caddy i un perfil per publicar-la amb un túnel de Cloudflare. El mode públic afegeix un
codi d'accés, límits de peticions per IP i capçaleres de seguretat. Vegeu [`docs/desplegament.md`](docs/desplegament.md).

## Estructura del repositori

```text
backend/app/
  core/          models d'Aina, crides al LLM amb alternativa, seguretat, endpoints comuns
  domain/        escenes, catàleg, alineació, contes, progrés i informes
  features/      un flux per carpeta: llegir, escriure, jocs, parlar, mestre, familia, classroom, corpus
  data/          catàleg d'escenes, contes i vocabulari
  prompts/       instruccions per als models
frontend/        pàgines HTML, CSS i JS servides pel backend, sense pas de build
  comu/          API, motor 2D, estils de dibuix, so i components compartits
movil/           app per al mòbil (PWA), independent de frontend/
contracts/       format del guió d'escena, del catàleg i dels contes
docs/            documentació tècnica, decisions, normes de l'esdeveniment i lliurament
tests/           proves amb pytest i node --test
scripts/         servidor, comprovacions al navegador i eines de l'equip
video/           vídeos de la demo fets amb Remotion
```

Al backend, les importacions només van en un sentit: `features` pot usar `domain` i `core`, i `domain` pot usar
`core`. Cap flux importa un altre flux.

## Documentació

- [`docs/idea.md`](docs/idea.md): la idea, el flux de la demo i les regles del producte.
- [`docs/estat.md`](docs/estat.md): què funciona avui i amb quins límits.
- [`docs/API.md`](docs/API.md): el contracte HTTP del backend.
- [`contracts/escena.md`](contracts/escena.md): el format de les escenes, el catàleg i els contes.
- [`docs/aina-models.md`](docs/aina-models.md): com connectar els models reals.
- [`docs/guio-demo.md`](docs/guio-demo.md): el guió de la demo en directe.
- [`docs/README.md`](docs/README.md): l'índex de tota la documentació.

## Contribuir

La guia per treballar al codi és [`AGENTS.md`](AGENTS.md), i cada carpeta principal en té una de pròpia. Els canvis
van en una branca a part amb una *pull request* cap a `dev`, i abans d'obrir-la cal que passin les proves.

## Ús d'IA

Les eines d'IA per programar han ajudat a escriure el codi i la documentació, i l'equip n'ha revisat cada canvi.
Dins del producte només hi ha els models d'Aina, cridats des del backend. El detall és a
[`docs/entrega/ia-transparencia.md`](docs/entrega/ia-transparencia.md), i la fitxa de tancament a
[`docs/entrega/fitxa-tancament.md`](docs/entrega/fitxa-tancament.md).

## Llicències dels models i recursos

Els models d'Aina es criden per l'API de l'esdeveniment i no en redistribuïm els pesos. Whisper té llicència
Apache 2.0, i SalamandraTA i Matxa GPL-3.0 (Matxa només per a ús no comercial, segons les FAQ d'Aina). Les llicències
d'ALIA, Prelude i CatDecide estan per confirmar; CatDecide té el client preparat però no està actiu a la versió
entregada.

L'inventari de drets dels 226 contes i de les portades és a [`docs/entrega/atribucions.md`](docs/entrega/atribucions.md).
Els noms catalans dels emojis (`emoji_ca.json`) provenen d'Unicode CLDR (Unicode License v3). Les tipografies Andika,
Bagel Fat One, Lato i Playwrite ES tenen llicència OFL ([`frontend/comu/fonts/`](frontend/comu/fonts/)).

---

<p align="center">Equip 15 · MondongoTV · AINA Hack 2026, 11 i 12 de desembre</p>
