"""Generate an offline per-source attribution inventory for the jury handoff (#118).

Reads only pinned repository metadata (`backend/app/data/contes/*.json`,
`backend/app/data/corpus_contes.json`, and `frontend/comu/portades/`) without
network or model calls, and outputs a deterministic Catalan Markdown inventory
for the jury and team review in #44.

Usage:
    python scripts/attribution_inventory.py --output docs/entrega/atribucions.md
    python scripts/attribution_inventory.py --check docs/entrega/atribucions.md
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# Keep the script strictly offline and independent of any local .env file.
os.environ.setdefault("DOTENV", "0")

ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.core.config import DATA_DIR  # noqa: E402
from app.domain import contes  # noqa: E402

CURATED_DIR = DATA_DIR / "contes"
CORPUS_PATH = DATA_DIR / "corpus_contes.json"
PORTADES_DIR = ROOT / "frontend" / "comu" / "portades"
DEFAULT_DOC_PATH = ROOT / "docs" / "entrega" / "atribucions.md"

SOURCE_ORDER = (
    "saltacontes",
    "viquitexts",
    "racodecontes",
    "contesencatala",
    "contescat",
    "culturapagesa",
)

SOURCE_LABELS: dict[str, tuple[str, str]] = {
    "saltacontes": ("Saltacontes (propis)", "https://github.com/carlossnie/saltacontes"),
    "viquitexts": ("Viquitexts", "https://ca.wikisource.org"),
    "racodecontes": ("Racó de Contes", "https://racodecontes.cat"),
    "contesencatala": ("Contes en Català", "https://www.contesencatala.com"),
    "contescat": ("Contes.cat", "https://www.contes.cat"),
    "culturapagesa": ("Cultura Pagesa", "https://culturapagesa.cat"),
}


@dataclass(frozen=True)
class InventoryEntry:
    tale_id: str
    titol: str
    source_id: str
    source_name: str
    layer: str  # "curat" | "corpus"
    overlaps_corpus: bool
    source_url: str | None
    recorded_licence: str | None
    cover_origin: str  # "generada" | "web"
    cover_source_url: str | None
    cover_file_exists: bool
    missing_evidence: tuple[str, ...]


def _md_escape(text: str) -> str:
    return text.replace("|", "\\|").replace("\r", " ").replace("\n", " ").strip()


def _source_for_curated(raw: dict[str, Any]) -> tuple[str, str]:
    font = (raw.get("font") or "").strip()
    if "wikisource.org" in font:
        return "viquitexts", SOURCE_LABELS["viquitexts"][0]
    return "saltacontes", SOURCE_LABELS["saltacontes"][0]


def _missing_evidence_for(
    *,
    source_id: str,
    layer: str,
    source_url: str | None,
    recorded_licence: str | None,
    cover_origin: str,
    cover_file_exists: bool,
) -> tuple[str, ...]:
    missing: list[str] = []
    if not recorded_licence:
        if source_id == "saltacontes":
            missing.append("falta camp `llicencia` al JSON (confirmar llicència pròpia)")
        elif source_id == "viquitexts":
            missing.append("falta camp `llicencia` al JSON (confirmar DP / edició CC BY-SA 4.0)")
        else:
            missing.append("falta llicència de text verificada")
    if not source_url and layer == "curat":
        missing.append("falta camp `font` al JSON")
    elif not source_url:
        missing.append("falta enllaç `font_url`")
    if cover_origin == "web":
        missing.append("falta verificació de drets de la portada web")
    if not cover_file_exists:
        missing.append("falta fitxer local de portada")
    return tuple(missing)


def collect_inventory() -> dict[str, Any]:
    """Load pinned curated and corpus metadata and reconcile active tales."""
    curated_raw: dict[str, dict[str, Any]] = {}
    for path in sorted(CURATED_DIR.glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        curated_raw[data["id"]] = data

    corpus_doc = json.loads(CORPUS_PATH.read_text(encoding="utf-8"))
    corpus_list: list[dict[str, Any]] = corpus_doc.get("contes", [])
    corpus_by_id: dict[str, dict[str, Any]] = {c["id"]: c for c in corpus_list}

    overlap_ids = sorted(set(curated_raw) & set(corpus_by_id))
    active_ids = [t["id"] for t in contes.llista_tots()]

    entries: list[InventoryEntry] = []
    for tale_id in active_ids:
        cover_exists = (PORTADES_DIR / f"{tale_id}.webp").is_file()
        if tale_id in curated_raw:
            raw = curated_raw[tale_id]
            source_id, source_name = _source_for_curated(raw)
            source_url = (raw.get("font") or "").strip() or None
            recorded_licence = (raw.get("llicencia") or "").strip() or None
            cover_origin = "generada"
            cover_source_url = None
            layer = "curat"
            overlaps_corpus = tale_id in corpus_by_id
        else:
            raw = corpus_by_id[tale_id]
            source_id = (raw.get("font_id") or "").strip() or "desconeguda"
            source_name = (
                (raw.get("font_nom") or "").strip()
                or SOURCE_LABELS.get(source_id, (source_id, ""))[0]
            )
            source_url = (raw.get("font_url") or "").strip() or None
            recorded_licence = (raw.get("llicencia") or "").strip() or None
            cover_origin = (raw.get("portada_origen") or "generada").strip()
            cover_source_url = (raw.get("portada_font_url") or "").strip() or None
            layer = "corpus"
            overlaps_corpus = False

        missing = _missing_evidence_for(
            source_id=source_id,
            layer=layer,
            source_url=source_url,
            recorded_licence=recorded_licence,
            cover_origin=cover_origin,
            cover_file_exists=cover_exists,
        )
        entries.append(
            InventoryEntry(
                tale_id=tale_id,
                titol=raw["titol"],
                source_id=source_id,
                source_name=source_name,
                layer=layer,
                overlaps_corpus=overlaps_corpus,
                source_url=source_url,
                recorded_licence=recorded_licence,
                cover_origin=cover_origin,
                cover_source_url=cover_source_url,
                cover_file_exists=cover_exists,
                missing_evidence=missing,
            )
        )

    source_rank = {sid: idx for idx, sid in enumerate(SOURCE_ORDER)}
    entries.sort(key=lambda e: (source_rank.get(e.source_id, 99), e.source_id, e.tale_id))

    source_order_present: list[str] = []
    for sid in SOURCE_ORDER:
        if any(e.source_id == sid for e in entries):
            source_order_present.append(sid)
    for e in entries:
        if e.source_id not in source_order_present:
            source_order_present.append(e.source_id)

    by_source: list[dict[str, Any]] = []
    for sid in source_order_present:
        group = [e for e in entries if e.source_id == sid]
        label, portal_url = SOURCE_LABELS.get(sid, (group[0].source_name, ""))
        by_source.append(
            {
                "source_id": sid,
                "source_name": label,
                "portal_url": portal_url,
                "active_total": len(group),
                "curated_count": sum(1 for e in group if e.layer == "curat"),
                "corpus_active_count": sum(1 for e in group if e.layer == "corpus"),
                "overlap_count": sum(1 for e in group if e.overlaps_corpus),
                "with_licence": sum(1 for e in group if e.recorded_licence),
                "without_licence": sum(1 for e in group if not e.recorded_licence),
                "covers_generated": sum(1 for e in group if e.cover_origin == "generada"),
                "covers_web": sum(1 for e in group if e.cover_origin == "web"),
                "missing_rights_tales": sum(1 for e in group if e.missing_evidence),
                "entries": group,
            }
        )

    totals = {
        "curated_files": len(curated_raw),
        "corpus_entries": len(corpus_list),
        "overlap_ids": overlap_ids,
        "active_total": len(entries),
        "curated_active": sum(1 for e in entries if e.layer == "curat"),
        "corpus_active": sum(1 for e in entries if e.layer == "corpus"),
        "with_licence": sum(1 for e in entries if e.recorded_licence),
        "without_licence": sum(1 for e in entries if not e.recorded_licence),
        "covers_generated": sum(1 for e in entries if e.cover_origin == "generada"),
        "covers_web": sum(1 for e in entries if e.cover_origin == "web"),
        "complete_rights": sum(1 for e in entries if not e.missing_evidence),
        "missing_rights": sum(1 for e in entries if e.missing_evidence),
    }

    return {
        "corpus_generat_a": corpus_doc.get("generat_a", ""),
        "totals": totals,
        "by_source": by_source,
        "entries": entries,
    }


def _format_cover_cell(entry: InventoryEntry) -> str:
    if entry.cover_origin == "web":
        if entry.cover_source_url:
            return f"Web harmonitzada ([imatge font]({entry.cover_source_url}))"
        return "Web harmonitzada (sense URL de portada)"
    return "Procedural (`generada`)"


def _format_layer_cell(entry: InventoryEntry) -> str:
    if entry.layer == "curat" and entry.overlaps_corpus:
        return "Curat (solapament corpus comptat 1 cop)"
    return "Curat" if entry.layer == "curat" else "Corpus"


def _format_missing_cell(entry: InventoryEntry) -> str:
    if not entry.missing_evidence:
        return "Cap (registrada)"
    return "**TODO-humà**: " + "; ".join(entry.missing_evidence)


def render_markdown(inventory: dict[str, Any] | None = None) -> str:
    """Render the deterministic Catalan attribution inventory in Markdown."""
    inv = collect_inventory() if inventory is None else inventory
    totals = inv["totals"]
    by_source = inv["by_source"]
    entries: list[InventoryEntry] = inv["entries"]

    overlap_list = ", ".join(f"`{oid}`" for oid in totals["overlap_ids"]) or "cap"
    curated_own_missing = sum(
        1 for e in entries if e.source_id == "saltacontes" and e.missing_evidence
    )
    viquitexts_corpus_missing = sum(
        1 for e in entries if e.source_id == "viquitexts" and e.layer == "corpus" and e.missing_evidence
    )
    external_gen_missing = sum(
        1
        for e in entries
        if e.source_id not in ("saltacontes", "viquitexts")
        and e.cover_origin == "generada"
        and e.missing_evidence
    )
    external_web_missing = sum(
        1
        for e in entries
        if e.source_id not in ("saltacontes", "viquitexts")
        and e.cover_origin == "web"
        and e.missing_evidence
    )
    external_total = external_gen_missing + external_web_missing

    lines: list[str] = [
        "# Inventari d'atribucions i estat de drets dels contes",
        "",
        (
            "Inventari generat fora de línia a partir exclusivament de les metadades fixades al repositori "
            "(`backend/app/data/contes/*.json`, `backend/app/data/corpus_contes.json` i "
            "`frontend/comu/portades/`), en coherència amb `docs/entrega/ia-transparencia.md`. "
            "Aquest document aporta l'evidència per conte per a la revisió humana i de mentors a `#44` "
            "i no pren decisions de permisos ni inventa cap llicència absent."
        ),
        "",
        "## Reproducció fora de línia",
        "",
        "```bash",
        "python scripts/attribution_inventory.py --output docs/entrega/atribucions.md",
        "python scripts/attribution_inventory.py --check docs/entrega/atribucions.md",
        "```",
        "",
        (
            f"Instantània fixada del corpus: `{inv['corpus_generat_a']}`. "
            "L'ordre és determinista (per font i identificador `id`) i les execucions repetides produeixen "
            "una sortida idèntica."
        ),
        "",
        "## Pendents abans de l'entrega (`TODO-humà` — `#44`)",
        "",
        (
            f"- **Portals externs ({external_total} contes actius i {totals['covers_web']} portades web):** "
            "verificar amb l'equip i els mentors els drets de reutilització i atribució dels contes de "
            "`Racó de Contes`, `Contes en Català`, `Contes.cat` i `Cultura Pagesa`, i decidir a `#44` "
            "si es mantenen, si se substitueixen les portades web per portades procedurals "
            "(`scripts/genera_portades.py --only-generated`) o si es limita la biblioteca publicada."
        ),
        (
            f"- **Viquitexts al corpus ({viquitexts_corpus_missing} entrades actives sense camp `llicencia`):** "
            "confirmar a `#44` el domini públic de cada obra i l'atribució d'edició `CC BY-SA 4.0` "
            "(com ja consta al curat `la-princesa-i-el-pesol.json`)."
        ),
        (
            f"- **Conte curat propi sense metadades de llicència ({curated_own_missing} conte):** "
            "confirmar la llicència pròpia i el camp `font` de `drac-petit.json` (`El drac petit`)."
        ),
        "",
        "## Conciliació de totals",
        "",
        (
            f"- **Biblioteca activa unificada (`contes.llista_tots()`):** **{totals['active_total']}** contes actius "
            f"= **{totals['curated_files']}** fitxers curats (`backend/app/data/contes/*.json`) "
            f"+ **{totals['corpus_entries']}** entrades a `backend/app/data/corpus_contes.json` "
            f"− **{len(totals['overlap_ids'])}** solapament de Viquitexts ({overlap_list}, "
            "servit des del curat i comptat un sol cop)."
        ),
        (
            f"- **Portades fixades (`frontend/comu/portades/`):** **{totals['active_total']}** fitxers WebP "
            f"= **{totals['covers_generated']}** procedurals (`generada`: {totals['curated_active']} curats + "
            f"{totals['covers_generated'] - totals['curated_active']} corpus actius) "
            f"+ **{totals['covers_web']}** portades web harmonitzades (`web`)."
        ),
        "",
        "### Totals per font (comptant el solapament de Viquitexts un sol cop)",
        "",
        (
            "| Font | Portal / referència | Contes actius | Curats | Corpus actius | "
            "Amb llicència registrada | Sense llicència registrada | Portades procedurals | Portades web |"
        ),
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]

    for row in by_source:
        portal_cell = f"<{row['portal_url']}>" if row["portal_url"] else "—"
        lines.append(
            f"| {_md_escape(row['source_name'])} | {portal_cell} | {row['active_total']} | "
            f"{row['curated_count']} | {row['corpus_active_count']} | {row['with_licence']} | "
            f"{row['without_licence']} | {row['covers_generated']} | {row['covers_web']} |"
        )
    lines.extend(
        [
            (
                f"| **Total biblioteca activa** | — | **{totals['active_total']}** | "
                f"**{totals['curated_active']}** | **{totals['corpus_active']}** | "
                f"**{totals['with_licence']}** | **{totals['without_licence']}** | "
                f"**{totals['covers_generated']}** | **{totals['covers_web']}** |"
            ),
            "",
            "### Totals per tipus de portada",
            "",
            "| Tipus de portada | Origen | Contes actius | Estat d'evidència de drets |",
            "| --- | --- | ---: | --- |",
            (
                f"| Procedural (`generada`) | Generada fora de línia per l'equip (`scripts/genera_portades.py`, "
                f"sense IA generativa): {totals['curated_active']} curats + "
                f"{totals['covers_generated'] - totals['curated_active']} corpus actius | "
                f"{totals['covers_generated']} | Pròpia de l'equip |"
            ),
            (
                f"| Web harmonitzada (`web`) | Descarregada d'un portal extern (`portada_font_url`) i "
                "harmonitzada fora de línia | "
                f"{totals['covers_web']} | **TODO-humà**: drets no verificats al repositori |"
            ),
            f"| **Total portades** | `frontend/comu/portades/*.webp` | **{totals['active_total']}** | — |",
            "",
            "### Resum d'evidència de drets pendent (`#44`)",
            "",
            "| Categoria d'evidència | Contes actius |",
            "| --- | ---: |",
            f"| Evidència completa al repositori (llicència registrada + portada procedural) | {totals['complete_rights']} |",
            f"| Conte curat propi sense `llicencia`/`font` al JSON (`drac-petit.json`) | {curated_own_missing} |",
            f"| Viquitexts del corpus sense camp `llicencia` al JSON (portada procedural) | {viquitexts_corpus_missing} |",
            f"| Portals externs sense llicència de text (portada procedural) | {external_gen_missing} |",
            f"| Portals externs sense llicència de text i amb portada web no verificada | {external_web_missing} |",
            f"| **Total biblioteca activa** | **{totals['active_total']}** |",
            "",
            f"## Inventari detallat per font ({totals['active_total']} contes actius)",
            "",
        ]
    )

    for row in by_source:
        heading = f"### {row['source_name']} ({row['active_total']} contes actius)"
        lines.append(heading)
        lines.append("")
        if row["overlap_count"]:
            lines.append(
                f"Inclou {row['curated_count']} conte curat ({overlap_list}, també present a "
                "`corpus_contes.json` i comptat un sol cop) i "
                f"{row['corpus_active_count']} contes actius del corpus."
            )
            lines.append("")
        lines.extend(
            [
                "| ID | Títol | Capa | Enllaç de la font | Llicència registrada | Origen de la portada | Evidència pendent |",
                "| --- | --- | --- | --- | --- | --- | --- |",
            ]
        )
        for entry in row["entries"]:
            link_cell = f"<{entry.source_url}>" if entry.source_url else "Sense enllaç al JSON"
            lic_cell = _md_escape(entry.recorded_licence) if entry.recorded_licence else "Sense registrar al JSON"
            lines.append(
                f"| `{_md_escape(entry.tale_id)}` | {_md_escape(entry.titol)} | "
                f"{_format_layer_cell(entry)} | {link_cell} | {lic_cell} | "
                f"{_format_cover_cell(entry)} | {_format_missing_cell(entry)} |"
            )
        lines.append("")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Generate or verify the offline Catalan per-source attribution inventory for the jury."
    )
    ap.add_argument(
        "-o",
        "--output",
        type=Path,
        default=None,
        help="Write the Markdown inventory to this UTF-8 file instead of stdout.",
    )
    ap.add_argument(
        "--check",
        type=Path,
        default=None,
        help="Verify that the given file matches the freshly generated inventory byte-for-byte.",
    )
    args = ap.parse_args(argv)
    if args.output is not None and args.check is not None:
        ap.error("Use either --output or --check, not both.")

    markdown = render_markdown()

    if args.check is not None:
        if not args.check.is_file():
            print(f"Missing inventory file: {args.check}", file=sys.stderr)
            return 1
        existing = args.check.read_text(encoding="utf-8")
        if existing != markdown:
            print(f"Inventory out of date: {args.check}", file=sys.stderr)
            return 1
        return 0

    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown, encoding="utf-8", newline="\n")
    else:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(errors="replace")
        print(markdown, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
