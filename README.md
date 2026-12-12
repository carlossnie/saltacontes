<div align="center">

<img src="docs/readme/saltacontes.svg" alt="Saltacontes: contes que es mouen amb la teva veu" width="100%">

### Una plataforma de contes en català on el que un infant **llegeix en veu alta** i el que **escriu** fa moure la història.

[![AINA Hack 2026](https://img.shields.io/badge/AINA%20Hack-2026-e5452c?style=for-the-badge)](docs/event/README.md)
[![Repte 1](https://img.shields.io/badge/Repte%201-continguts%20en%20catal%C3%A0-3c8f3a?style=for-the-badge)](docs/event/challenges.md)
[![Equip 15](https://img.shields.io/badge/Equip%2015-MondongoTV-3a2c25?style=for-the-badge)](#equip)

![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688?logo=fastapi&logoColor=white)
![JavaScript](https://img.shields.io/badge/HTML%20%2B%20JS-sense%20build-F7DF1E?logo=javascript&logoColor=black)
![Models d'Aina](https://img.shields.io/badge/IA-models%20d'Aina-f2a03d)
![Privacitat](https://img.shields.io/badge/%C3%A0udio-mai%20desat-6cc04f)

[Què fa](#-què-fa) · [Demo](#-demo) · [Com funciona](#-com-funciona) · [Posar-ho en marxa](#-posar-ho-en-marxa) ·
[Estructura](#-estructura-del-repositori) · [Documentació](#-documentació) · [Ús d'IA](#-ús-dia-transparència)

</div>

---

## 🐉 La idea en 30 segons

> *«El drac vola per sobre del castell.»* L'infant ho escriu… i el drac **vola per sobre del castell**.
> L'infant ho llegeix en veu alta… i l'escena **es posa en marxa**.

Molts infants que arriben nous a Catalunya han d'aprendre català de pressa per seguir les classes, i els mestres no
tenen temps d'escoltar cada infant llegir sovint. **Saltacontes** converteix cada frase llegida o escrita en una
conseqüència visible: l'animació és la **recompensa** per llegir, mai un substitut. Pensat primer per a les
**aules d'acollida** (infants de 3 a 12 anys), i després per a tot infantil i primària.

<table>
<tr>
<td align="center" width="25%">🎤<br><b>Llegir</b><br><sub>llegeixes en veu alta, el conte es mou</sub></td>
<td align="center" width="25%">✏️<br><b>Escriure</b><br><sub>escrius la història, la veus animada tal com l'has escrita</sub></td>
<td align="center" width="25%">🌍<br><b>Llengua de casa</b><br><sub>toca qualsevol paraula i te la diu en 11 llengües</sub></td>
<td align="center" width="25%">👩‍🏫<br><b>Mestres</b><br><sub>informe d'aula en directe, sense IA</sub></td>
</tr>
</table>

## 🎬 Demo

<table>
<tr>
<td width="50%" align="center"><b>🎤 Llegir</b><br><sub>les paraules llegides es tornen verdes i l'escena s'anima</sub><br><br>
<img src="docs/readme/llegir.gif" alt="Un infant llegeix «Hi havia una vegada un drac petit» i el conte s'anima" width="100%"></td>
<td width="50%" align="center"><b>✏️ Escriure</b><br><sub>«El drac vola per sobre del castell. Hi havia un unicorn.»</sub><br><br>
<img src="docs/readme/escriure.gif" alt="L'infant escriu una frase i el drac vola per sobre del castell" width="100%"></td>
</tr>
<tr>
<td width="50%" align="center"><b>🚪 Inici</b><br><sub>dues portes: Llegir i Escriure</sub><br><br>
<img src="docs/readme/inici.gif" alt="Pantalla d'inici amb les portes Llegir i Escriure" width="100%"></td>
<td width="50%" align="center"><b>📊 Mestres</b><br><sub>l'informe d'aula s'omple en directe</sub><br><br>
<img src="docs/readme/mestres.gif" alt="Informe de la mestra amb mètriques de lectura i escriptura" width="100%"></td>
</tr>
</table>

## ✨ Què fa

<details open>
<summary><b>🎤 Llegir</b> · biblioteca de 226 contes actius</summary>

- Prestatge **«De la mestra»**, filtres (edat, tema, durada, ja llegits), cerca i selector **«En veu alta»** /
  **«Al meu aire»**.
- Al llibre obert, l'infant llegeix en veu alta: halo blau immediat, guia provisional dins la paraula i **paraules
  confirmades en verd**, sense creus vermelles. L'escena 2D de la pàgina s'anima fidelment al que diu el text.
- **«Escolta el conte»** (la veu de Matxa llegeix la pàgina i ressalta cada paraula), **«Al meu aire, sense
  micròfon»** i una **«Pràctica de pronunciació»** opcional.
- **Pistes en la llengua de casa** tocant qualsevol paraula, en qualsevol moment i sense límit.
</details>

<details>
<summary><b>✏️ Escriure</b> · el quadern on la teva història cobra vida</summary>

- Quadern en llibre obert: l'infant inventa la seva història i la veu animada **exactament** com l'ha escrita
  («per sobre del castell» → per sobre del castell).
- Catàleg 2D propi (12 personatges, 11 llocs, 45 accions, 6 emocions, 7 relacions), adhesius emoji fora de línia,
  dibuixos SVG sota demanda, atributs, clima, narració en veu alta i sons.
- Una paraula desconeguda es diu amb amabilitat: *«Encara no sé dibuixar: unicorn»*.
- Des de **«He acabat»**: exportació local a vídeo o enllaç a Google Classroom.
</details>

<details>
<summary><b>🗣️ Parlar i 🎲 Jocs</b></summary>

- **Parlar**: conversa oral per reexplicar el conte al protagonista, que fa preguntes.
- **Jocs**: quatre jocs de vocabulari sobre 40 paraules quotidianes: «Troba-la a l'escena», «Pont de llengües»,
  «Memory parlant» i «Completa la frase».
</details>

<details>
<summary><b>👩‍🏫 Mestres i 👨‍👩‍👧 Famílies</b> · sense IA</summary>

- Informe d'aula en directe amb mètriques de lectura i escriptura, tasques amb data de lliurament seguides per
  infant, grups, assignació de contes i pestanya de Classroom.
- Exportació **CSV** i impressió/PDF; vista **només lectura** per a les famílies.
</details>

<details>
<summary><b>⚙️ Inici i Configuració</b></summary>

- Entrada amb **sobrenom i codi de classe** (sense comptes ni correus) i pantalla d'inici amb dues portes.
- Selector ràpid de llengua de casa a la capçalera (11 llengües, amb suport de dreta a esquerra per a l'àrab i
  l'urdú).
- Configuració desada només al navegador: perfil i armari del personatge, mode de lectura, veu i accent, idioma,
  **4 estils visuals** (*Drac pintat*, *Conte dibuixat*, *Paper retallat*, *Ombres xineses*; *Plastilina* a la
  galeria), mode fosc i accessibilitat (mida de lletra, contrast alt, regle de lectura, mode senzill…).
</details>

## 🧠 Com funciona

```mermaid
flowchart LR
    V["🎤 L'infant llegeix<br/>en veu alta"] --> W["Whisper d'Aina<br/>veu → text"]
    W --> A["Alineació tolerant<br/>amb la frase esperada<br/><i>(codi)</i>"]
    A --> E
    T["✏️ L'infant escriu<br/>una història"] --> L["ALIA d'Aina<br/>text → guió d'escena JSON"]
    L --> C["Validació i ancoratge<br/>al catàleg<br/><i>(codi)</i>"]
    C --> E["🎞️ Motor 2D propi<br/>al navegador"]
    P["👆 Toca una paraula"] --> S["SalamandraTA d'Aina<br/>pista en la llengua de casa"]
    E -.-> M["🔊 Matxa d'Aina<br/>veu en català"]
    classDef aina fill:#fde3c4,stroke:#e5452c,color:#3a2c25
    classDef codi fill:#e3f1d6,stroke:#3c8f3a,color:#3a2c25
    class W,L,S,M aina
    class A,C,E codi
```

**El codi mana el flux; el model omple una peça que el codi valida.** Si un model falla, sempre hi ha un camí per
regles: cap caiguda de xarxa deixa l'infant sense resposta.

| Pas | Model d'Aina | Fluxos | Si el model no respon |
| --- | --- | --- | --- |
| Escoltar la lectura i la conversa | **Whisper** · `whisper-large-v3-ca` | Llegir, Parlar | «Escolta el conte» o «Al meu aire, sense micròfon» |
| Del text a l'escena, respostes | **ALIA** · `alia-40b` / `prelude-9b` | Escriure, Jocs, Parlar | analitzador per regles sobre el catàleg |
| Pistes en la llengua de casa | **SalamandraTA** · `salamandra-ta-7b` | Llegir, Jocs | glossari fixat del conte |
| Veu en català | **Matxa** · `matxa-tts-ca` | Llegir, Escriure, Jocs, Parlar | text i ressaltat en silenci |

- **Escoltar:** Whisper transcriu i el codi fa l'alineació tolerant i una classificació conservadora per regles,
  sense puntuació acústica de fonemes (la passarel·la només retorna text; ho expliquem amb honestedat).
- **Del text a l'escena:** ALIA converteix històries en guions d'escenes JSON i dibuixa adhesius SVG senzills; el
  codi valida i ancora cada escena contra el catàleg i el motor 2D propi la representa al navegador.
- **Pistes:** SalamandraTA tradueix paraules sota demanda, amb el glossari integrat com a alternativa.
- **Veu:** Matxa llegeix paraules, pàgines, narracions i respostes (multiaccent opcional en local).

### Els nostres principis

| | |
| --- | --- |
| 🎯 **L'escena mostra exactament el que diu el text** | mai afegeix personatges, accions, llocs ni emocions que la frase no digui |
| 💛 **Amable amb l'infant** | sense creus vermelles, brunzits ni puntuacions; la tolerància no frustra |
| 🌍 **Ajuda en la llengua de casa, sempre** | qualsevol paraula, en qualsevol moment, sense penalització |
| 🔒 **Privacitat de menors** | sobrenom i codi de classe; el progrés viu només a la memòria del servidor; l'àudio no es desa mai |
| 🧩 **Motor 2D sobre la nostra biblioteca** | sense vídeo generatiu: ràpid, barat, coherent i segur |
| 📦 **Sense dependències en directe** | contes, catàleg i recursos fixats al repositori; només la passarel·la d'Aina |

## 🚀 Posar-ho en marxa

Cal **Python 3.11+** (i `ffmpeg` per convertir l'àudio del navegador per a Whisper). Tot funciona amb **models de
prova** (`mock`): sense GPU, sense xarxa i sense clau.

```bash
pip install -r requirements.txt
```

```bash
python scripts/serve.py
```

Obriu **http://127.0.0.1:8000** 🎉 · A Windows: doble clic a `iniciar.bat`.

<details>
<summary><b>Amb els models reals d'Aina</b></summary>

```bash
cp .env.example .env
```

Poseu-hi la clau a `HELMCODE_API_KEY` i els proveïdors `*_PROVIDER=aina` (la clau viu **només** al `.env` del
backend: mai a git, al navegador ni als registres). Comproveu que els models responen:

```bash
python scripts/aina_check.py --live
```

Detalls i particularitats de la passarel·la: [`docs/aina-models.md`](docs/aina-models.md).
</details>

<details>
<summary><b>Proves</b></summary>

```bash
python -m pytest -q tests
```

```bash
node --test tests/*.test.mjs
```

Totes les proves fan servir models de prova i no necessiten xarxa. Comprovació ràpida de la demo:
`python scripts/check_demo_smoke.py --http-only`. Els `scripts/check_*.py` proven fluxos concrets al navegador
(Chromium + Playwright).
</details>

<details>
<summary><b>Desplegament públic (Docker + Caddy o túnel)</b></summary>

```bash
docker compose --profile quicktunnel up -d --build
```

Mode públic amb codi d'accés, límit de peticions per IP i capçaleres de seguretat: [`docs/desplegament.md`](docs/desplegament.md).
</details>

<details>
<summary><b>📱 App per al mòbil</b></summary>

Una app web instal·lable (PWA) per a infants de 3 a 8 anys, servida pel mateix backend a
**http://127.0.0.1:8000/movil/** i independent de la web: [`movil/AGENTS.md`](movil/AGENTS.md).
</details>

## 🗂️ Estructura del repositori

```text
saltacontes/
├── backend/app/            FastAPI (les importacions només van cap a l'esquerra: core ← domain ← features)
│   ├── core/               peces genèriques: models d'Aina, ajudant LLM amb alternativa, seguretat, API comuna
│   ├── domain/             peces de Saltacontes: escenes, catàleg, alineació, contes, progrés, informes
│   ├── features/           un flux per carpeta: llegir · escriure · jocs · parlar · mestre · familia · classroom · corpus
│   ├── data/               catàleg d'escenes, contes, vocabulari (fixats al repositori)
│   └── prompts/            instruccions per als models d'Aina
├── frontend/               pàgines HTML/CSS/JS servides pel backend, sense build
│   ├── comu/               comú a totes: API, motor 2D d'escenes, estils visuals, so, sprites, CSS
│   └── llegir/ escriure/ jocs/ parlar/ mestre/ familia/ inici/ configuracio/ galeria/ …
├── movil/                  app per al mòbil (PWA a /movil/), independent de frontend/
├── contracts/escena.md     format del guió d'escena, del catàleg i dels contes (compartit back ↔ front)
├── docs/                   documentació tècnica, estat, decisions, esdeveniment i lliurament
├── tests/                  pytest + node --test, tot amb models de prova i sense xarxa
├── scripts/                servidor, comprovació d'Aina, comprovacions al navegador, cua d'agents
└── video/                  vídeos de la demo fets amb codi (Remotion)
```

## 📚 Documentació

| Vull… | Llegiu |
| --- | --- |
| Entendre la idea, el flux de la demo i les regles del producte | [`docs/idea.md`](docs/idea.md) |
| Saber què funciona avui i els seus límits | [`docs/estat.md`](docs/estat.md) |
| Cridar el backend | [`docs/API.md`](docs/API.md) |
| Conèixer el format de les escenes, el catàleg i els contes | [`contracts/escena.md`](contracts/escena.md) |
| Fer servir els models reals d'Aina | [`docs/aina-models.md`](docs/aina-models.md) |
| Presentar la demo en directe | [`docs/guio-demo.md`](docs/guio-demo.md) |
| Veure totes les guies | [`docs/README.md`](docs/README.md) |
| Contribuir al codi (guia per a persones i agents) | [`AGENTS.md`](AGENTS.md) |

## 🤖 Ús d'IA (transparència)

Vegeu [`docs/entrega/ia-transparencia.md`](docs/entrega/ia-transparencia.md) (i la fitxa de tancament a
[`docs/entrega/fitxa-tancament.md`](docs/entrega/fitxa-tancament.md)). Les eines d'ajuda a la programació han ajudat
a escriure el codi, però **dins del producte només hi treballen els models d'Aina**, sempre des del backend.

## ⚖️ Llicències dels models i recursos

Els models d'Aina es criden per l'API de l'esdeveniment (no en redistribuïm els pesos). Llicències: Whisper
Apache 2.0; SalamandraTA i Matxa GPL-3.0 (Matxa, només ús no comercial segons les FAQ d'Aina); ALIA, Prelude i
CatDecide (client preparat però no actiu a la versió entregada) per confirmar. L'inventari de drets dels 226 contes
actius i portades és a [`docs/entrega/atribucions.md`](docs/entrega/atribucions.md) i resumit a
[`docs/entrega/ia-transparencia.md`](docs/entrega/ia-transparencia.md). Els noms catalans dels emojis (`emoji_ca.json`)
provenen d'Unicode CLDR (Unicode License v3). Les tipografies Andika, Bagel Fat One i Lato són OFL
([`frontend/comu/fonts/`](frontend/comu/fonts/)).

## Equip

<div align="center">

**Equip 15 · MondongoTV** · AINA Hack 2026 (11 i 12 de desembre) · Repte 1: eines d'IA per a la creació de
continguts en català

<sub>Fet amb 💛 per als infants que aprenen a llegir i escriure en català.</sub>

</div>
