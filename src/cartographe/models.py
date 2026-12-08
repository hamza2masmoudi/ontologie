# src/cartographe/models.py
# Modèles Pydantic pour nœuds, arêtes, API — source: ontology/schema/kinds.yaml, edges.yaml
# Provenance R3 sur TOUT nœud et arête

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, Field, field_validator
from typing import Optional, Literal


# ===== ENUMS =====

class Family(str, Enum):
    ELEMENT = "Element"
    ACTEUR = "Acteur"
    SYSTEME_IA = "SystemeIA"
    VOLET_ATTAQUE = "VoletAttaque"
    VOLET_DEFENSE = "VoletDefense"
    PILOTAGE = "Pilotage"


class ElementKind(str, Enum):
    PROVISION = "Provision"
    NORM = "Norm"
    METHOD = "Method"
    GUIDANCE = "Guidance"
    INTERNAL_REQUIREMENT = "InternalRequirement"
    AMENDING_ACT = "AmendingAct"


class ActeurKind(str, Enum):
    ENTITY = "Entity"
    ROLE = "Role"


class SystemeIAKind(str, Enum):
    AI_SYSTEM = "AISystem"
    MODEL = "Model"
    APPLICATION = "Application"
    AGENT = "Agent"
    COMPONENT = "Component"
    USE_CASE = "UseCase"
    RISK_CLASS = "RiskClass"


class VoletAttaqueKind(str, Enum):
    TACTIC = "Tactic"
    TECHNIQUE = "Technique"
    VULNERABILITY = "Vulnerability"
    HARM = "Harm"
    RISK_SCENARIO = "RiskScenario"
    PROHIBITED_USE = "ProhibitedUse"
    INCIDENT = "Incident"


class VoletDefenseKind(str, Enum):
    CONTROL_OBJECTIVE = "ControlObjective"
    CONTROL_IMPLEMENTATION = "ControlImplementation"
    EVIDENCE_TYPE = "EvidenceType"


class PilotageKind(str, Enum):
    SANCTION = "Sanction"
    MILESTONE = "Milestone"
    EXCEPTION = "Exception"
    KRI = "KRI"
    RISK_ACCEPTANCE = "RiskAcceptance"
    FINDING = "Finding"


class ForceNorme(str, Enum):
    OBLIGATION_LEGALE = "Obligation légale"
    EXIGENCE_CERTIFIABLE = "Exigence certifiable"
    EXIGENCE_INTERNE = "Exigence interne"
    RECOMMANDATION = "Recommandation"
    INFORMATION = "Information"


class AssertedBy(str, Enum):
    SOURCE = "source"
    RULE = "rule"
    LLM = "llm"
    HUMAN = "human"
    SPEC = "spec"


class ReviewStatus(str, Enum):
    VALIDATED = "validated"
    UNREVIEWED = "unreviewed"
    NEEDS_HUMAN_REVIEW = "needs_human_review"


class EdgeType(str, Enum):
    PART_OF = "PART_OF"
    SUBCLASS_OF = "SUBCLASS_OF"
    EXPRESSES = "EXPRESSES"
    IMPOSES_ON = "IMPOSES_ON"
    APPLIES_TO = "APPLIES_TO"
    TARGETS = "TARGETS"
    REQUIRES = "REQUIRES"
    ACHIEVES = "ACHIEVES"
    MITIGATES = "MITIGATES"
    EXPLOITS = "EXPLOITS"
    ACHIEVES_TACTIC = "ACHIEVES_TACTIC"
    CAUSES = "CAUSES"
    INSTANCE_OF = "INSTANCE_OF"
    EVIDENCED_BY = "EVIDENCED_BY"
    SANCTIONED_BY = "SANCTIONED_BY"
    EXCEPTION_TO = "EXCEPTION_TO"
    QUALIFIES_AS = "QUALIFIES_AS"
    DERIVED_FROM = "DERIVED_FROM"
    MODIFIES = "MODIFIES"
    MILESTONE_FOR = "MILESTONE_FOR"
    MAPS_TO = "MAPS_TO"
    SUPERSEDES = "SUPERSEDES"
    RENAMED_TO = "RENAMED_TO"
    EQUIVALENT_TO = "EQUIVALENT_TO"


class MapRelation(str, Enum):
    EQUAL = "equal"
    SUBSET = "subset"
    SUPERSET = "superset"
    INTERSECTS = "intersects"
    TO_QUALIFY = "to_qualify"


class LifecyclePhase(str, Enum):
    CONCEPTION_DEPART = "conception_depart"
    CONCEPTION_DEVELOPPEMENT = "conception_developpement"
    VERIFICATION_VALIDATION = "verification_validation"
    DEPLOIEMENT_TECHNIQUE = "deploiement_technique"
    EXPLOITATION_SURVEILLANCE = "exploitation_surveillance"
    VALIDATION_CONTINUE = "validation_continue"
    RETRAIT = "retrait"


# ===== PROVENANCE COMMUNE (R3) =====

class Provenance(BaseModel):
    source_id: str = Field(..., description="Identifiant de la source (ex: ai-act, nist-ai-rmf)")
    source_version: str = Field(..., description="Version de la source (ex: 2024-1689+2026-1744)")
    source_ref: str = Field(..., description="Localisateur précis: 'Art. 26(1)', 'GOVERN 1.1', 'LLM06:2025'")
    source_url: str = Field(..., description="URL officielle de la source")
    retrieved_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc), description="Date de récupération")
    asserted_by: AssertedBy = Field(default=AssertedBy.SOURCE, description="Origine de l'assertion")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="Confiance 0-1")
    review_status: ReviewStatus = Field(default=ReviewStatus.UNREVIEWED, description="Statut de revue")
    valid_from: Optional[str] = Field(default=None, description="Date de validité début (YYYY-MM-DD)")
    valid_to: Optional[str] = Field(default=None, description="Date de validité fin (YYYY-MM-DD)")
    evidence: list["Evidence"] = Field(default_factory=list, description="Preuves R4")


class Evidence(BaseModel):
    source_id: str
    version: str
    locator: str
    quote: str = Field(..., description="Quote ≤ 25 mots, retrouvée littéralement")

    @field_validator("quote")
    @classmethod
    def validate_quote_length(cls, v: str) -> str:
        words = v.split()
        if len(words) > 25:
            raise ValueError(f"Quote trop long: {len(words)} mots (max 25)")
        return v


# ===== NŒUDS BASE =====

class NodeBase(BaseModel):
    id: str = Field(..., description="Identifiant unique: {source_id}:{version}:{id_local} ou concept:{famille}:{slug}")
    label_fr: str = Field(..., description="Libellé français")
    label_en: Optional[str] = Field(default=None, description="Libellé anglais")
    aliases: list[str] = Field(default_factory=list, description="Alias absorbés")
    definition: Optional[str] = Field(default=None, description="Définition paraphrasée")
    provenance: Provenance
    family: Family
    kind: str
    text: Optional[str] = Field(default=None, description="Texte source ≤ 1200 chars pour affichage", max_length=1200)

    # Propriétés spécifiques par famille (optionnelles)
    # Element
    number: Optional[str] = None
    title: Optional[str] = None
    force: Optional[ForceNorme] = None
    authority: Optional[str] = None
    subject: Optional[str] = None
    object: Optional[str] = None
    condition: Optional[str] = None
    exception: Optional[str] = None
    granularity: Optional[Literal["texte_source", "enonce_deontique", "cadre_methodologique", "recommandation", "politique_interne", "acte_modificatif"]] = None

    # Acteur
    name: Optional[str] = None
    legal_form: Optional[str] = None
    identifier: Optional[str] = None
    entity_type: Optional[Literal["human", "non_human_identity"]] = None
    role_label: Optional[str] = None
    role_description: Optional[str] = None
    source_authority: Optional[str] = None
    liability_scope: Optional[str] = None
    key_articles: list[str] = Field(default_factory=list)

    # SystemeIA
    description: Optional[str] = None
    intended_use: Optional[str] = None
    autonomy_level: Optional[Literal["faible", "moyenne", "elevee", "variable"]] = None
    model_type: Optional[Literal["predictif", "generatif", "fondation", "autre"]] = None
    modality: Optional[Literal["text", "image", "audio", "video", "multimodal", "tabular", "autre"]] = None
    app_type: Optional[Literal["chatbot", "assistant", "llm_app", "rag", "agentic", "autre"]] = None
    planning_capability: Optional[bool] = None
    tool_use: Optional[bool] = None
    memory: Optional[bool] = None
    role_in_lifecycle: Optional[str] = None
    sensitivity_schema: Optional[str] = None
    sensitivity_level: Optional[str] = None
    context: Optional[str] = None
    sector: Optional[str] = None
    risk_class_label: Optional[str] = None
    article: Optional[str] = None
    defeasible: Optional[bool] = None

    # VoletAttaque
    tactic_name: Optional[str] = None
    technique_name: Optional[str] = None
    platform: Optional[list[str]] = None
    lifecycle_phase_attack: Optional[LifecyclePhase] = None
    is_subtechnique: Optional[bool] = None
    vulnerability_name: Optional[str] = None
    cwe_id: Optional[str] = None
    harm_name: Optional[str] = None
    severity: Optional[Literal["faible", "moyenne", "elevee", "critique"]] = None
    risk_scenario_name: Optional[str] = None
    gravity: Optional[Literal["negligeable", "mineure", "significative", "majeure", "catastrophique"]] = None
    likelihood: Optional[Literal["tres_faible", "faible", "moyenne", "elevee", "tres_elevee"]] = None
    risk_level: Optional[str] = None
    prohibited_use_name: Optional[str] = None
    prohibited_article: Optional[str] = None
    mitigable: Optional[bool] = None
    incident_name: Optional[str] = None
    incident_gravity: Optional[Literal["non_grave", "grave"]] = None
    incident_date: Optional[str] = None
    source_case_study: Optional[str] = None

    # VoletDefense
    control_objective_name: Optional[str] = None
    framework: Optional[Literal["NIST_AI_RMF", "NIST_CSF", "ISO_42001", "EBIOS", "Interne", "ATLAS", "OWASP", "D3FEND", "NIST_800-53"]] = None
    control_impl_name: Optional[str] = None
    impl_type: Optional[Literal["technique", "organisationnelle", "physique", "contractuelle"]] = None
    defense_layer: Optional[Literal["gouvernance", "donnees", "modele", "application_agent", "infrastructure", "preuve_audit"]] = None
    evidence_name: Optional[str] = None
    evidence_format: Optional[Literal["document", "log", "test_report", "certificat", "attestation", "autre"]] = None

    # Pilotage
    sanction_name: Optional[str] = None
    max_amount_eur: Optional[int] = None
    max_turnover_percent: Optional[float] = None
    sanction_target: Optional[Literal["personne_physique", "personne_morale", "pme", "autre"]] = None
    sanction_article: Optional[str] = None
    milestone_name: Optional[str] = None
    milestone_date: Optional[str] = None
    regulation: Optional[Literal["AI_Act", "Omnibus", "Autre"]] = None
    milestone_type: Optional[Literal["mise_sur_le_marche", "mise_en_service", "debut_application", "fin_periode_transitoire"]] = None
    exception_name: Optional[str] = None
    exception_condition: Optional[str] = None
    exception_defeasible: Optional[bool] = None
    kri_name: Optional[str] = None
    kri_metric: Optional[str] = None
    kri_threshold: Optional[str] = None
    risk_acceptance_name: Optional[str] = None
    residual_risk_level: Optional[str] = None
    approver: Optional[str] = None
    acceptance_date: Optional[str] = None
    finding_name: Optional[str] = None
    finding_severity: Optional[Literal["mineur", "majeur", "critique"]] = None
    finding_status: Optional[Literal["ouvert", "en_cours", "resolu", "accepte"]] = None

    # Commun
    lifecycle_phase: Optional[LifecyclePhase] = None
    platforms: list[str] = Field(default_factory=list)

    def family_attributes(self) -> dict[str, Any]:
        """Retourne uniquement les propriétés métier renseignées spécifiques à la famille du nœud."""
        fields = FAMILY_SPECIFIC_FIELDS.get(self.family, ())
        out: dict[str, Any] = {}
        for fname in fields:
            val = getattr(self, fname, None)
            if val is not None and val != [] and val != "":
                out[fname] = val
        return out


FAMILY_SPECIFIC_FIELDS: dict[Family, tuple[str, ...]] = {
    Family.ELEMENT: (
        "number", "title", "force", "authority", "subject", "object",
        "condition", "exception", "granularity", "lifecycle_phase", "platforms",
    ),
    Family.ACTEUR: (
        "name", "legal_form", "identifier", "entity_type", "role_label",
        "role_description", "source_authority", "liability_scope", "key_articles", "lifecycle_phase",
    ),
    Family.SYSTEME_IA: (
        "description", "intended_use", "autonomy_level", "model_type", "modality",
        "app_type", "planning_capability", "tool_use", "memory", "role_in_lifecycle",
        "sensitivity_schema", "sensitivity_level", "context", "sector",
        "risk_class_label", "article", "defeasible", "lifecycle_phase", "platforms",
    ),
    Family.VOLET_ATTAQUE: (
        "tactic_name", "technique_name", "platform", "lifecycle_phase_attack",
        "is_subtechnique", "vulnerability_name", "cwe_id", "harm_name", "severity",
        "risk_scenario_name", "gravity", "likelihood", "risk_level",
        "prohibited_use_name", "prohibited_article", "mitigable",
        "incident_name", "incident_gravity", "incident_date", "source_case_study",
        "lifecycle_phase", "platforms",
    ),
    Family.VOLET_DEFENSE: (
        "control_objective_name", "framework", "control_impl_name", "impl_type",
        "defense_layer", "evidence_name", "evidence_format", "lifecycle_phase", "platforms",
    ),
    Family.PILOTAGE: (
        "sanction_name", "max_amount_eur", "max_turnover_percent", "sanction_target",
        "sanction_article", "milestone_name", "milestone_date", "regulation",
        "milestone_type", "exception_name", "exception_condition", "exception_defeasible",
        "kri_name", "kri_metric", "kri_threshold", "risk_acceptance_name",
        "residual_risk_level", "approver", "acceptance_date", "finding_name",
        "finding_severity", "finding_status", "lifecycle_phase",
    ),
}


# ===== ARÊTES =====

class EdgeBase(BaseModel):
    source_id: str = Field(..., description="ID du nœud source")
    target_id: str = Field(..., description="ID du nœud cible")
    type: EdgeType
    provenance: Provenance

    # Attributs spécifiques par type d'arête
    # PART_OF
    part_type: Optional[Literal["composition", "membership", "subpart"]] = None

    # EXPRESSES
    modality_marker: Optional[Literal["shall", "shall_not", "shall_be_prohibited", "must", "must_not", "recommande", "peut"]] = None

    # IMPOSES_ON
    detection_method: Optional[Literal["explicit_text", "contextual_inference", "annex_reference"]] = None

    # APPLIES_TO
    applicability_level: Optional[Literal["direct", "inherited", "conditional"]] = None
    applies_condition: Optional[str] = None

    # TARGETS
    targeting_method: Optional[Literal["explicit", "inferred_from_platform", "inferred_from_lifecycle"]] = None

    # REQUIRES
    requirement_strength: Optional[Literal["mandatory", "recommended", "conditional"]] = None

    # ACHIEVES
    coverage: Optional[Literal["full", "partial", "complementary"]] = None

    # MITIGATES
    mitigation_type: Optional[Literal["preventive", "detective", "corrective", "compensating"]] = None
    effectiveness: Optional[Literal["high", "medium", "low", "unknown"]] = None

    # EXPLOITS
    exploit_method: Optional[str] = None

    # CAUSES
    causal_link: Optional[Literal["direct", "indirect", "facilitating"]] = None

    # INSTANCE_OF
    case_study_id: Optional[str] = None

    # EVIDENCED_BY
    evidence_role: Optional[Literal["demonstrates", "supports", "verifies"]] = None

    # SANCTIONED_BY
    article_reference: Optional[str] = None
    parsed_from_text: bool = True

    # EXCEPTION_TO
    exception_condition: Optional[str] = None
    exception_defeasible: bool = True

    # QUALIFIES_AS
    qualifies_article: Optional[str] = None
    qualifies_condition: Optional[str] = None
    qualifies_defeasible: bool = False

    # DERIVED_FROM
    derivation_type: Optional[Literal["direct", "interpreted", "extended"]] = None

    # MODIFIES
    modification_type: Optional[Literal["amend", "replace", "repeal", "add"]] = None
    modifies_valid_from: Optional[str] = None
    modifies_valid_to: Optional[str] = None

    # MILESTONE_FOR
    milestone_type: Optional[Literal["mise_sur_le_marche", "mise_en_service", "debut_application", "fin_periode_transitoire"]] = None

    # MAPS_TO
    map_relation: Optional[MapRelation] = None
    rationale: Optional[str] = Field(default=None, description="Justification ≤ 25 mots")

    @field_validator("rationale")
    @classmethod
    def validate_rationale_length(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and len(v.split()) > 25:
            raise ValueError(f"Rationale trop long: {len(v.split())} mots (max 25)")
        return v

    # SUPERSEDES/RENAMED_TO/EQUIVALENT_TO
    supersession_type: Optional[Literal["full", "partial"]] = None


# ===== API MODELS =====

class AnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    options: "AnalyzeOptions" = Field(default_factory=lambda: AnalyzeOptions())


class AnalyzeOptions(BaseModel):
    depth: int = Field(default=2, ge=1, le=3)
    as_of: Optional[str] = Field(default=None, description="Date ISO pour filtrer valid_from/valid_to")
    include_unreviewed: bool = Field(default=False)
    include_brief: bool = Field(default=True, description="Si False, retourne le graphe instantanément sans attendre le brief LLM")
    language: Literal["fr", "en"] = Field(default="fr")


class BriefResponse(BaseModel):
    llm_brief: Optional[dict[str, str]] = None
    llm_model: Optional[str] = None
    elapsed_ms: int = 0


class ReferentielSummariesResponse(BaseModel):
    summaries: dict[str, str] = Field(default_factory=dict)
    llm_model: Optional[str] = None
    elapsed_ms: int = 0


class NodeSummaryRequest(BaseModel):
    node_id: str = Field(..., min_length=1, max_length=255)
    title: str = Field(..., min_length=1, max_length=400)
    referentiel: str = Field(default="", max_length=120)
    source_ref: str = Field(default="", max_length=160)
    excerpt: str = Field(default="", max_length=2000)


class NodeSummaryResponse(BaseModel):
    summary: str
    llm_model: Optional[str] = None
    elapsed_ms: int = 0


class SynthesizeRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=8000)
    options: "AnalyzeOptions" = Field(default_factory=lambda: AnalyzeOptions(include_brief=False))
    followup_question: Optional[str] = Field(default=None, max_length=2000)
    history: list[dict[str, str]] = Field(default_factory=list)


class EntityAnchor(BaseModel):
    text: str
    span: tuple[int, int]
    type_hint: Optional[str] = None
    anchor_status: Literal["exact", "approx", "non_couvert"] = "non_couvert"
    concept_id: Optional[str] = None
    concept_label: Optional[str] = None
    score: float = 0.0


class Situation(BaseModel):
    mode: Literal["question", "architecture", "enonce", "mixte"]
    directions: list[str] = Field(default_factory=list)
    intention: Optional[str] = None
    entities: list[EntityAnchor] = Field(default_factory=list)
    relations: list[dict] = Field(default_factory=list)
    contexte: dict = Field(default_factory=dict)
    inconnues: list[str] = Field(default_factory=list)


class CoverageStats(BaseModel):
    exact: int = 0
    approx: int = 0
    non_couvert: int = 0
    concepts_non_couverts: list[dict] = Field(default_factory=list)


class RelevanceItem(BaseModel):
    id: str
    title: str
    short_summary: Optional[str] = None
    badges: dict = Field(default_factory=dict)
    relevance_phrase: str
    source_excerpt: Optional[str] = None
    source_ref: Optional[str] = None
    source_url: Optional[str] = None
    retrieved_at: Optional[str] = None
    review_status: ReviewStatus = ReviewStatus.UNREVIEWED
    pourquoi: Optional[list[str]] = None  # Chemin dans le graphe


class ParReferentiel(BaseModel):
    referentiel: str
    version: str
    obligations_exigences: list[RelevanceItem] = Field(default_factory=list)
    recommandations_methodes: list[RelevanceItem] = Field(default_factory=list)
    risques_techniques_attaque: list[RelevanceItem] = Field(default_factory=list)
    vulnerabilites: list[RelevanceItem] = Field(default_factory=list)
    dommages: list[RelevanceItem] = Field(default_factory=list)
    objectifs_controle: list[RelevanceItem] = Field(default_factory=list)
    mesures: list[RelevanceItem] = Field(default_factory=list)
    sanctions_echeances: list[RelevanceItem] = Field(default_factory=list)


class GraphNode(BaseModel):
    id: str
    label: str
    family: str
    kind: str
    source_id: Optional[str] = None
    score: float = 0.0
    is_input_entity: bool = False
    anchor_status: Optional[Literal["exact", "approx", "non_couvert"]] = None


class GraphEdge(BaseModel):
    source: str
    target: str
    type: str
    source_id: Optional[str] = None
    is_unreviewed: bool = False


class FamilyView(BaseModel):
    family: str
    count: int
    edges_count: int


class GraphResult(BaseModel):
    nodes: list[GraphNode] = Field(default_factory=list)
    edges: list[GraphEdge] = Field(default_factory=list)
    family_view: list[FamilyView] = Field(default_factory=list)


class AnalyzeResponse(BaseModel):
    situation: Situation
    coverage: CoverageStats
    display_mode: Literal["risk_direct", "compliance_audit"] = "risk_direct"
    executive_summary: dict = Field(default_factory=dict)
    reasoning_report: dict = Field(default_factory=dict)
    risk_scenarios: list[dict] = Field(default_factory=list)
    technical_playbook: list[dict] = Field(default_factory=list)
    attack_chains: list[dict] = Field(default_factory=list)
    decision_graph: dict = Field(default_factory=dict)
    par_referentiel: list[ParReferentiel]
    graph: GraphResult
    summary: str
    questions: list[str] = Field(default_factory=list)
    trace: list[dict] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)


class AnalyzeV3Request(AnalyzeRequest):
    used_vlm: bool = False
    attached_filename: Optional[str] = None


class DocExtractRequest(BaseModel):
    filename: str = Field(..., min_length=1, max_length=255)
    content_base64: str = Field(..., min_length=4, max_length=24_000_000)


class DocExtractResponse(BaseModel):
    filename: str
    kind: str
    pages_or_slides: int
    extracted_text: str
    truncated: bool = False
    used_vlm: bool = False


class NarrateScenariosResponse(BaseModel):
    narratives: dict[str, dict[str, str]] = Field(default_factory=dict)
    llm_model: Optional[str] = None
    elapsed_ms: int = 0


class RefineRequest(BaseModel):
    base_text: str = Field(..., min_length=1, max_length=8000)
    refinement: str = Field(..., min_length=1, max_length=2000)
    current_fact_sheet: Optional[dict] = None
    force_recalculate: bool = False
    options: "AnalyzeOptions" = Field(default_factory=lambda: AnalyzeOptions())


class RefineResponse(BaseModel):
    is_architecture_update: bool = False
    updated_text: str = ""
    delta_headline: str = ""
    changes: dict = Field(default_factory=dict)
    analysis: Optional[AnalyzeResponse] = None


class DiffRequest(BaseModel):
    text_before: str = Field(..., min_length=1, max_length=8000)
    text_after: str = Field(..., min_length=1, max_length=8000)
    options: "AnalyzeOptions" = Field(default_factory=lambda: AnalyzeOptions())


class DiffResponse(BaseModel):
    before_summary: dict
    after_summary: dict
    added_obligations: list[dict] = Field(default_factory=list)
    added_risks: list[dict] = Field(default_factory=list)
    added_measures: list[dict] = Field(default_factory=list)
    added_sanctions: list[dict] = Field(default_factory=list)
    removed_obligations: list[dict] = Field(default_factory=list)
    removed_risks: list[dict] = Field(default_factory=list)
    removed_measures: list[dict] = Field(default_factory=list)
    removed_sanctions: list[dict] = Field(default_factory=list)
    removed_count: int = 0
    unchanged_count: int = 0
    delta_headline: str = ""


class NodeDetail(BaseModel):
    node: NodeBase
    incoming_edges: list[EdgeBase] = Field(default_factory=list)
    outgoing_edges: list[EdgeBase] = Field(default_factory=list)


class SourceInfo(BaseModel):
    source_id: str
    name: str
    editor: str
    tier: int
    version: str
    publication_date: str
    licence: str
    status: str
    expected_count: str
    loaded_count: int
    reason: Optional[str] = None


class GlossaryEntry(BaseModel):
    id: str
    label_fr: str
    label_en: Optional[str]
    definition: Optional[str]
    aliases: list[str]
    authority: Optional[str]
    rationale: Optional[str]


class StatsResponse(BaseModel):
    sources: list[SourceInfo]
    node_counts: dict[str, int]
    edge_counts: dict[str, int]
    review_status_distribution: dict[str, int]


class HealthResponse(BaseModel):
    status: str
    neo4j_connected: bool
    ollama_available: bool
    embeddings_available: bool
    mlx_available: bool = False
    ocr_available: bool = False
    vlm_available: bool = False
    version: str = "0.1.0"


# Forward references
AnalyzeOptions.model_rebuild()
AnalyzeResponse.model_rebuild()
AnalyzeV3Request.model_rebuild()