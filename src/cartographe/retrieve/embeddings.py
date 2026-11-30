"""src/cartographe/retrieve/embeddings.py — Index vectoriel optionnel (Ollama bge-m3) avec repli gracieux."""

from __future__ import annotations

import math
from typing import Any

from cartographe.llm.client import LLMClient
from cartographe.models import NodeBase


def cosine_sim(a: list[float], b: list[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a)) or 1.0
    nb = math.sqrt(sum(y * y for y in b)) or 1.0
    return dot / (na * nb)


class OptionalVectorIndex:
    """Index léger en mémoire, activé uniquement si le modèle d'embedding Ollama répond."""

    def __init__(self, llm: LLMClient | None = None):
        self.llm = llm or LLMClient()
        self._vecs: dict[str, list[float]] = {}
        self._enabled: bool | None = None

    async def probe(self) -> bool:
        if self._enabled is not None:
            return self._enabled
        vec = await self.llm.embed("test")
        self._enabled = bool(vec)
        return self._enabled

    async def index_nodes(self, nodes: list[NodeBase], max_nodes: int = 200) -> int:
        if not await self.probe():
            return 0
        count = 0
        for n in nodes[:max_nodes]:
            v = await self.llm.embed(f"{n.label_fr} {n.label_en or ''} {n.definition or ''}"[:600])
            if v:
                self._vecs[n.id] = v
                count += 1
        return count

    async def search(self, query: str, limit: int = 10) -> list[tuple[str, float]]:
        if not self._vecs or not await self.probe():
            return []
        qvec = await self.llm.embed(query[:600])
        if not qvec:
            return []
        scored = [(nid, cosine_sim(qvec, v)) for nid, v in self._vecs.items()]
        scored.sort(key=lambda x: (-x[1], x[0]))
        return scored[:limit]
