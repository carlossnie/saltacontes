"""Configuració de l'aplicació, llegida de variables d'entorn.

Cada peça de model (ASR, LLM, traducció i veu) té un proveïdor:
  - mock:  respostes simulades, per desenvolupar i fer proves sense models.
  - local: models d'Aina servits a la nostra màquina (p. ex. la Matxa de 4 accents).
  - aina:  la passarel·la oficial de l'AINA Hack (una clau, una URL).
Canviar de proveïdor és només canviar una variable d'entorn.
"""

from __future__ import annotations

import os
from typing import Optional
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]  # backend/app
DATA_DIR = BASE_DIR / "data"
PROMPTS_DIR = BASE_DIR / "prompts"
FRONTEND_DIR = BASE_DIR.parent.parent / "frontend"
# The phone app (movil/): its own pages, independent of frontend/ (it only shares the /api contract)
MOVIL_DIR = BASE_DIR.parent.parent / "movil"


ROOT_DIR = BASE_DIR.parent.parent
DOTENV_LOADED: list[str] = []  # keys taken from .env (never their values), for /api/estat-like checks


def _parse_dotenv(text: str) -> dict[str, str]:
    """Minimal `.env` parser with docker compose semantics: KEY=VALUE per line, `#` comments, optional
    `export `, quotes stripped, inline ` # comment` dropped from unquoted values."""
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[7:].lstrip()
        key, val = line.split("=", 1)
        key, val = key.strip(), val.strip()
        if not key.replace("_", "").isalnum():
            continue
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        else:
            val = val.split(" #", 1)[0].split("\t#", 1)[0].strip()
        out[key] = val
    return out


def _read_text_any(path: Path) -> str:
    raw = path.read_bytes()
    if raw[:2] in (b"\xff\xfe", b"\xfe\xff"):  # PowerShell 5 `>`/Out-File writes UTF-16
        return raw.decode("utf-16")
    return raw.decode("utf-8-sig", errors="replace")


def _main_checkout(root: Path) -> Optional[Path]:
    """In a git worktree (`.git` is a file), the folder of the main checkout; otherwise None."""
    try:
        dot_git = root / ".git"
        if not dot_git.is_file():
            return None
        gitdir = Path(dot_git.read_text(encoding="utf-8").split("gitdir:", 1)[1].strip())
        gitdir = gitdir if gitdir.is_absolute() else (root / gitdir)
        common = gitdir / (gitdir / "commondir").read_text(encoding="utf-8").strip()
        return common.resolve().parent
    except (OSError, IndexError, ValueError):
        return None


def dotenv_path(root: Path | None = None) -> Path:
    """$ENV_FILE, else `<root>/.env`; in a worktree without its own `.env`, the main checkout's (agents work in
    worktrees and the key lives once, in the person's main folder)."""
    if os.environ.get("ENV_FILE"):
        return Path(os.environ["ENV_FILE"])
    root = root or ROOT_DIR
    own = root / ".env"
    if not own.is_file():
        main = _main_checkout(root)
        if main is not None and (main / ".env").is_file():
            return main / ".env"
    return own


# Per-folder settings that a worktree must not take from the main checkout's `.env` (each worktree has its own port).
_PER_FOLDER = {"PORT"}


def load_dotenv(path: Path | str | None = None) -> list[str]:
    """Load `.env` (`dotenv_path()`, or `path`) into os.environ. Real environment variables always win, so Docker
    (`env_file:`) and CI behave as before. `DOTENV=0` turns it off (the test suite does). Returns the keys set."""
    borrowed = False
    if path is None:
        if os.environ.get("DOTENV", "1").strip().lower() in ("0", "false", "no"):
            return []
        path = dotenv_path()
        borrowed = not os.environ.get("ENV_FILE") and path != ROOT_DIR / ".env"
    path = Path(path)
    if not path.is_file():
        return []
    try:
        values = _parse_dotenv(_read_text_any(path))
    except OSError:
        return []
    if borrowed:
        values = {k: v for k, v in values.items() if k not in _PER_FOLDER}
    set_now = [k for k, v in values.items() if k not in os.environ]
    for k in set_now:
        os.environ[k] = values[k]
    DOTENV_LOADED.extend(k for k in set_now if k not in DOTENV_LOADED)
    return set_now


load_dotenv()


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip()


@dataclass(frozen=True)
class Settings:
    # Proveïdor de cada peça: mock | local | aina
    asr_provider: str = field(default_factory=lambda: _env("ASR_PROVIDER", "mock"))
    llm_provider: str = field(default_factory=lambda: _env("LLM_PROVIDER", "mock"))
    mt_provider: str = field(default_factory=lambda: _env("MT_PROVIDER", "mock"))
    tts_provider: str = field(default_factory=lambda: _env("TTS_PROVIDER", "mock"))

    # --- Local ---
    # Servidor compatible amb l'API d'OpenAI (llama.cpp server, Ollama, vLLM) que serveix Salamandra.
    local_llm_url: str = field(default_factory=lambda: _env("LOCAL_LLM_URL", "http://localhost:8080/v1"))
    local_llm_model: str = field(default_factory=lambda: _env("LOCAL_LLM_MODEL", "salamandra-7b-instruct"))
    # SalamandraTA servit també amb un servidor compatible amb OpenAI.
    local_mt_url: str = field(default_factory=lambda: _env("LOCAL_MT_URL", "http://localhost:8081/v1"))
    local_mt_model: str = field(default_factory=lambda: _env("LOCAL_MT_MODEL", "salamandraTA-2b-instruct"))
    # Matxa: servidor local que rep text i retorna WAV (contracte de projecte-aina/matxa-tts-cat-multiaccent).
    local_tts_url: str = field(default_factory=lambda: _env("LOCAL_TTS_URL", "http://localhost:8082/tts"))

    # --- Endpoints per model (antics; si s'indiquen tenen prioritat sobre la passarel·la) ---
    aina_token: str = field(default_factory=lambda: _env("AINA_TOKEN"))
    aina_asr_url: str = field(default_factory=lambda: _env("AINA_ASR_URL"))
    aina_llm_url: str = field(default_factory=lambda: _env("AINA_LLM_URL"))
    aina_llm_model: str = field(default_factory=lambda: _env("AINA_LLM_MODEL", "tgi"))
    aina_mt_url: str = field(default_factory=lambda: _env("AINA_MT_URL"))
    aina_mt_model: str = field(default_factory=lambda: _env("AINA_MT_MODEL", "tgi"))
    aina_tts_url: str = field(default_factory=lambda: _env("AINA_TTS_URL"))

    # --- Passarel·la oficial (HelmCode): una sola clau i una sola URL base per a tots els models ---
    # Per posar-la en marxa només cal HELMCODE_API_KEY i *_PROVIDER=aina. Si s'indica una AINA_*_URL, té prioritat.
    helmcode_api_key: str = field(default_factory=lambda: _env("HELMCODE_API_KEY") or _env("AINA_API_KEY") or _env("AINA_TOKEN"))
    helmcode_base_url: str = field(default_factory=lambda: _env("HELMCODE_BASE_URL", "https://hackathon-api.applied-intelligence.bsc.es/v1"))
    gateway_asr_model: str = field(default_factory=lambda: _env("GATEWAY_ASR_MODEL", "whisper-large-v3-ca"))
    gateway_llm_model: str = field(default_factory=lambda: _env("GATEWAY_LLM_MODEL", "alia-40b"))
    gateway_mt_model: str = field(default_factory=lambda: _env("GATEWAY_MT_MODEL", "salamandra-ta-7b"))
    gateway_tts_model: str = field(default_factory=lambda: _env("GATEWAY_TTS_MODEL", "matxa-tts-ca"))
    gateway_decide_model: str = field(default_factory=lambda: _env("GATEWAY_DECIDE_MODEL", "catdecide-1"))  # "" = off
    gateway_tts_voice: str = field(default_factory=lambda: _env("GATEWAY_TTS_VOICE", "0"))

    # Largest multipart upload accepted (MB); the security middleware enforces it.
    max_upload_mb: int = field(default_factory=lambda: int(_env("MAX_UPLOAD_MB", "50")))

    # --- Public deploy (docs/desplegament.md): all off/permissive by default so local dev is unchanged ---
    public: bool = field(default_factory=lambda: _env("PUBLIC", "0") in ("1", "true", "yes"))  # hides /docs, strict defaults
    access_code: str = field(default_factory=lambda: _env("ACCESS_CODE"))  # shared secret; empty = open
    trust_proxy: bool = field(default_factory=lambda: _env("TRUST_PROXY", "0") in ("1", "true", "yes"))
    cors_origins: tuple[str, ...] = field(
        default_factory=lambda: tuple(o.strip() for o in _env("CORS_ORIGINS").split(",") if o.strip())
    )
    rate_per_min: int = field(default_factory=lambda: int(_env("RATE_PER_MIN", "240" if _env("PUBLIC") in ("1", "true", "yes") else "0")))
    rate_heavy_per_min: int = field(default_factory=lambda: int(_env("RATE_HEAVY_PER_MIN", "12" if _env("PUBLIC") in ("1", "true", "yes") else "0")))

    # --- Google Classroom (#181) ---
    # mock (default: a fake teacher with two courses, no network) or google (OAuth web client of the school's own
    # Google Cloud project: the person pastes the client id/secret into .env; never in git or the browser).
    classroom_provider: str = field(default_factory=lambda: _env("CLASSROOM_PROVIDER", "mock"))
    google_client_id: str = field(default_factory=lambda: _env("GOOGLE_CLIENT_ID"))
    google_client_secret: str = field(default_factory=lambda: _env("GOOGLE_CLIENT_SECRET"))
    # Address the children and Google see (links in Classroom posts, OAuth redirect). Empty = the request's own origin.
    public_base_url: str = field(default_factory=lambda: _env("PUBLIC_BASE_URL").rstrip("/"))

    # --- Demo server (docs/classroom.md, docs/estat.md): all off by default ---
    # DEMO_SEED=1 fills the empty class DEMO with a sample class; PERSIST=1 keeps the teacher's data (classes, rosters,
    # groups, homework, Classroom links) in PERSIST_PATH across restarts; PERSIST_PROGRES=1 also keeps the children's
    # progress (nickname-level numbers, never audio or text). Tokens and sign-ins are never saved.
    demo_seed: bool = field(default_factory=lambda: _env("DEMO_SEED", "0") in ("1", "true", "yes"))
    persist: bool = field(default_factory=lambda: _env("PERSIST", "0") in ("1", "true", "yes"))
    persist_progres: bool = field(default_factory=lambda: _env("PERSIST_PROGRES", "0") in ("1", "true", "yes"))
    persist_path: str = field(default_factory=lambda: _env("PERSIST_PATH", "estat-demo.json"))

    # --- Altres ---
    request_timeout: float = field(default_factory=lambda: float(_env("REQUEST_TIMEOUT", "60")))
    default_accent: str = field(default_factory=lambda: _env("DEFAULT_ACCENT", "central"))
    # Parallel LLM samples per child-facing call, voted in core.consens (1 = one sample, as before).
    llm_consens: int = field(default_factory=lambda: int(_env("LLM_CONSENS", "3") or 3))

    # Page served at / (path under frontend/). Empty = the first mounted feature with a PAGE, else inici/index.html.
    home_page: str = field(default_factory=lambda: _env("HOME_PAGE"))

    # Features (product ideas) mounted by main.py: folder names in app/features/, comma-separated.
    # The first one with a PAGE is served at / when HOME_PAGE is empty or missing.
    features: tuple[str, ...] = field(
        default_factory=lambda: tuple(f.strip() for f in _env("FEATURES", "llegir,escriure,jocs,mestre,parlar,familia,corpus,classroom").split(",") if f.strip())
    )


def get_settings() -> Settings:
    return Settings()
