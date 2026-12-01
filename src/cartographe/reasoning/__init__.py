"""src/cartographe/reasoning/__init__.py — Moteur de raisonnement conditionnel & analyse d'écarts."""

from cartographe.reasoning.facts import SystemFactSheet, extract_fact_sheet
from cartographe.reasoning.engine import (
    ApplicableRule,
    ProvenThreat,
    RecommendedAction,
    ReasoningResult,
    run_reasoning_engine,
)

__all__ = [
    "SystemFactSheet",
    "extract_fact_sheet",
    "ApplicableRule",
    "ProvenThreat",
    "RecommendedAction",
    "ReasoningResult",
    "run_reasoning_engine",
]
