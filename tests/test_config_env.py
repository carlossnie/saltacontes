"""`.env` is read by every way of starting the app outside Docker (#78); real env vars win; tests stay on mock."""
import os
import subprocess
import sys
from pathlib import Path

from app.core import config
from app.core.config import Settings, _parse_dotenv, load_dotenv

ROOT = Path(__file__).resolve().parents[1]


def test_dotenv_sets_providers(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("# comment\n\nLLM_PROVIDER=aina\nexport MT_PROVIDER='aina'\nHELMCODE_API_KEY=\"sk-x\"\n"
                   "TTS_PROVIDER=aina      # mock | local | aina\n", encoding="utf-8")
    for k in ("LLM_PROVIDER", "MT_PROVIDER", "HELMCODE_API_KEY", "TTS_PROVIDER", "AINA_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    assert set(load_dotenv(env)) == {"LLM_PROVIDER", "MT_PROVIDER", "HELMCODE_API_KEY", "TTS_PROVIDER"}
    s = Settings()
    assert (s.llm_provider, s.mt_provider, s.helmcode_api_key, s.tts_provider) == ("aina", "aina", "sk-x", "aina")
    for k in ("LLM_PROVIDER", "MT_PROVIDER", "HELMCODE_API_KEY", "TTS_PROVIDER"):
        monkeypatch.delenv(k)


def test_real_env_wins(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("LLM_PROVIDER=aina\n", encoding="utf-8")
    monkeypatch.setenv("LLM_PROVIDER", "mock")
    assert load_dotenv(env) == []
    assert Settings().llm_provider == "mock"


def test_utf16_and_bom(tmp_path, monkeypatch):
    """PowerShell 5 `echo X=1 > .env` writes UTF-16; Notepad may add a BOM."""
    monkeypatch.delenv("TTS_PROVIDER", raising=False)
    monkeypatch.delenv("ASR_PROVIDER", raising=False)
    (tmp_path / "a").write_bytes("TTS_PROVIDER=aina\r\n".encode("utf-16"))
    (tmp_path / "b").write_bytes("﻿ASR_PROVIDER=aina\r\n".encode("utf-8"))
    load_dotenv(tmp_path / "a")
    load_dotenv(tmp_path / "b")
    assert Settings().tts_provider == "aina" and Settings().asr_provider == "aina"
    monkeypatch.delenv("TTS_PROVIDER")
    monkeypatch.delenv("ASR_PROVIDER")


def test_parser_edge_cases():
    d = _parse_dotenv("A=\nB=x=y\nC = spaced \nD='# kept'\nnot a line\n1-BAD=x\nE=a#b\n")
    assert d == {"A": "", "B": "x=y", "C": "spaced", "D": "# kept", "E": "a#b"}


def test_missing_file_is_fine(tmp_path):
    assert load_dotenv(tmp_path / "nope") == []


def test_suite_ignores_repo_dotenv():
    assert os.environ.get("DOTENV") == "0"
    assert config.load_dotenv() == []


def test_aina_check_reads_env_file(tmp_path):
    """Offline aina_check.py shows the providers from .env without exporting anything (ENV_FILE points at it)."""
    env = tmp_path / ".env"
    env.write_text("LLM_PROVIDER=aina\nHELMCODE_API_KEY=sk-test\n", encoding="utf-8")
    clean = {k: v for k, v in os.environ.items()
             if not k.endswith("_PROVIDER") and k not in ("HELMCODE_API_KEY", "AINA_TOKEN", "DOTENV")}
    clean["ENV_FILE"] = str(env)
    p = subprocess.run([sys.executable, str(ROOT / "scripts" / "aina_check.py")], capture_output=True, text=True,
                       env=clean, timeout=60)
    assert "llm  provider=aina" in p.stdout, p.stdout + p.stderr
    assert "sk-test" not in p.stdout


def test_worktree_borrows_main_checkout_dotenv(tmp_path, monkeypatch):
    """Agents work in git worktrees: without their own `.env` they read the main checkout's (the key lives once)."""
    monkeypatch.delenv("ENV_FILE", raising=False)
    main, wt = tmp_path / "repo", tmp_path / "wt"
    gitdir = main / ".git" / "worktrees" / "wt"
    gitdir.mkdir(parents=True)
    (gitdir / "commondir").write_text("../..\n", encoding="utf-8")
    wt.mkdir()
    (wt / ".git").write_text(f"gitdir: {gitdir}\n", encoding="utf-8")
    assert config.dotenv_path(wt) == wt / ".env"  # nothing anywhere: the usual path
    (main / ".env").write_text("LLM_PROVIDER=aina\n", encoding="utf-8")
    assert config.dotenv_path(wt) == main / ".env"
    (wt / ".env").write_text("LLM_PROVIDER=mock\n", encoding="utf-8")
    assert config.dotenv_path(wt) == wt / ".env"  # its own `.env` wins
    assert config.dotenv_path(main) == main / ".env"  # not a worktree


def test_official_key_name_is_accepted(monkeypatch):
    for k in ("HELMCODE_API_KEY", "AINA_TOKEN"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setenv("AINA_API_KEY", "sk-test")
    assert Settings().helmcode_api_key == "sk-test"
