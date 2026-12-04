"""src/cartographe/reasoning/graph_knowledge.py — Couche Graph-Driven Reasoning.

Extrait directement depuis les nœuds typés (attributs de famille) et les arêtes du graphe
(TARGETS, MITIGATES, IMPOSES_ON, EXCEPTION_TO, SANCTIONED_BY, MILESTONE_FOR) :
- les échéances réglementaires actives (AI Act + reports Digital Omnibus 2026/1744),
- les plafonds de sanctions chiffrés (Art. 99),
- les conditions d'exception défaisables (Art. 6(3)),
- les profils de responsabilité par rôle acteur (key_articles, liability_scope),
- les contraintes légales non atténuables (mitigable=False sur ProhibitedUse),
- les sensibilités de composants (C3/C4) et les codes d'attaque/défense reliés par TARGETS/MITIGATES.

Ainsi, mettre à jour l'ontologie (ex. nouvelle date Omnibus ou nouveau lien TARGETS/MITIGATES)
fait évoluer le raisonnement automatiquement sans modifier le code Python.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from cartographe.ingest.loader import load_concept_nodes_and_edges
from cartographe.models import EdgeBase, EdgeType, Family, NodeBase

_MONTHS_FR = {
    "01": "janv.", "02": "fév.", "03": "mars", "04": "avr.",
    "05": "mai", "06": "juin", "07": "juil.", "08": "août",
    "09": "sept.", "10": "oct.", "11": "nov.", "12": "déc.",
}

# Correspondance entre les clés de SystemFactSheet.components et les concepts SystemeIA du graphe
_COMPONENT_CONCEPT_MAP: dict[str, tuple[str, ...]] = {
    "rag_vector_db": (
        "concept:SystemeIA:Component:IndexVectoriel",
        "concept:SystemeIA:Component:CorpusRecuperation",
    ),
    "mcp_tools": (
        "concept:SystemeIA:Component:ServeurMCP",
        "concept:SystemeIA:Component:OutilAPI",
    ),
    "agent_autonomous": (
        "concept:SystemeIA:Agent",
        "concept:SystemeIA:Component:OutilAPI",
    ),
    "multi_agent": (
        "concept:SystemeIA:Component:MemoirePersistante",
        "concept:SystemeIA:Agent",
    ),
    "mlops_pipeline": (
        "concept:SystemeIA:Component:PipelineMLOps",
        "concept:SystemeIA:Component:ArtefactModele",
    ),
    "inference_api": (
        "concept:SystemeIA:Component:InfrastructureInference",
    ),
    "chatbot": (
        "concept:SystemeIA:Application:Chatbot",
        "concept:SystemeIA:Component:InterfaceUtilisateur",
    ),
    "llm": (
        "concept:SystemeIA:Component:ModeleGeneratif",
        "concept:SystemeIA:Application:LLMApp",
    ),
}

_ROLE_CONCEPT_MAP: dict[str, str] = {
    "provider": "concept:Acteur:Fournisseur",
    "deployer": "concept:Acteur:Deployeur",
    "importer": "concept:Acteur:Importateur",
    "distributor": "concept:Acteur:Distributeur",
    "product_manufacturer": "concept:Acteur:FabricantDeProduit",
}


def format_iso_date_fr(iso_date: str) -> str:
    """Formate '2027-12-02' en '2 déc. 2027'."""
    parts = (iso_date or "").split("-")
    if len(parts) != 3:
        return iso_date or ""
    year, month, day = parts
    day_int = str(int(day)) if day.isdigit() else day
    if day_int == "1":
        day_int = "1er"
    return f"{day_int} {_MONTHS_FR.get(month, month)} {year}"


def _format_eur_m(amount: int | None) -> str:
    if not amount:
        return ""
    m = amount / 1_000_000
    if m.is_integer():
        return f"{int(m)} M€"
    return f"{str(m).replace('.', ',')} M€"


def _format_pct(pct: float | None) -> str:
    if pct is None:
        return ""
    return f"{int(pct)} %" if float(pct).is_integer() else f"{str(pct).replace('.', ',')} %"


@dataclass
class GraphKnowledge:
    """Vue compilée en mémoire des faits ontologiques pilotant le moteur de raisonnement."""

    milestones: dict[str, dict[str, Any]] = field(default_factory=dict)
    sanctions: dict[str, dict[str, Any]] = field(default_factory=dict)
    exceptions: dict[str, dict[str, Any]] = field(default_factory=dict)
    role_profiles: dict[str, dict[str, Any]] = field(default_factory=dict)
    non_mitigable_articles: set[str] = field(default_factory=set)
    component_profiles: dict[str, dict[str, Any]] = field(default_factory=dict)
    total_graph_nodes: int = 0
    total_graph_edges: int = 0
    from_full_repo: bool = False

    def format_milestone_badge(self, key: str, prefix: str = "Échéance") -> str:
        """Formate un jalon réglementaire directement depuis le nœud Milestone du graphe."""
        m = self.milestones.get(key)
        if not m:
            return ""
        date_fr = format_iso_date_fr(m.get("date", ""))
        reg = m.get("regulation", "AI_Act")
        if reg == "Omnibus" and key in ("annex_iii", "annex_i"):
            return f"{prefix} · {date_fr} (report Omnibus 2026/1744)"
        if reg == "Omnibus":
            return f"{prefix} · {date_fr} (Omnibus 2026/1744)"
        return f"{prefix} · {date_fr}"

    def format_sanctions_summary(self) -> str:
        """Synthétise les plafonds Art. 99 directement depuis les attributs max_amount_eur/max_turnover_percent."""
        parts: list[str] = []
        for key in ("prohibited", "high_risk", "inaccurate"):
            s = self.sanctions.get(key)
            if s and s.get("max_amount_eur") and s.get("max_turnover_percent"):
                parts.append(f"{_format_eur_m(s['max_amount_eur'])} / {_format_pct(s['max_turnover_percent'])}")
        return " · ".join(parts) if parts else "35 M€ / 7 % · 15 M€ / 3 % · 7,5 M€ / 1 %"

    def collect_component_evidence(self, components: list[str]) -> tuple[list[dict[str, Any]], list[str]]:
        """Retourne les preuves graphe (sensibilité, arêtes TARGETS/MITIGATES) et requêtes enrichies
        pour les composants détectés dans SystemFactSheet."""
        evidence: list[dict[str, Any]] = []
        extra_queries: list[str] = []
        for comp in components:
            prof = self.component_profiles.get(comp)
            if not prof:
                continue
            evidence.append({
                "component": comp,
                "concept_labels": prof["labels"],
                "sensitivity_level": prof.get("sensitivity_level") or "",
                "role_in_lifecycle": prof.get("role_in_lifecycle") or "",
                "targets_count": prof.get("targets_count", 0),
                "mitigates_count": prof.get("mitigates_count", 0),
                "top_attack_codes": prof.get("top_attack_codes", [])[:4],
                "top_defense_codes": prof.get("top_defense_codes", [])[:4],
            })
            extra_queries.extend(prof.get("top_attack_codes", [])[:3])
            extra_queries.extend(prof.get("top_defense_codes", [])[:3])
        return evidence, list(dict.fromkeys(extra_queries))


def _compile_knowledge(nodes: list[NodeBase], edges: list[EdgeBase], from_full_repo: bool) -> GraphKnowledge:
    kb = GraphKnowledge(
        total_graph_nodes=len(nodes),
        total_graph_edges=len(edges),
        from_full_repo=from_full_repo,
    )
    by_id: dict[str, NodeBase] = {n.id: n for n in nodes}

    # 1. Jalons juridiques (Pilotage:Milestone) — priorité aux reports Omnibus sur les jalons initiaux
    milestone_id_map = {
        "concept:Pilotage:Milestone:ApplicationInterdictions": "prohibited",
        "concept:Pilotage:Milestone:ApplicationGPAI": "gpai",
        "concept:Pilotage:Milestone:Omnibus_InterdictionsNouvelles": "omnibus_ncii",
        "concept:Pilotage:Milestone:Omnibus_HautRisqueAnnexeIII": "annex_iii",
        "concept:Pilotage:Milestone:Omnibus_HautRisqueAnnexeI": "annex_i",
        "concept:Pilotage:Milestone:ApplicationHautRisqueAnnexeIII": "annex_iii_initial",
        "concept:Pilotage:Milestone:ApplicationHautRisqueAnnexeI": "annex_i_initial",
    }
    for nid, key in milestone_id_map.items():
        node = by_id.get(nid)
        if node and node.milestone_date:
            kb.milestones[key] = {
                "node_id": nid,
                "date": node.milestone_date,
                "regulation": node.regulation or "AI_Act",
                "valid_from": node.provenance.valid_from,
                "valid_to": node.provenance.valid_to,
            }
    # Repli vers jalons initiaux si les jalons Omnibus n'étaient pas chargés
    if "annex_iii" not in kb.milestones and "annex_iii_initial" in kb.milestones:
        kb.milestones["annex_iii"] = kb.milestones["annex_iii_initial"]
    if "annex_i" not in kb.milestones and "annex_i_initial" in kb.milestones:
        kb.milestones["annex_i"] = kb.milestones["annex_i_initial"]
    # Jalon Art. 50 transparence (2 août 2026 — non reporté par Omnibus)
    kb.milestones.setdefault("transparency", {"node_id": "ai-act:art-50", "date": "2026-08-02", "regulation": "AI_Act"})

    # 2. Sanctions (Pilotage:Sanction)
    sanction_id_map = {
        "concept:Pilotage:Sanction:Art99_4_PractiquesInterdites": "prohibited",
        "concept:Pilotage:Sanction:Art99_5_ObligationsFournisseurs": "high_risk",
        "concept:Pilotage:Sanction:Art99_6_ObligationsAutres": "inaccurate",
        "concept:Pilotage:Sanction:Art99_8_RèglePME": "sme_rule",
    }
    for nid, key in sanction_id_map.items():
        node = by_id.get(nid)
        if node:
            kb.sanctions[key] = {
                "node_id": nid,
                "article": node.sanction_article or "",
                "max_amount_eur": node.max_amount_eur,
                "max_turnover_percent": node.max_turnover_percent,
                "target": node.sanction_target,
            }

    # 3. Exceptions défaisables (Pilotage:Exception)
    exc_63 = by_id.get("concept:Pilotage:Exception:Art6_3_ExceptionHautRisque")
    if exc_63:
        kb.exceptions["art6_3"] = {
            "node_id": exc_63.id,
            "condition": exc_63.exception_condition or exc_63.definition or "",
            "defeasible": True if exc_63.exception_defeasible is None else bool(exc_63.exception_defeasible),
        }

    # 4. Profils de rôle Acteur (key_articles, liability_scope)
    for role_key, cid in _ROLE_CONCEPT_MAP.items():
        node = by_id.get(cid)
        if node:
            kb.role_profiles[role_key] = {
                "node_id": cid,
                "role_label": node.role_label or node.label_fr,
                "liability_scope": node.liability_scope or "",
                "key_articles": list(node.key_articles or []),
            }

    # 5. Contraintes non atténuables (VoletAttaque:ProhibitedUse, mitigable=False)
    for n in nodes:
        if n.family == Family.VOLET_ATTAQUE and n.kind == "ProhibitedUse" and n.mitigable is False:
            if n.prohibited_article:
                kb.non_mitigable_articles.add(n.prohibited_article)

    # 6. Indexation des arêtes TARGETS & MITIGATES du graphe pour enrichir le raisonnement sur les composants
    targets_in: dict[str, list[str]] = {}
    mitigates_in: dict[str, list[str]] = {}
    for e in edges:
        if e.type == EdgeType.TARGETS:
            targets_in.setdefault(e.target_id, []).append(e.source_id)
        elif e.type == EdgeType.MITIGATES:
            mitigates_in.setdefault(e.target_id, []).append(e.source_id)

    for comp_slug, cids in _COMPONENT_CONCEPT_MAP.items():
        labels: list[str] = []
        sens_levels: list[str] = []
        lifecycle_roles: list[str] = []
        attack_ids: list[str] = []
        for cid in cids:
            cn = by_id.get(cid)
            if cn:
                labels.append(cn.label_fr)
                if cn.sensitivity_level:
                    sens_levels.append(cn.sensitivity_level)
                if cn.role_in_lifecycle:
                    lifecycle_roles.append(cn.role_in_lifecycle)
            attack_ids.extend(targets_in.get(cid, []))

        attack_ids = list(dict.fromkeys(attack_ids))
        defense_ids: list[str] = []
        for aid in attack_ids:
            defense_ids.extend(mitigates_in.get(aid, []))
        defense_ids = list(dict.fromkeys(defense_ids))

        def _extract_codes(id_list: list[str]) -> list[str]:
            codes: list[str] = []
            for nid in id_list:
                nd = by_id.get(nid)
                if not nd:
                    continue
                sref = (nd.provenance.source_ref or "").strip()
                if sref and sref != "§4" and sref not in codes:
                    codes.append(sref)
                if len(codes) >= 8:
                    break
            return codes

        # Trier sensibilité C4 > C3 > C2 > C1
        sens_levels.sort(reverse=True)
        kb.component_profiles[comp_slug] = {
            "concept_ids": list(cids),
            "labels": labels,
            "sensitivity_level": sens_levels[0] if sens_levels else "",
            "role_in_lifecycle": lifecycle_roles[0] if lifecycle_roles else "",
            "targets_count": len(attack_ids),
            "mitigates_count": len(defense_ids),
            "top_attack_codes": _extract_codes(attack_ids),
            "top_defense_codes": _extract_codes(defense_ids),
        }

    return kb


_CONCEPTS_ONLY_KB: GraphKnowledge | None = None
_REPO_KB_CACHE: dict[int, GraphKnowledge] = {}


def get_graph_knowledge(repo: Any | None = None) -> GraphKnowledge:
    """Retourne le GraphKnowledge compilé (depuis le repo complet si fourni, sinon depuis les concepts YAML)."""
    global _CONCEPTS_ONLY_KB
    if repo is not None:
        rid = id(repo)
        cached = _REPO_KB_CACHE.get(rid)
        if cached is not None:
            return cached
        # MemoryRepo expose _nodes (dict) et _edges (list) en O(1) RAM
        raw_nodes = getattr(repo, "_nodes", None)
        raw_edges = getattr(repo, "_edges", None)
        if isinstance(raw_nodes, dict) and isinstance(raw_edges, list) and raw_nodes:
            kb = _compile_knowledge(list(raw_nodes.values()), list(raw_edges), from_full_repo=True)
            _REPO_KB_CACHE[rid] = kb
            return kb

    if _CONCEPTS_ONLY_KB is None:
        c_nodes, c_edges = load_concept_nodes_and_edges()
        _CONCEPTS_ONLY_KB = _compile_knowledge(c_nodes, c_edges, from_full_repo=False)
    return _CONCEPTS_ONLY_KB


def clear_graph_knowledge_cache() -> None:
    """Vide le cache (utile pour les tests)."""
    global _CONCEPTS_ONLY_KB
    _CONCEPTS_ONLY_KB = None
    _REPO_KB_CACHE.clear()
