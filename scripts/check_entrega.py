"""Offline pre-submission check for the Equip 15 jury handoff files (#129).

Inspects the six populated Equip 15 handoff files in ``docs/entrega/``:
- ``Fitxa_tancament_Equip15.pptx`` (#96)
- ``Presentacio_Equip_15.pptx`` (#97)
- ``fitxa-tancament.md``
- ``diapositives.md``
- ``ia-transparencia.md``
- ``email-organitzacio.md``

Blank templates under ``docs/entrega/plantilles/`` and the separate rights
inventory ``docs/entrega/atribucions.md`` (#118) are intentionally excluded.

Reports missing files and unresolved ``TODO-humà`` markers by file and slide
(including speaker notes and markers split across PowerPoint text runs) or
line number. Exits with code 0 when all checked files exist and contain no
unresolved markers, and 1 otherwise.

Usage:
    python scripts/check_entrega.py
    python scripts/check_entrega.py --dir docs/entrega
    python scripts/check_entrega.py --json
"""
from __future__ import annotations

import argparse
import json
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_ENTREGA_DIR = ROOT / "docs" / "entrega"

HANDOFF_FILES: tuple[str, ...] = (
    "Fitxa_tancament_Equip15.pptx",
    "Presentacio_Equip_15.pptx",
    "fitxa-tancament.md",
    "diapositives.md",
    "ia-transparencia.md",
    "email-organitzacio.md",
)

MARKER_RE = re.compile(r"\bTODO[-\u2010-\u2014]hum[aà]\b", re.IGNORECASE)

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

SLIDE_PART_RE = re.compile(r"^ppt/slides/slide(\d+)\.xml$")
NOTES_PART_RE = re.compile(r"^ppt/notesSlides/notesSlide(\d+)\.xml$")

MAX_EXCERPT_LEN = 120


@dataclass(frozen=True)
class Finding:
    file: str
    location: str
    excerpt: str
    kind: str  # "missing" | "todo" | "error"


@dataclass(frozen=True)
class CheckReport:
    base_dir: str
    checked_files: tuple[str, ...]
    missing: tuple[str, ...]
    findings: tuple[Finding, ...]

    @property
    def ok(self) -> bool:
        return not self.missing and not self.findings

    def to_dict(self) -> dict[str, object]:
        return {
            "base_dir": self.base_dir,
            "ok": self.ok,
            "checked_files": list(self.checked_files),
            "missing": list(self.missing),
            "findings": [asdict(f) for f in self.findings],
        }


def _display_path(path: Path, base_dir: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        try:
            return path.resolve().relative_to(base_dir.resolve()).as_posix()
        except ValueError:
            return path.name


def _trim_excerpt(text: str, limit: int = MAX_EXCERPT_LEN) -> str:
    collapsed = " ".join(text.split())
    if len(collapsed) <= limit:
        return collapsed
    match = MARKER_RE.search(collapsed)
    if match is None or match.end() <= limit - 1:
        return collapsed[: limit - 1].rstrip() + "…"
    start = max(0, match.start() - 24)
    end = start + limit - (2 if start > 0 else 1)
    if end >= len(collapsed):
        end = len(collapsed)
        start = max(0, end - (limit - 1))
        return "…" + collapsed[start:end].lstrip()
    prefix = "…" if start > 0 else ""
    return prefix + collapsed[start:end].strip() + "…"


def _paragraph_text(para: ET.Element) -> str:
    """Reconstruct paragraph text across all DrawingML text runs and fields."""
    parts: list[str] = []
    t_tag = f"{{{A_NS}}}t"
    br_tag = f"{{{A_NS}}}br"
    tab_tag = f"{{{A_NS}}}tab"
    for elem in para.iter():
        if elem.tag == t_tag and elem.text:
            parts.append(elem.text)
        elif elem.tag == br_tag:
            parts.append("\n")
        elif elem.tag == tab_tag:
            parts.append("\t")
    return "".join(parts)


def extract_paragraphs(xml_bytes: bytes) -> list[str]:
    """Extract all DrawingML paragraphs from a slide or notesSlide XML part."""
    root = ET.fromstring(xml_bytes)
    p_tag = f"{{{A_NS}}}p"
    paragraphs: list[str] = []
    for para in root.iter(p_tag):
        text = _paragraph_text(para)
        if text.strip():
            paragraphs.append(text)
    return paragraphs


def _resolve_rel_target(source_part: str, target: str) -> str:
    if target.startswith("/"):
        return target.lstrip("/")
    base = posixpath.dirname(source_part)
    return posixpath.normpath(posixpath.join(base, target))


def _load_rels(zf: zipfile.ZipFile, rels_path: str) -> list[tuple[str, str, str]]:
    if rels_path not in zf.namelist():
        return []
    root = ET.fromstring(zf.read(rels_path))
    rels: list[tuple[str, str, str]] = []
    for elem in root:
        if elem.tag.endswith("Relationship"):
            rels.append(
                (
                    elem.attrib.get("Id", ""),
                    elem.attrib.get("Type", ""),
                    elem.attrib.get("Target", ""),
                )
            )
    return rels


def resolve_pptx_parts(zf: zipfile.ZipFile) -> list[tuple[int, str, str | None]]:
    """Return ``(slide_number, slide_part, notes_part)`` in presentation order."""
    names = set(zf.namelist())
    ordered_slides: list[str] = []

    if "ppt/presentation.xml" in names and "ppt/_rels/presentation.xml.rels" in names:
        pres_root = ET.fromstring(zf.read("ppt/presentation.xml"))
        rel_targets = {
            rid: _resolve_rel_target("ppt/presentation.xml", target)
            for rid, _rtype, target in _load_rels(zf, "ppt/_rels/presentation.xml.rels")
        }
        rid_attr = f"{{{R_NS}}}id"
        for sld_id in pres_root.findall(f".//{{{P_NS}}}sldIdLst/{{{P_NS}}}sldId"):
            rid = sld_id.attrib.get(rid_attr, "")
            target = rel_targets.get(rid)
            if target and target in names and target not in ordered_slides:
                ordered_slides.append(target)

    # Include any slide XML parts not listed in presentation.xml (e.g. minimal synthetic PPTX).
    extra_slides: list[tuple[int, str]] = []
    for name in names:
        match = SLIDE_PART_RE.match(name)
        if match and name not in ordered_slides:
            extra_slides.append((int(match.group(1)), name))
    for _num, name in sorted(extra_slides):
        ordered_slides.append(name)

    used_notes: set[str] = set()
    result: list[tuple[int, str, str | None]] = []
    for slide_no, slide_part in enumerate(ordered_slides, start=1):
        rels_path = posixpath.join(
            posixpath.dirname(slide_part),
            "_rels",
            f"{posixpath.basename(slide_part)}.rels",
        )
        notes_part: str | None = None
        for _rid, rtype, target in _load_rels(zf, rels_path):
            if rtype.endswith("/notesSlide"):
                candidate = _resolve_rel_target(slide_part, target)
                if candidate in names:
                    notes_part = candidate
                    break
        if notes_part is None:
            match = SLIDE_PART_RE.match(slide_part)
            if match:
                fallback_notes = f"ppt/notesSlides/notesSlide{match.group(1)}.xml"
                if fallback_notes in names and fallback_notes not in used_notes:
                    notes_part = fallback_notes
        if notes_part is not None:
            used_notes.add(notes_part)
        result.append((slide_no, slide_part, notes_part))

    # Include any orphan notesSlides not linked to a slide so no marker can slip through.
    orphan_notes: list[tuple[int, str]] = []
    for name in names:
        match = NOTES_PART_RE.match(name)
        if match and name not in used_notes:
            orphan_notes.append((int(match.group(1)), name))
    for num, name in sorted(orphan_notes):
        result.append((num, "", name))

    return result


def scan_pptx(path: Path, display_name: str) -> list[Finding]:
    """Scan a PowerPoint ``.pptx`` file for unresolved ``TODO-humà`` markers."""
    findings: list[Finding] = []
    try:
        with zipfile.ZipFile(path, "r") as zf:
            for slide_no, slide_part, notes_part in resolve_pptx_parts(zf):
                if slide_part:
                    for para in extract_paragraphs(zf.read(slide_part)):
                        if MARKER_RE.search(para):
                            findings.append(
                                Finding(
                                    file=display_name,
                                    location=f"slide {slide_no}",
                                    excerpt=_trim_excerpt(para),
                                    kind="todo",
                                )
                            )
                if notes_part:
                    for para in extract_paragraphs(zf.read(notes_part)):
                        if MARKER_RE.search(para):
                            findings.append(
                                Finding(
                                    file=display_name,
                                    location=f"slide {slide_no} (notes)",
                                    excerpt=_trim_excerpt(para),
                                    kind="todo",
                                )
                            )
    except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError) as exc:
        findings.append(
            Finding(
                file=display_name,
                location="error",
                excerpt=f"Could not read PPTX: {exc}",
                kind="error",
            )
        )
    return findings


def scan_markdown(path: Path, display_name: str) -> list[Finding]:
    """Scan a Markdown file line by line for unresolved ``TODO-humà`` markers."""
    findings: list[Finding] = []
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        return [
            Finding(
                file=display_name,
                location="error",
                excerpt=f"Could not read file: {exc}",
                kind="error",
            )
        ]
    for line_no, line in enumerate(text.splitlines(), start=1):
        if MARKER_RE.search(line):
            findings.append(
                Finding(
                    file=display_name,
                    location=f"line {line_no}",
                    excerpt=_trim_excerpt(line),
                    kind="todo",
                )
            )
    return findings


def check_entrega(
    entrega_dir: Path = DEFAULT_ENTREGA_DIR,
    files: Iterable[str] = HANDOFF_FILES,
) -> CheckReport:
    """Check the populated Equip 15 handoff files in ``entrega_dir``."""
    base_dir = Path(entrega_dir)
    checked: list[str] = []
    missing: list[str] = []
    findings: list[Finding] = []

    for filename in files:
        path = base_dir / filename
        display = _display_path(path, base_dir)
        checked.append(display)
        if not path.is_file():
            missing.append(display)
            findings.append(
                Finding(
                    file=display,
                    location="missing",
                    excerpt="Expected handoff file is missing",
                    kind="missing",
                )
            )
            continue
        if path.suffix.lower() == ".pptx":
            findings.extend(scan_pptx(path, display))
        else:
            findings.extend(scan_markdown(path, display))

    return CheckReport(
        base_dir=_display_path(base_dir, base_dir),
        checked_files=tuple(checked),
        missing=tuple(missing),
        findings=tuple(findings),
    )


def format_report(report: CheckReport) -> str:
    """Render a concise human-readable summary of the check results."""
    lines: list[str] = [
        f"Entrega check ({report.base_dir}): {len(report.checked_files)} files inspected"
    ]
    if report.ok:
        lines.append("OK: all required handoff files are present and contain no TODO-humà markers.")
        return "\n".join(lines)

    if report.missing:
        lines.append("")
        lines.append(f"Missing files ({len(report.missing)}):")
        for item in report.missing:
            lines.append(f"  - {item}")

    non_missing = [f for f in report.findings if f.kind != "missing"]
    if non_missing:
        lines.append("")
        lines.append(f"Unresolved items ({len(non_missing)}):")
        current_file: str | None = None
        for finding in non_missing:
            if finding.file != current_file:
                current_file = finding.file
                lines.append(f"  {finding.file}:")
            lines.append(f"    - {finding.location}: {finding.excerpt}")

    lines.append("")
    lines.append(
        f"FAILED: {len(report.missing)} missing file(s), "
        f"{sum(1 for f in report.findings if f.kind == 'todo')} unresolved TODO-humà marker(s), "
        f"{sum(1 for f in report.findings if f.kind == 'error')} read error(s)."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description=(
            "Check the populated Equip 15 jury handoff files in docs/entrega "
            "for missing files and unresolved TODO-humà markers."
        )
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=DEFAULT_ENTREGA_DIR,
        help=f"Directory containing the handoff files (default: {DEFAULT_ENTREGA_DIR})",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Emit machine-readable JSON output.",
    )
    args = parser.parse_args(argv)

    report = check_entrega(args.dir)
    if args.json:
        print(json.dumps(report.to_dict(), ensure_ascii=False, indent=2))
    else:
        print(format_report(report))
    return 0 if report.ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
