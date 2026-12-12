"""Static checks for frontend Catalan lang, internal /static/ links, and HTML a11y labels."""

from html.parser import HTMLParser
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
FRONTEND = ROOT / "frontend"
AUDITED_DIRS = ("parlar", "jocs", "mestre", "familia", "galeria")


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.lang: str | None = None
        self.refs: list[tuple[str, str, str]] = []
        self.buttons: list[tuple[dict[str, str | None], str]] = []
        self.controls: list[tuple[str, dict[str, str | None], bool]] = []
        self.labels_for: set[str] = set()
        self._label_depth = 0
        self._cur_btn: dict[str, str | None] | None = None
        self._cur_btn_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        d = dict(attrs)
        if tag == "html":
            self.lang = d.get("lang")
        if tag in ("a", "link") and d.get("href"):
            self.refs.append((tag, "href", d["href"] or ""))
        if tag in ("script", "img", "source") and d.get("src"):
            self.refs.append((tag, "src", d["src"] or ""))
        if tag == "label":
            self._label_depth += 1
            if d.get("for"):
                self.labels_for.add(d["for"] or "")
        if tag == "button":
            self._cur_btn = d
            self._cur_btn_text = []
        if tag in ("input", "select", "textarea") and d.get("type") != "hidden":
            self.controls.append((tag, d, self._label_depth > 0))

    def handle_endtag(self, tag: str) -> None:
        if tag == "label" and self._label_depth > 0:
            self._label_depth -= 1
        if tag == "button" and self._cur_btn is not None:
            self.buttons.append((self._cur_btn, "".join(self._cur_btn_text).strip()))
            self._cur_btn = None

    def handle_data(self, data: str) -> None:
        if self._cur_btn is not None:
            self._cur_btn_text.append(data)


def _html_files() -> list[Path]:
    return sorted(FRONTEND.rglob("*.html"))


def test_html_pages_declare_catalan_lang() -> None:
    pages = _html_files()
    assert pages, "Expected HTML files under frontend/"
    bad = []
    for path in pages:
        parser = _PageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        if parser.lang != "ca":
            bad.append(f"{path.relative_to(ROOT)}: lang={parser.lang!r}")
    assert not bad, "HTML pages missing lang='ca':\n" + "\n".join(bad)


def test_internal_static_and_relative_links_resolve() -> None:
    broken: list[str] = []
    for path in _html_files():
        parser = _PageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        for tag, attr, val in parser.refs:
            clean = val.split("?")[0].split("#")[0]
            if not clean:
                continue
            if clean.startswith("/static/"):
                target = FRONTEND / clean.removeprefix("/static/")
                if not target.exists():
                    broken.append(f"{path.relative_to(ROOT)}: <{tag} {attr}={val!r}> -> missing {target}")
            elif not clean.startswith(("http://", "https://", "/", "mailto:", "javascript:", "data:")):
                target = (path.parent / clean).resolve()
                if not target.exists():
                    broken.append(f"{path.relative_to(ROOT)}: <{tag} {attr}={val!r}> -> missing {target}")

    static_ref = re.compile(r"""["'(](/static/[^"')\s`$]+)""")
    for path in sorted(FRONTEND.rglob("*")):
        if path.suffix not in (".js", ".css"):
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for match in static_ref.finditer(text):
            ref = match.group(1)
            clean = ref.split("?")[0].split("#")[0]
            if clean.endswith("/"):
                continue
            target = FRONTEND / clean.removeprefix("/static/")
            if not target.exists():
                broken.append(f"{path.relative_to(ROOT)}: {ref!r} -> missing {target}")

    assert not broken, "Broken internal /static/ or relative links:\n" + "\n".join(broken)


def test_html_buttons_and_controls_have_accessible_labels() -> None:
    issues: list[str] = []
    for path in _html_files():
        parser = _PageParser()
        parser.feed(path.read_text(encoding="utf-8"))
        rel = path.relative_to(ROOT)
        for attrs, text in parser.buttons:
            has_word = bool(re.search(r"[A-Za-zÀ-ÿ0-9]", text))
            has_label = bool(attrs.get("aria-label") or attrs.get("aria-labelledby") or attrs.get("title"))
            if not has_word and not has_label:
                issues.append(f"{rel}: icon-only <button {attrs}> without aria-label/title")
        for tag, attrs, inside_label in parser.controls:
            cid = attrs.get("id")
            has_label = (
                inside_label
                or bool(cid and cid in parser.labels_for)
                or bool(attrs.get("aria-label") or attrs.get("aria-labelledby"))
            )
            if not has_label:
                issues.append(f"{rel}: <{tag} {attrs}> missing accessible label")
    assert not issues, "HTML accessibility label issues:\n" + "\n".join(issues)


def test_audited_pages_js_imports_and_catalan_copy() -> None:
    import_pat = re.compile(r"""from\s+["']([^"']+)["']""")
    broken_imports: list[str] = []
    for folder in AUDITED_DIRS:
        for path in sorted((FRONTEND / folder).rglob("*.js")):
            text = path.read_text(encoding="utf-8")
            for match in import_pat.finditer(text):
                ref = match.group(1)
                if ref.startswith("/static/"):
                    target = FRONTEND / ref.removeprefix("/static/")
                else:
                    target = (path.parent / ref).resolve()
                if not target.exists():
                    broken_imports.append(f"{path.relative_to(ROOT)}: {ref!r}")
    assert not broken_imports, "Broken JS imports in audited folders:\n" + "\n".join(broken_imports)

    jocs_js = (FRONTEND / "jocs" / "jocs.js").read_text(encoding="utf-8")
    assert "prem Enter" not in jocs_js, "Use Catalan 'prem Intro' instead of English 'prem Enter'"

    mestre_js = (FRONTEND / "mestre" / "mestre.js").read_text(encoding="utf-8")
    assert 'b.setAttribute("aria-label", `Esborra el grup ${g}`)' in mestre_js
