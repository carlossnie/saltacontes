"""Offline tests for scripts/check_entrega.py (#129)."""
from __future__ import annotations

import json
import sys
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_entrega  # noqa: E402

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
P_NS = "http://schemas.openxmlformats.org/presentationml/2006/main"
R_NS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
SLIDE_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
NOTES_REL_TYPE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/notesSlide"


def _paragraphs_xml(paragraphs: list[list[str]]) -> str:
    """Build DrawingML <a:p> elements where each inner list is a sequence of <a:r> runs."""
    chunks: list[str] = []
    for runs in paragraphs:
        run_xml = "".join(f"<a:r><a:t>{escape(run)}</a:t></a:r>" for run in runs)
        chunks.append(f"<a:p>{run_xml}</a:p>")
    return "".join(chunks)


def _slide_xml(paragraphs: list[list[str]]) -> bytes:
    body = _paragraphs_xml(paragraphs)
    xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:sld xmlns:a="{A_NS}" xmlns:p="{P_NS}">'
        f"<p:cSld><p:spTree><p:sp><p:txBody>{body}</p:txBody></p:sp></p:spTree></p:cSld>"
        f"</p:sld>"
    )
    return xml.encode("utf-8")


def _notes_xml(paragraphs: list[list[str]]) -> bytes:
    body = _paragraphs_xml(paragraphs)
    xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<p:notes xmlns:a="{A_NS}" xmlns:p="{P_NS}">'
        f"<p:cSld><p:spTree><p:sp><p:txBody>{body}</p:txBody></p:sp></p:spTree></p:cSld>"
        f"</p:notes>"
    )
    return xml.encode("utf-8")


def _write_synthetic_pptx(
    path: Path,
    slides: list[tuple[str, list[list[str]], tuple[str, list[list[str]]] | None]],
) -> None:
    """Write a minimal valid OOXML PPTX with explicit slide order and notes relationships.

    Each entry in ``slides`` is ``(slide_filename, slide_paragraphs, notes_spec)``,
    where ``notes_spec`` is ``None`` or ``(notes_filename, notes_paragraphs)``.
    """
    sld_ids: list[str] = []
    pres_rels: list[str] = []

    with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for idx, (slide_name, slide_paras, notes_spec) in enumerate(slides, start=1):
            rid = f"rId{idx}"
            sld_ids.append(f'<p:sldId id="{255 + idx}" r:id="{rid}"/>')
            pres_rels.append(
                f'<Relationship Id="{rid}" Type="{SLIDE_REL_TYPE}" Target="slides/{slide_name}"/>'
            )
            zf.writestr(f"ppt/slides/{slide_name}", _slide_xml(slide_paras))

            if notes_spec is not None:
                notes_name, notes_paras = notes_spec
                zf.writestr(f"ppt/notesSlides/{notes_name}", _notes_xml(notes_paras))
                slide_rels = (
                    f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                    f'<Relationships xmlns="{REL_NS}">'
                    f'<Relationship Id="rId1" Type="{NOTES_REL_TYPE}" '
                    f'Target="../notesSlides/{notes_name}"/>'
                    f"</Relationships>"
                )
                zf.writestr(f"ppt/slides/_rels/{slide_name}.rels", slide_rels)

        pres_xml = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<p:presentation xmlns:p="{P_NS}" xmlns:r="{R_NS}">'
            f'<p:sldIdLst>{"".join(sld_ids)}</p:sldIdLst>'
            f"</p:presentation>"
        )
        pres_rels_xml = (
            f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            f'<Relationships xmlns="{REL_NS}">{"".join(pres_rels)}</Relationships>'
        )
        zf.writestr("ppt/presentation.xml", pres_xml)
        zf.writestr("ppt/_rels/presentation.xml.rels", pres_rels_xml)


def _populate_clean_entrega(base: Path) -> None:
    base.mkdir(parents=True, exist_ok=True)
    _write_synthetic_pptx(
        base / "Fitxa_tancament_Equip15.pptx",
        [("slide1.xml", [["Equip 15 · MondongoTV"], ["Resum complet"]], None)],
    )
    _write_synthetic_pptx(
        base / "Presentacio_Equip_15.pptx",
        [
            ("slide1.xml", [["Saltacontes"]], ("notesSlide1.xml", [["Notes netes"]])),
            ("slide2.xml", [["Equip 15"]], ("notesSlide2.xml", [["Presentar l'equip"]])),
        ],
    )
    for md_name in (
        "fitxa-tancament.md",
        "diapositives.md",
        "ia-transparencia.md",
        "email-organitzacio.md",
    ):
        (base / md_name).write_text("# Document llest\n\nTot revisat.\n", encoding="utf-8")


def test_clean_synthetic_handoff_passes_and_excludes_templates_and_rights(
    tmp_path: Path, capsys
) -> None:
    _populate_clean_entrega(tmp_path)

    # Blank templates and the separate #118 rights inventory with TODO-humà must be ignored.
    templates_dir = tmp_path / "plantilles"
    templates_dir.mkdir()
    _write_synthetic_pptx(
        templates_dir / "Fitxa_tancament_EquipXX.pptx",
        [("slide1.xml", [["TODO-humà: plantilla en blanc"]], None)],
    )
    (tmp_path / "atribucions.md").write_text(
        "# Atribucions\nTODO-humà: inventari separat #118\n", encoding="utf-8"
    )

    rc = check_entrega.main(["--dir", str(tmp_path)])
    out = capsys.readouterr().out

    assert rc == 0
    assert "OK:" in out
    assert "6 files inspected" in out
    assert "atribucions.md" not in out
    assert "plantilles" not in out


def test_missing_files_reported_and_returns_nonzero(tmp_path: Path, capsys) -> None:
    _populate_clean_entrega(tmp_path)
    (tmp_path / "Fitxa_tancament_Equip15.pptx").unlink()
    (tmp_path / "email-organitzacio.md").unlink()

    rc = check_entrega.main(["--dir", str(tmp_path)])
    out = capsys.readouterr().out

    assert rc == 1
    assert "Missing files (2):" in out
    assert "Fitxa_tancament_Equip15.pptx" in out
    assert "email-organitzacio.md" in out
    assert "2 missing file(s)" in out


def test_split_markers_across_pptx_runs_notes_and_reordered_slides(
    tmp_path: Path, capsys
) -> None:
    _populate_clean_entrega(tmp_path)

    # Put a marker split across multiple <a:r> runs in slide 1 of the closing sheet.
    _write_synthetic_pptx(
        tmp_path / "Fitxa_tancament_Equip15.pptx",
        [
            (
                "slide1.xml",
                [["Selfie: ", "TO", "DO-", "hum", "à", ": foto de l'equip"]],
                None,
            )
        ],
    )

    # Put reordered slides (slide2.xml is presentation slide 1, linked to notesSlide5.xml)
    # with split markers in both slide body and speaker notes.
    _write_synthetic_pptx(
        tmp_path / "Presentacio_Equip_15.pptx",
        [
            (
                "slide2.xml",
                [["Equip: ", "TO", "DO", "-hum", "à", ": noms"]],
                ("notesSlide5.xml", [["Recordatori ", "todo", "-", "huma", " abans de les 12:00"]]),
            ),
            (
                "slide1.xml",
                [["Diapositiva neta"]],
                ("notesSlide1.xml", [["Sense pendents"]]),
            ),
        ],
    )

    (tmp_path / "email-organitzacio.md").write_text(
        "Línia 1\nLínia 2\n- **Vídeo:** TODO-humà (URL)\n", encoding="utf-8"
    )

    report = check_entrega.check_entrega(tmp_path)
    assert not report.ok
    assert report.missing == ()

    locations = {(f.file, f.location) for f in report.findings}
    assert ("Fitxa_tancament_Equip15.pptx", "slide 1") in locations
    assert ("Presentacio_Equip_15.pptx", "slide 1") in locations
    assert ("Presentacio_Equip_15.pptx", "slide 1 (notes)") in locations
    assert ("email-organitzacio.md", "line 3") in locations

    rc = check_entrega.main(["--dir", str(tmp_path), "--json"])
    payload = json.loads(capsys.readouterr().out)
    assert rc == 1
    assert payload["ok"] is False
    assert len(payload["findings"]) == 4


def test_corrupt_pptx_reports_error_and_returns_nonzero(tmp_path: Path) -> None:
    _populate_clean_entrega(tmp_path)
    (tmp_path / "Fitxa_tancament_Equip15.pptx").write_bytes(b"not-a-zip-archive")

    report = check_entrega.check_entrega(tmp_path)
    assert not report.ok
    assert any(
        f.file == "Fitxa_tancament_Equip15.pptx" and f.kind == "error" for f in report.findings
    )
    assert check_entrega.main(["--dir", str(tmp_path)]) == 1


def test_repo_entrega_inspects_six_handoff_files_without_errors() -> None:
    report = check_entrega.check_entrega()
    assert len(report.checked_files) == 6
    assert report.missing == ()
    assert all(f.kind != "error" for f in report.findings)
    assert all("plantilles" not in name for name in report.checked_files)
    assert all(not name.endswith("atribucions.md") for name in report.checked_files)
