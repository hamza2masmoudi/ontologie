# tests/unit/test_models.py
# Tests unitaires modèles Pydantic

import pytest
from datetime import datetime
from cartographe.models import (
    NodeBase, EdgeBase, Provenance, Evidence,
    Family, ElementKind, ReviewStatus, AssertedBy, EdgeType,
    AnalyzeRequest, AnalyzeOptions,
)


def test_provenance_defaults():
    prov = Provenance(
        source_id="test",
        source_version="1.0",
        source_ref="Art. 1",
        source_url="https://example.com",
    )
    assert prov.asserted_by == AssertedBy.SOURCE
    assert prov.confidence == 1.0
    assert prov.review_status == ReviewStatus.UNREVIEWED
    assert isinstance(prov.retrieved_at, datetime)


def test_evidence_quote_max_25_words():
    # OK: 10 mots
    ev = Evidence(source_id="s", version="1", locator="Art. 1", quote="ceci est une citation valide de dix mots exactement ici")
    assert len(ev.quote.split()) == 10

    # KO: 26 mots
    with pytest.raises(ValueError):
        Evidence(source_id="s", version="1", locator="Art. 1", quote=" ".join(["mot"] * 26))


def test_node_base_minimal():
    node = NodeBase(
        id="concept:Element:Provision",
        label_fr="Disposition",
        family=Family.ELEMENT,
        kind="Provision",
        provenance=Provenance(
            source_id="terminologie-v0.1",
            source_version="0.1",
            source_ref="§4",
            source_url="https://example.com",
        ),
    )
    assert node.id == "concept:Element:Provision"
    assert node.family == Family.ELEMENT
    assert node.kind == "Provision"


def test_edge_base():
    edge = EdgeBase(
        source_id="ai-act:2024-1689:art-5",
        target_id="concept:VoletAttaque:ProhibitedUse",
        type=EdgeType.PART_OF,
        provenance=Provenance(
            source_id="ai-act",
            source_version="2024-1689",
            source_ref="Art. 5",
            source_url="https://eur-lex.europa.eu",
        ),
    )
    assert edge.type == EdgeType.PART_OF


def test_analyze_request():
    req = AnalyzeRequest(text="Test analysis", options=AnalyzeOptions(depth=2))
    assert req.text == "Test analysis"
    assert req.options.depth == 2


def test_analyze_options_defaults():
    opts = AnalyzeOptions()
    assert opts.depth == 2
    assert opts.include_unreviewed is False
    assert opts.language == "fr"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])