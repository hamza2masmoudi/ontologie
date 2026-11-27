# tests/unit/test_validate.py
# Tests unitaires pour ontology/validate.py (schéma, concepts, contraintes dures, R4)

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from ontology.validate import validate_concepts, validate_graph
from cartographe.models import (
    AssertedBy, EdgeBase, EdgeType, Evidence, Family, NodeBase, Provenance,
)


def _prov(source_id="ai-act", version="2024-1689", asserted_by=AssertedBy.SOURCE, evidence=None):
    return Provenance(
        source_id=source_id,
        source_version=version,
        source_ref="Art. 1",
        source_url="https://eur-lex.europa.eu",
        asserted_by=asserted_by,
        evidence=evidence or [],
    )


def test_validate_concepts_all_pass():
    res = validate_concepts()
    assert res.ok, f"Concept validation failed: {res.errors}"


def test_validate_graph_rejects_mitigates_prohibited():
    n1 = NodeBase(id="m:1", label_fr="Mesure", family=Family.VOLET_DEFENSE, kind="ControlImplementation", text="t", provenance=_prov())
    n2 = NodeBase(id="p:1", label_fr="Interdit", family=Family.VOLET_ATTAQUE, kind="ProhibitedUse", text="t", provenance=_prov())
    e = EdgeBase(source_id="m:1", target_id="p:1", type=EdgeType.MITIGATES, provenance=_prov())
    res = validate_graph([n1, n2], [e])
    assert not res.ok
    assert any("ProhibitedUse" in err for err in res.errors)


def test_validate_graph_rejects_same_source_maps_to():
    n1 = NodeBase(id="a:1", label_fr="A", family=Family.ELEMENT, kind="Norm", force="Obligation légale", authority="UE", text="t", provenance=_prov("ai-act", "2024"))
    n2 = NodeBase(id="a:2", label_fr="B", family=Family.ELEMENT, kind="Norm", force="Obligation légale", authority="UE", text="t", provenance=_prov("ai-act", "2026"))
    e = EdgeBase(source_id="a:1", target_id="a:2", type=EdgeType.MAPS_TO, provenance=_prov("ai-act", "2026"))
    res = validate_graph([n1, n2], [e])
    assert not res.ok
    assert any("intra-référentiel" in err for err in res.errors)


def test_validate_graph_rejects_subclass_cycle():
    n1 = NodeBase(id="c:1", label_fr="C1", family=Family.SYSTEME_IA, kind="Model", provenance=_prov())
    n2 = NodeBase(id="c:2", label_fr="C2", family=Family.SYSTEME_IA, kind="Model", provenance=_prov())
    e1 = EdgeBase(source_id="c:1", target_id="c:2", type=EdgeType.SUBCLASS_OF, provenance=_prov())
    e2 = EdgeBase(source_id="c:2", target_id="c:1", type=EdgeType.SUBCLASS_OF, provenance=_prov())
    res = validate_graph([n1, n2], [e1, e2])
    assert not res.ok
    assert any("Cycle SUBCLASS_OF" in err for err in res.errors)


def test_validate_graph_r4_literal_quote():
    n1 = NodeBase(id="n:1", label_fr="Norm", family=Family.ELEMENT, kind="Norm", force="Obligation légale", authority="UE", text="Providers shall ensure...", provenance=_prov())
    n2 = NodeBase(id="r:1", label_fr="Fournisseur", family=Family.ACTEUR, kind="Role", role_label="Fournisseur", role_description="Fournisseur au sens AI Act", source_authority="AI Act", provenance=_prov())
    ev_ok = Evidence(source_id="ai-act", version="2024-1689", locator="Art. 16", quote="Providers shall ensure")
    ev_bad = Evidence(source_id="ai-act", version="2024-1689", locator="Art. 16", quote="fake quote not in text")
    raw = {("ai-act", "2024-1689"): "Article 16: Providers   shall   ensure compliance."}

    e_ok = EdgeBase(source_id="n:1", target_id="r:1", type=EdgeType.IMPOSES_ON, detection_method="explicit_text", provenance=_prov(asserted_by=AssertedBy.RULE, evidence=[ev_ok]))
    assert validate_graph([n1, n2], [e_ok], raw_texts=raw).ok

    e_bad = EdgeBase(source_id="n:1", target_id="r:1", type=EdgeType.IMPOSES_ON, detection_method="explicit_text", provenance=_prov(asserted_by=AssertedBy.RULE, evidence=[ev_bad]))
    res_bad = validate_graph([n1, n2], [e_bad], raw_texts=raw)
    assert not res_bad.ok
    assert any("introuvable littéralement" in err for err in res_bad.errors)
