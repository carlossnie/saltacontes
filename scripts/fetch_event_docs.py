"""Download the official AinaHack 2026 / AINA Kit sources as plain text into docs/event/sources/.

  python scripts/fetch_event_docs.py            # refresh everything
  python scripts/fetch_event_docs.py --list     # show sources
  python scripts/fetch_event_docs.py --local    # extract text from the PDFs in COSAS-DE-AINA/

HTML pages are reduced to their text, PDFs go through `pdftotext` (poppler-utils), and markdown
or plain text is kept as is. Each file starts with its URL and retrieval date. Standard library only.
After refreshing, check `git diff docs/event/sources/` and update the digests in docs/event/ if facts changed.
"""
from __future__ import annotations

import datetime as dt
import html.parser
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "event" / "sources"

# name -> url. projecteaina.cat/ainahack is left out: its TLS chain fails verification.
SOURCES = {
    "eurecat-ainahack-2026-ca.txt": "https://eurecat.org/calendari/aina-hack-2026/",
    "bases-ainahack-2026-ca.txt": "https://storage.cdn.eurecat.org/PDF/AinaHack/Bases_AinaHack_2026.pdf",
    "reptes-ainahack-2026-ca.txt": "https://storage.cdn.eurecat.org/PDF/AinaHack/Reptes-i-recomanacions-AinaHack2026.pdf",
    "cidai-ainahack-ca.txt": "https://cidai.eu/ecosistemes/hackatons/ainahack/",
    "guia-models-ainahack-2026-ca.txt": "https://storage.cdn.eurecat.org/PDF/AinaHack/aina-hack-2026-guia-models.html",
    "helmcode-models-es.txt": "https://helmcode.com/es/docs/models",
    "aina-kit-full.md": "https://langtech-bsc.gitbook.io/aina-kit/llms-full.txt",
    "model-card-salamandraTA-7b-instruct.md": "https://huggingface.co/BSC-LT/salamandraTA-7b-instruct/raw/main/README.md",
    "model-card-whisper-large-v3-ca.md": "https://huggingface.co/BSC-LT/whisper-large-v3-ca-punctuated-3370h/raw/main/README.md",
    "model-card-matxa-tts-v2.md": "https://huggingface.co/BSC-LT/matxa-tts-v2-ca-central-graphemes/raw/main/README.md",
}
# Local files handed to the team (not online): their text is extracted with --local.
LOCAL_DIR = ROOT / "COSAS-DE-AINA"
LOCAL = {
    "workshop-participants-2026-12-03-ca.txt": "PPT_AinaHack_Workshop_Participants.pdf",
    "team-info-ca.txt": "AinaHack-Info-Equips-Equip15.pdf",
}
UA = "Mozilla/5.0 (compatible; event-docs-fetch)"


class _Text(html.parser.HTMLParser):
    SKIP = {"script", "style", "noscript", "svg", "nav", "footer", "header", "form"}
    BLOCK = {"p", "div", "li", "h1", "h2", "h3", "h4", "br", "tr", "section"}

    def __init__(self) -> None:
        super().__init__()
        self.depth = 0
        self.out: list[str] = []
        self.links: set[str] = set()

    def handle_starttag(self, tag, attrs):
        if tag in self.SKIP:
            self.depth += 1
        if self.depth:
            return
        if tag == "a":
            href = dict(attrs).get("href") or ""
            if href.startswith("http"):
                self.links.add(href)
        if tag in self.BLOCK:
            self.out.append("\n")
        if tag in ("h1", "h2", "h3", "h4"):
            self.out.append("#" * int(tag[1]) + " ")
        if tag == "li":
            self.out.append("- ")

    def handle_endtag(self, tag):
        if tag in self.SKIP and self.depth:
            self.depth -= 1

    def handle_data(self, data):
        if not self.depth:
            self.out.append(data)


def html_to_text(raw: str) -> str:
    p = _Text()
    p.feed(raw)
    text = re.sub(r"[ \t]+", " ", "".join(p.out))
    text = re.sub(r"\n[ \t]*(- )?[ \t]*(?=\n)", "\n", text)  # empty list items / lines
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n\n## Links\n" + "\n".join(sorted(p.links)) + "\n"


def fetch(url: str) -> tuple[bytes, str]:
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get_content_type()


def clean_markdown(text: str) -> str:
    """GitBook markdown embeds HTML card tables and images: flatten tables to `a | b` rows, drop images."""
    text = re.sub(r"<figure>.*?</figure>", "", text, flags=re.S)
    text = re.sub(r"<img[^>]*>", "", text)
    text = re.sub(r"</t[dh]>", " | ", text)
    text = re.sub(r"</tr>", "\n", text)
    text = re.sub(r'<a href="([^"]+)"[^>]*>(.*?)</a>', r"\2 (\1)", text, flags=re.S)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"\{%[^%]*%\}", "", text)  # gitbook template tags
    text = text.replace("&#x20;", " ").replace("&amp;", "&")
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n(\s*\|\s*)+\n", "\n", text)  # empty table rows
    return re.sub(r"\n{3,}", "\n\n", text)


def convert(data: bytes, ctype: str) -> str:
    if ctype == "application/pdf":
        if not shutil.which("pdftotext"):
            sys.exit("pdftotext not found (install poppler-utils).")
        with tempfile.TemporaryDirectory() as d:
            pdf = Path(d) / "in.pdf"
            pdf.write_bytes(data)
            return subprocess.run(["pdftotext", "-layout", str(pdf), "-"], check=True,
                                  capture_output=True, text=True).stdout
    text = data.decode("utf-8", errors="replace")
    return html_to_text(text) if ctype == "text/html" else clean_markdown(text)


def extract_local() -> None:
    for name, pdf in LOCAL.items():
        src = LOCAL_DIR / pdf
        if not src.exists():
            print(f"missing {src}")
            continue
        body = convert(src.read_bytes(), "application/pdf")
        (OUT / name).write_text(f"<!-- source: COSAS-DE-AINA/{pdf} (handed to the team) -->\n\n{body}", encoding="utf-8")
        print(f"ok {name} ({len(body) // 1024} KB)")


def main(argv: list[str]) -> None:
    if "--local" in argv:
        OUT.mkdir(parents=True, exist_ok=True)
        extract_local()
        return
    if "--list" in argv:
        for name, url in SOURCES.items():
            print(f"{name:34} {url}")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    for name, url in SOURCES.items():
        try:
            data, ctype = fetch(url)
        except Exception as e:  # keep the previous copy if a site is down
            print(f"FAILED {name}: {e}")
            continue
        body = convert(data, ctype).replace("\r\n", "\n")
        (OUT / name).write_text(f"<!-- source: {url} | retrieved: {today} -->\n\n{body}", encoding="utf-8")
        print(f"ok {name} ({len(body) // 1024} KB)")


if __name__ == "__main__":
    main(sys.argv[1:])
