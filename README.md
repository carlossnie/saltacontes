# [Nom del projecte]

_[Una frase: què fa, per a qui, en català.]_ Projecte de l'Equip 15 (MondongoTV) a l'**AINA Hack 2026**.

## Què fa
_[El flux de la demo en tres passos.]_

## Com funciona
- **Veu → text:** Whisper d'Aina (`whisper-large-v3-ca`).
- **Entendre i respondre:** ALIA o Prelude d'Aina, amb un camí per regles quan el model no respon.
- **Decidir:** CatDecide (sí/no, triar una opció) quan cal.
- **Text → veu:** Matxa d'Aina.
- El codi controla el flux i valida tot el que retorna el model.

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
CatDecide per confirmar.
