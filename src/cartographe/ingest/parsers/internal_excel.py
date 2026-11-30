"""src/cartographe/ingest/parsers/internal_excel.py — Importateur d'exigences internes Excel (.xlsx)."""

from __future__ import annotations

from pathlib import Path

import openpyxl

from cartographe.models import (
    AssertedBy,
    EdgeBase,
    EdgeType,
    Family,
    ForceNorme,
    NodeBase,
    Provenance,
    ReviewStatus,
)


def parse_internal_excel(xlsx_path: Path) -> tuple[list[NodeBase], list[EdgeBase], dict[str, int]]:
    """Parse un fichier Excel d'exigences internes (onglets: 1. Exigences, 2. Moyens, 3. Exceptions)."""
    if not xlsx_path.exists():
        return [], [], {"exigences": 0, "moyens": 0, "exceptions": 0}

    wb = openpyxl.load_workbook(xlsx_path, data_only=True)
    source_id = "internal-excel"
    version = "current"
    url = f"file://{xlsx_path.name}"

    nodes: list[NodeBase] = []
    edges: list[EdgeBase] = []
    exig_ids: dict[str, str] = {}
    counts = {"exigences": 0, "moyens": 0, "exceptions": 0}

    # Onglet 1 : Exigences -> Element:InternalRequirement
    for sheet_name in wb.sheetnames:
        low = sheet_name.lower()
        ws = wb[sheet_name]
        rows = list(ws.iter_rows(values_only=True))
        if len(rows) < 2:
            continue
        headers = [str(c or "").strip().lower() for c in rows[0]]

        if "exigence" in low:
            for idx, r in enumerate(rows[1:], 1):
                if not any(r):
                    continue
                code = str(r[0] or f"EX-{idx}").strip()
                title = str(r[1] if len(r) > 1 and r[1] else code).strip()
                desc = str(r[2] if len(r) > 2 and r[2] else title).strip()
                nid = f"{source_id}:{version}:req-{code}"
                exig_ids[code] = nid
                counts["exigences"] += 1
                nodes.append(NodeBase(
                    id=nid,
                    label_fr=f"{code} — {title}",
                    label_en=f"{code} — {title}",
                    definition=desc[:500],
                    family=Family.ELEMENT,
                    kind="InternalRequirement",
                    title=title,
                    force=ForceNorme.EXIGENCE_INTERNE,
                    text=f"{code} {title}: {desc}"[:1200],
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=f"{sheet_name}:{code}",
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                        review_status=ReviewStatus.UNREVIEWED,
                    ),
                ))

        elif "moyen" in low or "mesure" in low:
            for idx, r in enumerate(rows[1:], 1):
                if not any(r):
                    continue
                code = str(r[0] or f"MOY-{idx}").strip()
                title = str(r[1] if len(r) > 1 and r[1] else code).strip()
                desc = str(r[2] if len(r) > 2 and r[2] else title).strip()
                req_ref = str(r[3] if len(r) > 3 and r[3] else "").strip()
                nid = f"{source_id}:{version}:impl-{code}"
                counts["moyens"] += 1
                nodes.append(NodeBase(
                    id=nid,
                    label_fr=f"{code} — {title}",
                    label_en=f"{code} — {title}",
                    definition=desc[:500],
                    description=desc[:500],
                    family=Family.VOLET_DEFENSE,
                    kind="ControlImplementation",
                    control_impl_name=title,
                    framework="Interne",
                    impl_type="organisationnelle",
                    text=f"{code} {title}: {desc}"[:1200],
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=f"{sheet_name}:{code}",
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                        review_status=ReviewStatus.UNREVIEWED,
                    ),
                ))
                if req_ref in exig_ids:
                    edges.append(EdgeBase(
                        source_id=exig_ids[req_ref],
                        target_id=nid,
                        type=EdgeType.REQUIRES,
                        requirement_strength="mandatory",
                        provenance=Provenance(
                            source_id=source_id,
                            source_version=version,
                            source_ref=f"{sheet_name}:{code}",
                            source_url=url,
                            asserted_by=AssertedBy.SOURCE,
                        ),
                    ))

        elif "exception" in low:
            for idx, r in enumerate(rows[1:], 1):
                if not any(r):
                    continue
                code = str(r[0] or f"EXC-{idx}").strip()
                cond = str(r[1] if len(r) > 1 and r[1] else code).strip()
                req_ref = str(r[2] if len(r) > 2 and r[2] else "").strip()
                nid = f"{source_id}:{version}:exc-{code}"
                counts["exceptions"] += 1
                nodes.append(NodeBase(
                    id=nid,
                    label_fr=f"Exception {code}",
                    label_en=f"Exception {code}",
                    definition=cond[:500],
                    family=Family.PILOTAGE,
                    kind="Exception",
                    exception_name=code,
                    exception_condition=cond[:500],
                    exception_defeasible=True,
                    text=f"Exception {code}: {cond}"[:1200],
                    provenance=Provenance(
                        source_id=source_id,
                        source_version=version,
                        source_ref=f"{sheet_name}:{code}",
                        source_url=url,
                        asserted_by=AssertedBy.SOURCE,
                        review_status=ReviewStatus.UNREVIEWED,
                    ),
                ))
                if req_ref in exig_ids:
                    edges.append(EdgeBase(
                        source_id=nid,
                        target_id=exig_ids[req_ref],
                        type=EdgeType.EXCEPTION_TO,
                        exception_condition=cond[:200],
                        exception_defeasible=True,
                        provenance=Provenance(
                            source_id=source_id,
                            source_version=version,
                            source_ref=f"{sheet_name}:{code}",
                            source_url=url,
                            asserted_by=AssertedBy.SOURCE,
                        ),
                    ))

    return nodes, edges, counts
