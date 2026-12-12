# Saltacontes

**Contes que es mouen amb la teva veu.** Una plataforma de contes en català on el que un infant llegeix en veu alta i
el que escriu fa moure la història. Pensada primer per a les aules d'acollida. Projecte de l'Equip 15 (MondongoTV) a
l'**AINA Hack 2026** (Repte 1: eines d'IA per a la creació de continguts en català).

## Què fa
- **Inici i Configuració:** entrada amb sobrenom i codi de classe, pantalla d'inici amb dues portes (**Llegir** i **Escriure**), selector ràpid de llengua de casa a la capçalera i pàgina de **Configuració** local al navegador (perfil, mode de lectura, veu i accent, idioma, 4 estils visuals —*Drac pintat*, *Conte dibuixat*, *Paper retallat* i *Ombres xineses*; *Plastilina* a la galeria—, mode fosc i accessibilitat).
- **Llegir (biblioteca de 226 contes actius):** prestatge «De la mestra», filtres, cerca i selector «En veu alta» / «Al meu aire». Al llibre obert, l'infant llegeix en veu alta (halo blau immediat, guia provisional dins la paraula i paraules confirmades en verd sense creus vermelles) i l'escena 2D s'anima fidelment; inclou «Escolta el conte», «Opcions de lectura» («Al meu aire, sense micròfon», «Ajuda per avançar» i «Pràctica de pronunciació» opcional), alternativa escrita «Sense micròfon» i pistes en la llengua materna en tocar qualsevol paraula.
- **Escriure:** quadern en llibre obert on l'infant inventa la seva història i la veu animada exactament com l'ha escrita (catàleg 2D, adhesius emoji fora de línia, dibuixos SVG sota demanda, atributs, clima, narració en veu alta, sons i exportació local a vídeo o enllaç a Classroom des de «He acabat»).
- **Parlar i Jocs:** conversa oral per reexplicar el conte al protagonista (**Parlar**) i quatre jocs de vocabulari sobre 40 paraules quotidianes (**Jocs**: «Troba-la a l'escena», «Pont de llengües», «Memory parlant» i «Completa la frase»).
- **Mestres i Famílies (sense IA):** informe d'aula en directe amb mètriques de lectura i escriptura, tasques amb data de lliurament seguides per infant, grups, assignació de contes, pestanya de Classroom, exportació **CSV** i impressió/PDF, més una vista només lectura per a famílies.

## Com funciona
- **Escoltar la lectura i la conversa:** Whisper d'Aina (`whisper-large-v3-ca`) transcriu la lectura en veu alta (`Llegir`) i les respostes orals (`Parlar`); el codi fa l'alineació tolerant i la classificació conservadora per regles, sense puntuació acústica de fonemes.
- **Del text a l'escena i respostes:** ALIA d'Aina (`alia-40b` / `prelude-9b`) converteix històries en guions d'escenes JSON i dibuixa adhesius SVG senzills (`Escriure`), anima «Completa la frase» (`Jocs`) i respon al personatge (`Parlar`). El codi valida i ancora cada escena contra el catàleg i un motor 2D propi la representa al navegador; sense model, aplica una alternativa per regles.
- **Pistes en llengua materna:** SalamandraTA d'Aina (`salamandra-ta-7b`) tradueix paraules sota demanda (`Llegir`) i vocabulari no fixat (`Jocs`), amb glossari integrat com a alternativa.
- **Veu en català:** Matxa d'Aina (`matxa-tts-ca`) llegeix paraules, pàgines, narracions i respostes (`Llegir`, `Escriure`, `Jocs`, `Parlar`; multiaccent opcional en local).
- **Privacitat de menors:** sobrenom i codi de classe sense comptes ni correus; l'àudio no es desa mai; el progrés viu només a la memòria del servidor i els ajustos de Configuració al `localStorage` del navegador.

## Posar-ho en marxa
```bash
pip install -r requirements.txt
python scripts/serve.py          # http://127.0.0.1:8000 (models de prova, sense xarxa)
```
Amb els models d'Aina: `cp .env.example .env`, poseu-hi la clau a `HELMCODE_API_KEY`, `*_PROVIDER=aina`, i
comproveu-ho amb `python scripts/aina_check.py --live`. A Windows: doble clic a `iniciar.bat`.

Proves: `python -m pytest -q tests` (sempre amb models de prova).

## Ús d'IA (transparència)
_Vegeu [`docs/entrega/ia-transparencia.md`](docs/entrega/ia-transparencia.md) (i la fitxa de tancament a [`docs/entrega/fitxa-tancament.md`](docs/entrega/fitxa-tancament.md)) i copieu-hi aquí la versió final un cop confirmats els `TODO-humà`._

## Llicències dels models i recursos
Els models d'Aina es criden per l'API de l'esdeveniment (no en redistribuïm els pesos). Llicències: Whisper
Apache 2.0; SalamandraTA i Matxa GPL-3.0 (Matxa, només ús no comercial segons les FAQ d'Aina); ALIA, Prelude i
CatDecide (client preparat però no actiu a la versió entregada) per confirmar. L'inventari de drets dels 226 contes
actius i portades és a [`docs/entrega/atribucions.md`](docs/entrega/atribucions.md) i resumit a
[`docs/entrega/ia-transparencia.md`](docs/entrega/ia-transparencia.md). Els noms catalans dels emojis (`emoji_ca.json`)
provenen d'Unicode CLDR (Unicode License v3).
