# src/cartographe/repo/neo4j_repo.py
# Implémentation Neo4j de GraphRepo — production
# Utilise execute_read (requêtes paramétrées) pour le chemin applicatif

from datetime import datetime
from typing import Any, Literal
from neo4j import AsyncGraphDatabase, AsyncDriver, AsyncSession
from neo4j.exceptions import Neo4jError
from cartographe.models import (
    NodeBase, EdgeBase, Family, EdgeType, Provenance, Evidence,
    LifecyclePhase, ReviewStatus, AssertedBy
)
from cartographe.repo.base import GraphRepo, GraphRepoError, NodeNotFoundError, ConstraintViolationError


class Neo4jRepo(GraphRepo):
    def __init__(self, uri: str, user: str, password: str):
        self._driver: AsyncDriver | None = None
        self._uri = uri
        self._user = user
        self._password = password

    async def connect(self) -> None:
        self._driver = AsyncGraphDatabase.driver(
            self._uri,
            auth=(self._user, self._password),
            max_connection_lifetime=30 * 60,
            max_connection_pool_size=50,
        )
        await self._driver.verify_connectivity()
        await self.ensure_constraints_and_indexes()

    async def close(self) -> None:
        if self._driver:
            await self._driver.close()
            self._driver = None

    async def health_check(self) -> bool:
        try:
            if not self._driver:
                return False
            async with self._driver.session() as session:
                await session.run("RETURN 1")
            return True
        except Exception:
            return False

    def _session(self) -> AsyncSession:
        if not self._driver:
            raise GraphRepoError("Driver not connected")
        return self._driver.session()

    # ===== CONTRAINTES & INDEX =====

    async def ensure_constraints_and_indexes(self) -> None:
        constraints_and_indexes = [
            # Contraintes d'unicité sur id
            "CREATE CONSTRAINT node_id_unique IF NOT EXISTS FOR (n:Node) REQUIRE n.id IS UNIQUE",
            # Index fulltext sur label, aliases, definition, text
            "CREATE FULLTEXT INDEX node_fulltext IF NOT EXISTS FOR (n:Node) ON EACH [n.label_fr, n.label_en, n.aliases, n.definition, n.text]",
            # Index sur family + kind pour comptages rapides
            "CREATE INDEX node_family_kind IF NOT EXISTS FOR (n:Node) ON (n.family, n.kind)",
            # Index sur source_id + version pour verify/stats
            "CREATE INDEX node_source_version IF NOT EXISTS FOR (n:Node) ON (n.source_id, n.source_version)",
            # Index sur review_status
            "CREATE INDEX node_review_status IF NOT EXISTS FOR (n:Node) ON (n.review_status)",
            # Index vectoriel (nécessite Neo4j 5.13+ avec vecteurs)
            # "CREATE VECTOR INDEX node_embedding IF NOT EXISTS FOR (n:Node) ON (n.embedding) OPTIONS {indexConfig: {`vector.dimensions`: 1024, `vector.similarity_function`: 'cosine'}}",
        ]
        async with self._session() as session:
            for stmt in constraints_and_indexes:
                try:
                    await session.run(stmt)
                except Neo4jError as e:
                    if "already exists" not in str(e).lower():
                        raise

    async def drop_all_indexes(self) -> None:
        async with self._session() as session:
            # Récupérer et supprimer tous les index/contraintes personnalisés
            result = await session.run("SHOW INDEXES YIELD name WHERE name STARTS WITH 'node_' RETURN name")
            async for record in result:
                await session.run(f"DROP INDEX {record['name']} IF EXISTS")
            result = await session.run("SHOW CONSTRAINTS YIELD name WHERE name STARTS WITH 'node_' RETURN name")
            async for record in result:
                await session.run(f"DROP CONSTRAINT {record['name']} IF EXISTS")

    # ===== HELPERS SÉRIALISATION =====

    def _node_to_params(self, node: NodeBase) -> dict[str, Any]:
        """Convertit un NodeBase en paramètres Cypher."""
        prov = node.provenance
        return {
            "id": node.id,
            "family": node.family.value,
            "kind": node.kind,
            "label_fr": node.label_fr,
            "label_en": node.label_en,
            "aliases": node.aliases,
            "definition": node.definition,
            "text": node.text,
            "source_id": prov.source_id,
            "source_version": prov.source_version,
            "source_ref": prov.source_ref,
            "source_url": prov.source_url,
            "retrieved_at": prov.retrieved_at.isoformat() if isinstance(prov.retrieved_at, datetime) else prov.retrieved_at,
            "asserted_by": prov.asserted_by.value,
            "confidence": prov.confidence,
            "review_status": prov.review_status.value,
            "valid_from": prov.valid_from,
            "valid_to": prov.valid_to,
            "evidence": [e.model_dump() for e in prov.evidence],
            # Propriétés spécifiques
            "number": node.number,
            "title": node.title,
            "force": node.force.value if node.force else None,
            "authority": node.authority,
            "subject": node.subject,
            "object": node.object,
            "condition": node.condition,
            "exception": node.exception,
            "name": node.name,
            "legal_form": node.legal_form,
            "identifier": node.identifier,
            "entity_type": node.entity_type,
            "role_label": node.role_label,
            "role_description": node.role_description,
            "source_authority": node.source_authority,
            "description": node.description,
            "intended_use": node.intended_use,
            "autonomy_level": node.autonomy_level,
            "model_type": node.model_type,
            "modality": node.modality,
            "app_type": node.app_type,
            "planning_capability": node.planning_capability,
            "tool_use": node.tool_use,
            "memory": node.memory,
            "role_in_lifecycle": node.role_in_lifecycle,
            "sensitivity_schema": node.sensitivity_schema,
            "sensitivity_level": node.sensitivity_level,
            "context": node.context,
            "sector": node.sector,
            "risk_class_label": node.risk_class_label,
            "article": node.article,
            "defeasible": node.defeasible,
            "tactic_name": node.tactic_name,
            "technique_name": node.technique_name,
            "platform": node.platform,
            "lifecycle_phase_attack": node.lifecycle_phase_attack.value if node.lifecycle_phase_attack else None,
            "is_subtechnique": node.is_subtechnique,
            "vulnerability_name": node.vulnerability_name,
            "cwe_id": node.cwe_id,
            "harm_name": node.harm_name,
            "severity": node.severity,
            "risk_scenario_name": node.risk_scenario_name,
            "gravity": node.gravity,
            "likelihood": node.likelihood,
            "risk_level": node.risk_level,
            "prohibited_use_name": node.prohibited_use_name,
            "prohibited_article": node.prohibited_article,
            "incident_name": node.incident_name,
            "incident_gravity": node.incident_gravity,
            "incident_date": node.incident_date,
            "source_case_study": node.source_case_study,
            "control_objective_name": node.control_objective_name,
            "framework": node.framework,
            "impl_type": node.impl_type,
            "evidence_name": node.evidence_name,
            "evidence_format": node.evidence_format,
            "sanction_name": node.sanction_name,
            "max_amount_eur": node.max_amount_eur,
            "max_turnover_percent": node.max_turnover_percent,
            "sanction_target": node.sanction_target,
            "sanction_article": node.sanction_article,
            "milestone_name": node.milestone_name,
            "milestone_date": node.milestone_date,
            "regulation": node.regulation,
            "milestone_type": node.milestone_type,
            "exception_name": node.exception_name,
            "exception_condition": node.exception_condition,
            "exception_defeasible": node.exception_defeasible,
            "kri_name": node.kri_name,
            "kri_metric": node.kri_metric,
            "kri_threshold": node.kri_threshold,
            "risk_acceptance_name": node.risk_acceptance_name,
            "residual_risk_level": node.residual_risk_level,
            "approver": node.approver,
            "acceptance_date": node.acceptance_date,
            "finding_name": node.finding_name,
            "finding_severity": node.finding_severity,
            "finding_status": node.finding_status,
            "lifecycle_phase": node.lifecycle_phase.value if node.lifecycle_phase else None,
            "platforms": node.platforms,
        }

    def _edge_to_params(self, edge: EdgeBase) -> dict[str, Any]:
        prov = edge.provenance
        return {
            "source_id": edge.source_id,
            "target_id": edge.target_id,
            "type": edge.type.value,
            "source_id_prov": prov.source_id,
            "source_version": prov.source_version,
            "source_ref": prov.source_ref,
            "source_url": prov.source_url,
            "retrieved_at": prov.retrieved_at.isoformat() if isinstance(prov.retrieved_at, datetime) else prov.retrieved_at,
            "asserted_by": prov.asserted_by.value,
            "confidence": prov.confidence,
            "review_status": prov.review_status.value,
            "valid_from": prov.valid_from,
            "valid_to": prov.valid_to,
            "evidence": [e.model_dump() for e in prov.evidence],
            # Attributs spécifiques
            "part_type": edge.part_type,
            "modality_marker": edge.modality_marker,
            "detection_method": edge.detection_method,
            "applicability_level": edge.applicability_level,
            "applies_condition": edge.applies_condition,
            "targeting_method": edge.targeting_method,
            "requirement_strength": edge.requirement_strength,
            "coverage": edge.coverage,
            "mitigation_type": edge.mitigation_type,
            "effectiveness": edge.effectiveness,
            "exploit_method": edge.exploit_method,
            "causal_link": edge.causal_link,
            "case_study_id": edge.case_study_id,
            "evidence_role": edge.evidence_role,
            "article_reference": edge.article_reference,
            "parsed_from_text": edge.parsed_from_text,
            "exception_condition": edge.exception_condition,
            "exception_defeasible": edge.exception_defeasible,
            "qualifies_article": edge.qualifies_article,
            "qualifies_condition": edge.qualifies_condition,
            "qualifies_defeasible": edge.qualifies_defeasible,
            "derivation_type": edge.derivation_type,
            "modification_type": edge.modification_type,
            "modifies_valid_from": edge.modifies_valid_from,
            "modifies_valid_to": edge.modifies_valid_to,
            "milestone_type": edge.milestone_type,
            "map_relation": edge.map_relation.value if edge.map_relation else None,
            "rationale": edge.rationale,
            "supersession_type": edge.supersession_type,
        }

    def _record_to_node(self, record: dict) -> NodeBase:
        """Convertit un enregistrement Neo4j en NodeBase."""
        # Reconstruction provenance
        prov = Provenance(
            source_id=record.get("source_id", ""),
            source_version=record.get("source_version", ""),
            source_ref=record.get("source_ref", ""),
            source_url=record.get("source_url", ""),
            retrieved_at=record.get("retrieved_at", datetime.utcnow().isoformat()),
            asserted_by=AssertedBy(record.get("asserted_by", "source")),
            confidence=record.get("confidence", 1.0),
            review_status=ReviewStatus(record.get("review_status", "unreviewed")),
            valid_from=record.get("valid_from"),
            valid_to=record.get("valid_to"),
            evidence=[Evidence(**e) for e in record.get("evidence", [])],
        )

        return NodeBase(
            id=record["id"],
            family=Family(record["family"]),
            kind=record["kind"],
            label_fr=record["label_fr"],
            label_en=record.get("label_en"),
            aliases=record.get("aliases", []),
            definition=record.get("definition"),
            text=record.get("text"),
            provenance=prov,
            # Propriétés spécifiques (toutes optionnelles)
            number=record.get("number"),
            title=record.get("title"),
            force=record.get("force"),
            authority=record.get("authority"),
            subject=record.get("subject"),
            object=record.get("object"),
            condition=record.get("condition"),
            exception=record.get("exception"),
            name=record.get("name"),
            legal_form=record.get("legal_form"),
            identifier=record.get("identifier"),
            entity_type=record.get("entity_type"),
            role_label=record.get("role_label"),
            role_description=record.get("role_description"),
            source_authority=record.get("source_authority"),
            description=record.get("description"),
            intended_use=record.get("intended_use"),
            autonomy_level=record.get("autonomy_level"),
            model_type=record.get("model_type"),
            modality=record.get("modality"),
            app_type=record.get("app_type"),
            planning_capability=record.get("planning_capability"),
            tool_use=record.get("tool_use"),
            memory=record.get("memory"),
            role_in_lifecycle=record.get("role_in_lifecycle"),
            sensitivity_schema=record.get("sensitivity_schema"),
            sensitivity_level=record.get("sensitivity_level"),
            context=record.get("context"),
            sector=record.get("sector"),
            risk_class_label=record.get("risk_class_label"),
            article=record.get("article"),
            defeasible=record.get("defeasible"),
            tactic_name=record.get("tactic_name"),
            technique_name=record.get("technique_name"),
            platform=record.get("platform"),
            lifecycle_phase_attack=LifecyclePhase(record["lifecycle_phase_attack"]) if record.get("lifecycle_phase_attack") else None,
            is_subtechnique=record.get("is_subtechnique"),
            vulnerability_name=record.get("vulnerability_name"),
            cwe_id=record.get("cwe_id"),
            harm_name=record.get("harm_name"),
            severity=record.get("severity"),
            risk_scenario_name=record.get("risk_scenario_name"),
            gravity=record.get("gravity"),
            likelihood=record.get("likelihood"),
            risk_level=record.get("risk_level"),
            prohibited_use_name=record.get("prohibited_use_name"),
            prohibited_article=record.get("prohibited_article"),
            incident_name=record.get("incident_name"),
            incident_gravity=record.get("incident_gravity"),
            incident_date=record.get("incident_date"),
            source_case_study=record.get("source_case_study"),
            control_objective_name=record.get("control_objective_name"),
            framework=record.get("framework"),
            impl_type=record.get("impl_type"),
            evidence_name=record.get("evidence_name"),
            evidence_format=record.get("evidence_format"),
            sanction_name=record.get("sanction_name"),
            max_amount_eur=record.get("max_amount_eur"),
            max_turnover_percent=record.get("max_turnover_percent"),
            sanction_target=record.get("sanction_target"),
            sanction_article=record.get("sanction_article"),
            milestone_name=record.get("milestone_name"),
            milestone_date=record.get("milestone_date"),
            regulation=record.get("regulation"),
            milestone_type=record.get("milestone_type"),
            exception_name=record.get("exception_name"),
            exception_condition=record.get("exception_condition"),
            exception_defeasible=record.get("exception_defeasible"),
            kri_name=record.get("kri_name"),
            kri_metric=record.get("kri_metric"),
            kri_threshold=record.get("kri_threshold"),
            risk_acceptance_name=record.get("risk_acceptance_name"),
            residual_risk_level=record.get("residual_risk_level"),
            approver=record.get("approver"),
            acceptance_date=record.get("acceptance_date"),
            finding_name=record.get("finding_name"),
            finding_severity=record.get("finding_severity"),
            finding_status=record.get("finding_status"),
            lifecycle_phase=LifecyclePhase(record["lifecycle_phase"]) if record.get("lifecycle_phase") else None,
            platforms=record.get("platforms", []),
        )

    def _record_to_edge(self, record: dict) -> EdgeBase:
        prov = Provenance(
            source_id=record.get("source_id_prov", ""),
            source_version=record.get("source_version", ""),
            source_ref=record.get("source_ref", ""),
            source_url=record.get("source_url", ""),
            retrieved_at=record.get("retrieved_at", datetime.utcnow().isoformat()),
            asserted_by=AssertedBy(record.get("asserted_by", "source")),
            confidence=record.get("confidence", 1.0),
            review_status=ReviewStatus(record.get("review_status", "unreviewed")),
            valid_from=record.get("valid_from"),
            valid_to=record.get("valid_to"),
            evidence=[Evidence(**e) for e in record.get("evidence", [])],
        )

        return EdgeBase(
            source_id=record["source_id"],
            target_id=record["target_id"],
            type=EdgeType(record["type"]),
            provenance=prov,
            part_type=record.get("part_type"),
            modality_marker=record.get("modality_marker"),
            detection_method=record.get("detection_method"),
            applicability_level=record.get("applicability_level"),
            applies_condition=record.get("applies_condition"),
            targeting_method=record.get("targeting_method"),
            requirement_strength=record.get("requirement_strength"),
            coverage=record.get("coverage"),
            mitigation_type=record.get("mitigation_type"),
            effectiveness=record.get("effectiveness"),
            exploit_method=record.get("exploit_method"),
            causal_link=record.get("causal_link"),
            case_study_id=record.get("case_study_id"),
            evidence_role=record.get("evidence_role"),
            article_reference=record.get("article_reference"),
            parsed_from_text=record.get("parsed_from_text", True),
            exception_condition=record.get("exception_condition"),
            exception_defeasible=record.get("exception_defeasible", True),
            qualifies_article=record.get("qualifies_article"),
            qualifies_condition=record.get("qualifies_condition"),
            qualifies_defeasible=record.get("qualifies_defeasible", False),
            derivation_type=record.get("derivation_type"),
            modification_type=record.get("modification_type"),
            modifies_valid_from=record.get("modifies_valid_from"),
            modifies_valid_to=record.get("modifies_valid_to"),
            milestone_type=record.get("milestone_type"),
            map_relation=record.get("map_relation"),
            rationale=record.get("rationale"),
            supersession_type=record.get("supersession_type"),
        )

    # ===== LECTURES =====

    async def get_node(self, node_id: str) -> NodeBase | None:
        query = "MATCH (n:Node {id: $id}) RETURN n"
        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(query, id=node_id))
            record = await result.single()
            if record:
                return self._record_to_node(dict(record["n"]))
            return None

    async def get_neighbors(
        self,
        node_id: str,
        edge_types: list[EdgeType] | None = None,
        direction: Literal["outgoing", "incoming", "both"] = "both",
        target_families: list[Family] | None = None,
        target_kinds: list[str] | None = None,
        limit: int = 100,
    ) -> list[tuple[EdgeBase, NodeBase]]:
        # Construction dynamique de la requête
        rel_pattern = ""
        if edge_types:
            types_str = "|".join([t.value for t in edge_types])
            rel_pattern = f":{types_str}"

        dir_pattern = ""
        if direction == "outgoing":
            dir_pattern = "-[]->"
        elif direction == "incoming":
            dir_pattern = "<-[]-"
        else:
            dir_pattern = "-[]-"

        where_clauses = []
        params = {"id": node_id, "limit": limit}

        if target_families:
            families_str = ",".join([f"'{f.value}'" for f in target_families])
            where_clauses.append(f"n.family IN [{families_str}]")

        if target_kinds:
            kinds_str = ",".join([f"'{k}'" for k in target_kinds])
            where_clauses.append(f"n.kind IN [{kinds_str}]")

        where_sql = " AND ".join(where_clauses) if where_clauses else "true"

        query = f"""
        MATCH (source:Node {{id: $id}}){dir_pattern}(n:Node)
        WHERE {where_sql}
        RETURN n, type(r) as rel_type, r
        LIMIT $limit
        """

        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(query, **params))
            neighbors = []
            async for record in result:
                node = self._record_to_node(dict(record["n"]))
                edge_data = dict(record["r"])
                edge_data["source_id"] = node_id if direction != "incoming" else record["n"]["id"]
                edge_data["target_id"] = record["n"]["id"] if direction != "incoming" else node_id
                edge = self._record_to_edge(edge_data)
                neighbors.append((edge, node))
            return neighbors

    async def get_ancestors_subclass_of(
        self,
        node_id: str,
        max_depth: int = 10,
    ) -> list[NodeBase]:
        query = """
        MATCH path = (n:Node {id: $id})-[:SUBCLASS_OF*1..$max_depth]->(ancestor:Node)
        RETURN DISTINCT ancestor
        ORDER BY length(path)
        """
        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(query, id=node_id, max_depth=max_depth))
            ancestors = []
            async for record in result:
                ancestors.append(self._record_to_node(dict(record["ancestor"])))
            return ancestors

    async def fulltext_search(
        self,
        query: str,
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        where_clauses = []
        params = {"query": query, "limit": limit}

        if families:
            families_str = ",".join([f"'{f.value}'" for f in families])
            where_clauses.append(f"node.family IN [{families_str}]")

        if kinds:
            kinds_str = ",".join([f"'{k}'" for k in kinds])
            where_clauses.append(f"node.kind IN [{kinds_str}]")

        where_sql = " AND ".join(where_clauses) if where_clauses else "true"

        cypher = f"""
        CALL db.index.fulltext.queryNodes('node_fulltext', $query)
        YIELD node, score
        WHERE {where_sql}
        RETURN node, score
        LIMIT $limit
        """

        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(cypher, **params))
            hits = []
            async for record in result:
                node = self._record_to_node(dict(record["node"]))
                hits.append((node, record["score"]))
            return hits

    async def vector_search(
        self,
        embedding: list[float],
        families: list[Family] | None = None,
        kinds: list[str] | None = None,
        limit: int = 20,
    ) -> list[tuple[NodeBase, float]]:
        # Nécessite index vectoriel Neo4j 5.13+
        # Pour l'instant, retourne liste vide (repli lexical)
        return []

    async def count_nodes(
        self,
        family: Family | None = None,
        kind: str | None = None,
        source_id: str | None = None,
    ) -> int:
        where_clauses = []
        params = {}

        if family:
            where_clauses.append("n.family = $family")
            params["family"] = family.value
        if kind:
            where_clauses.append("n.kind = $kind")
            params["kind"] = kind
        if source_id:
            where_clauses.append("n.source_id = $source_id")
            params["source_id"] = source_id

        where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        query = f"MATCH (n:Node) {where_sql} RETURN count(n) as count"

        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(query, **params))
            record = await result.single()
            return record["count"] if record else 0

    async def count_edges(
        self,
        edge_type: EdgeType | None = None,
        source_id: str | None = None,
    ) -> int:
        where_clauses = []
        params = {}

        if edge_type:
            where_clauses.append("type(r) = $edge_type")
            params["edge_type"] = edge_type.value
        if source_id:
            where_clauses.append("r.source_id_prov = $source_id")
            params["source_id"] = source_id

        where_sql = "WHERE " + " AND ".join(where_clauses) if where_clauses else ""
        query = f"MATCH ()-[r]->() {where_sql} RETURN count(r) as count"

        async with self._session() as session:
            result = await session.execute_read(lambda tx: tx.run(query, **params))
            record = await result.single()
            return record["count"] if record else 0

    # ===== ÉCRITURES =====

    async def create_node(self, node: NodeBase) -> None:
        params = self._node_to_params(node)
        labels = f":Node:{params['family']}:{params['kind']}"

        # Construction SET dynamique pour toutes les propriétés
        set_clauses = []
        for key, value in params.items():
            if value is not None and key not in ("family", "kind"):
                set_clauses.append(f"n.{key} = ${key}")

        query = f"""
        MERGE (n:Node {{id: $id}})
        SET n.family = $family, n.kind = $kind
        {", ".join(set_clauses) if set_clauses else ""}
        """

        async with self._session() as session:
            try:
                await session.execute_write(lambda tx: tx.run(query, **params))
            except Neo4jError as e:
                if "ConstraintValidationFailed" in str(e):
                    raise ConstraintViolationError(f"Node ID already exists: {node.id}")
                raise

    async def create_nodes_batch(self, nodes: list[NodeBase]) -> None:
        # Utilise UNWIND pour batch insert
        params_list = [self._node_to_params(n) for n in nodes]
        query = """
        UNWIND $nodes as node
        MERGE (n:Node {id: node.id})
        SET n += node
        """
        async with self._session() as session:
            await session.execute_write(lambda tx: tx.run(query, nodes=params_list))

    async def create_edge(self, edge: EdgeBase) -> None:
        params = self._edge_to_params(edge)
        query = f"""
        MATCH (source:Node {{id: $source_id}}), (target:Node {{id: $target_id}})
        MERGE (source)-[r:{params['type']}]->(target)
        SET r += $props
        """
        # Séparer les props d'arête
        props = {k: v for k, v in params.items() if k not in ("source_id", "target_id", "type")}

        async with self._session() as session:
            await session.execute_write(lambda tx: tx.run(query, source_id=params["source_id"], target_id=params["target_id"], props=props))

    async def create_edges_batch(self, edges: list[EdgeBase]) -> None:
        params_list = [self._edge_to_params(e) for e in edges]
        query = """
        UNWIND $edges as edge
        MATCH (source:Node {id: edge.source_id}), (target:Node {id: edge.target_id})
        MERGE (source)-[r:REL]->(target)
        SET r = edge.props, r.type = edge.type
        """
        # Note: Neo4j ne supporte pas type de relation dynamique dans UNWIND facilement
        # On fait par type de relation groupé
        from collections import defaultdict
        by_type = defaultdict(list)
        for e in edges:
            by_type[e.type.value].append(e)

        async with self._session() as session:
            for rel_type, rel_edges in by_type.items():
                rel_params = [self._edge_to_params(e) for e in rel_edges]
                rel_query = f"""
                UNWIND $edges as edge
                MATCH (source:Node {{id: edge.source_id}}), (target:Node {{id: edge.target_id}})
                MERGE (source)-[r:{rel_type}]->(target)
                SET r = edge.props
                """
                await session.execute_write(lambda tx: tx.run(rel_query, edges=rel_params))

    async def delete_all(self) -> None:
        async with self._session() as session:
            await session.execute_write(lambda tx: tx.run("MATCH (n) DETACH DELETE n"))