# Saltacontes

**Contes que es mouen amb la teva veu.** Una plataforma de contes en català on el que un infant llegeix en veu alta i
el que escriu fa moure la història. Pensada primer per a les aules d'acollida. Projecte de l'Equip 15 (MondongoTV) a
l'**AINA Hack 2026** (Repte 1: eines d'IA per a la creació de continguts en català).

## Què fa
- **Llegir:** l'infant llegeix una frase en veu alta; quan el sistema la reconeix, l'escena del conte s'anima.
- **Escriure:** l'infant escriu la seva història i la veu animada exactament com l'ha escrita: si el drac vola per
  sobre del castell, vola per sobre del castell.
- **Jocs i pistes:** preguntes de comprensió, repàs de paraules i, per a qui arriba sense català, pistes de traducció
  limitades i només després d'intentar-ho en català.
- **Mestres:** un informe per alumne amb paraules correctes per minut, comprensió, paraules consultades i on
  s'encalla.

## Com funciona
- **Escoltar la lectura:** Whisper d'Aina (`whisper-large-v3-ca`); el codi compara el que sent amb la frase esperada,
  amb tolerància per no frustrar.
- **Del text a l'escena:** ALIA d'Aina converteix cada frase en un guió (personatges, acció, lloc, emoció) sobre una
  biblioteca pròpia; el codi el valida i un motor 2D el representa. Sense model, un analitzador per regles.
- **Pistes:** SalamandraTA d'Aina tradueix a la llengua de l'infant.
- **Veu:** Matxa d'Aina llegeix els contes.
- Privacitat: l'infant és un sobrenom i un codi de classe; l'àudio no es desa; el progrés només viu a la memòria.

## Posar-ho en marxa
```bash
pip install -r requirements.txt
python scripts/serve.py          # http://127.0.0.1:8000 (models de prova, sense xarxa)
```
Amb els models d'Aina: `cp .env.example .env`, poseu-hi la clau a `HELMCODE_API_KEY`, `*_PROVIDER=aina`, i
comproveu-ho amb `python scripts/aina_check.py --live`. A Windows: doble clic a `iniciar.bat`.

Proves: `python -m pytest -q tests` (sempre amb models de prova).

## Ús d'IA (transparència)
_Vegeu `docs/entrega/ia-transparencia.md` i copieu-hi aquí la versió final._

## Llicències dels models
Els models d'Aina es criden per l'API de l'esdeveniment (no en redistribuïm els pesos). Llicències: Whisper
Apache 2.0; SalamandraTA i Matxa GPL-3.0 (Matxa, només ús no comercial segons les FAQ d'Aina); ALIA, Prelude i
CatDecide per confirmar. Els contes i els personatges són inventats per l'equip. Els noms catalans dels emojis (per dibuixar qualsevol cosa a Escriure) són d'Unicode CLDR
(llicència Unicode).
