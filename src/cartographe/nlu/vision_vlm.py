"""src/cartographe/nlu/vision_vlm.py — Compréhension visuelle locale (VLM MLX) des schémas d'architecture.

Extrait la topologie visuelle que l'OCR seul ne capture pas :
- boîtes et composants IA / SI (LLM, RAG, agent, MCP, base vectorielle, API, ERP/CRM, SIEM…)
- flèches et flux orientés (lecture vs écriture vs exécution d'outils)
- entrées externes non fiables et données sensibles
- contrôles de sécurité visibles ou absents (ACL, SSO, validation humaine, chiffrement…)

Règle R8 (confidentialité) : les images utilisateur restent strictement en mémoire vive (PIL.Image /
io.BytesIO / data URI) — zéro fichier temporaire écrit sur disque, zéro appel cloud externe.
"""

from __future__ import annotations

import base64
import importlib.util
import io
import logging
import re
import threading
from typing import Any

from cartographe.config import settings

logger = logging.getLogger(__name__)

MAX_VLM_IMAGE_PIXELS = 25_000_000  # 25 MP (protection anti decompression bomb)
MAX_VLM_LONG_EDGE = 1024  # Redimensionnement en RAM pour inférence Metal rapide et nette
VLM_MAX_TOKENS = 260
VLM_IDLE_UNLOAD_SECONDS = 180.0

_VLM_LOCK = threading.Lock()
_VLM_CACHE: dict[str, Any] = {
    "model_id": None,
    "model": None,
    "processor": None,
}
_VLM_UNLOAD_TIMER: threading.Timer | None = None

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL | re.IGNORECASE)
_UNCLOSED_THINK_RE = re.compile(r"<think>.*$", re.DOTALL | re.IGNORECASE)


def is_vlm_available() -> bool:
    """Vérifie sans charger les poids en RAM si l'analyse visuelle VLM locale est disponible."""
    if not settings.vlm_enabled:
        return False
    if settings.vlm_url:
        return True
    try:
        return importlib.util.find_spec("mlx_vlm") is not None
    except Exception:
        return False


def release_vlm_cache() -> None:
    """Libère les poids VLM de la mémoire Metal (utile en veille sur Mac 16 Go)."""
    global _VLM_UNLOAD_TIMER
    with _VLM_LOCK:
        if _VLM_UNLOAD_TIMER is not None:
            _VLM_UNLOAD_TIMER.cancel()
            _VLM_UNLOAD_TIMER = None
        if _VLM_CACHE["model"] is not None or _VLM_CACHE["processor"] is not None:
            _VLM_CACHE["model"] = None
            _VLM_CACHE["processor"] = None
            _VLM_CACHE["model_id"] = None
            try:
                import mlx.core as mx

                mx.clear_cache()
            except Exception:
                pass


def _schedule_idle_unload() -> None:
    """Planifie la libération automatique du modèle VLM après inactivité."""
    global _VLM_UNLOAD_TIMER
    if _VLM_UNLOAD_TIMER is not None:
        _VLM_UNLOAD_TIMER.cancel()
    timer = threading.Timer(VLM_IDLE_UNLOAD_SECONDS, release_vlm_cache)
    timer.daemon = True
    timer.start()
    _VLM_UNLOAD_TIMER = timer


def _prepare_pil_image_ram(raw: bytes):
    """Décode et redimensionne l'image strictement en RAM (PIL.Image RGB, ≤ 1024 px)."""
    from PIL import Image, ImageOps

    Image.MAX_IMAGE_PIXELS = MAX_VLM_IMAGE_PIXELS
    try:
        with Image.open(io.BytesIO(raw)) as im:
            w0, h0 = im.size
            if w0 * h0 > MAX_VLM_IMAGE_PIXELS:
                raise ValueError("Image trop volumineuse (résolution maximale 25 mégapixels).")
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                conv = im.convert("RGBA")
                bg.paste(conv, mask=conv.split()[-1])
                rgb = bg
            else:
                rgb = im.convert("RGB")
            w, h = rgb.size
            longest = max(w, h)
            if longest > MAX_VLM_LONG_EDGE:
                scale = MAX_VLM_LONG_EDGE / float(longest)
                rgb = rgb.resize(
                    (max(1, int(w * scale)), max(1, int(h * scale))),
                    Image.Resampling.LANCZOS,
                )
            return rgb
    except Image.DecompressionBombError as exc:
        raise ValueError("Image refusée : résolution excessive (protection anti-bombe).") from exc


def _build_vlm_prompt(ocr_hint: str = "") -> str:
    """Construit un prompt concis orienté topologie d'architecture IA & cybersécurité."""
    hint = (ocr_hint or "").strip()
    hint_block = ""
    if hint:
        hint_block = (
            "\nRepères textuels déjà lus par OCR (à confirmer par l'image, sans inventer) :\n"
            f"{hint[:500]}\n"
        )
    return (
        "Tu analyses un schéma d'architecture logicielle / IA pour un audit cybersécurité et conformité.\n"
        "Réponds en français factuel, concis (maximum 150 mots), en suivant strictement ces 5 lignes :\n"
        "- Composants IA & SI : liste les briques visibles (LLM, RAG, base vectorielle, agent, MCP, API, ERP/CRM, SIEM, Edge…)\n"
        "- Flux orientés : décris les flèches visibles sous forme Source -> Cible (lecture / écriture / exécution)\n"
        "- Entrées externes / non fiables : indique les sources externes ou publiques visibles\n"
        "- Données sensibles / contexte : mentionne les types de données ou le secteur visibles\n"
        "- Contrôles visibles ou absents : indique les garde-fous présents (SSO, RBAC/ACL, WAF, validation humaine, logs) ou précise « aucun contrôle explicite visible ».\n"
        "Ne spécule pas sur des éléments absents du schéma et n'utilise pas de jargon marketing."
        f"{hint_block}"
    )


def _clean_vlm_output(raw_text: str) -> str:
    """Nettoie les éventuelles balises de raisonnement interne et normalise le texte."""
    text = raw_text or ""
    text = _THINK_RE.sub("", text)
    text = _UNCLOSED_THINK_RE.sub("", text)
    text = re.sub(r"^```[a-zA-Z]*\s*", "", text.strip())
    text = re.sub(r"\s*```$", "", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _analyze_via_http(pil_img, prompt: str) -> str:
    """Appelle un serveur VLM local compatible OpenAI (/v1/chat/completions) avec data URI en RAM."""
    import httpx

    buf = io.BytesIO()
    pil_img.save(buf, format="PNG")
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    data_uri = f"data:image/png;base64,{b64}"

    base_url = (settings.vlm_url or "").rstrip("/")
    payload = {
        "model": settings.vlm_model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "image_url", "image_url": {"url": data_uri}},
                    {"type": "text", "text": prompt},
                ],
            }
        ],
        "max_tokens": VLM_MAX_TOKENS,
        "temperature": 0.1,
        "chat_template_kwargs": {"enable_thinking": False},
    }
    resp = httpx.post(f"{base_url}/v1/chat/completions", json=payload, timeout=45.0)
    resp.raise_for_status()
    data = resp.json()
    choices = data.get("choices") or []
    if not choices:
        return ""
    msg = choices[0].get("message") or {}
    return _clean_vlm_output(str(msg.get("content") or ""))


def _analyze_via_mlx_vlm(pil_img, prompt: str) -> str:
    """Exécute mlx_vlm en RAM sur Apple Silicon (PIL.Image direct, zéro fichier temporaire)."""
    import mlx.core as mx
    from mlx_vlm import generate, load
    from mlx_vlm.prompt_utils import apply_chat_template

    model_id = settings.vlm_model
    with _VLM_LOCK:
        if _VLM_CACHE["model"] is None or _VLM_CACHE["model_id"] != model_id:
            logger.info("Chargement VLM local MLX en RAM : %s", model_id)
            model, processor = load(model_id)
            _VLM_CACHE["model_id"] = model_id
            _VLM_CACHE["model"] = model
            _VLM_CACHE["processor"] = processor

        model = _VLM_CACHE["model"]
        processor = _VLM_CACHE["processor"]
        formatted = apply_chat_template(
            processor,
            model.config,
            prompt,
            num_images=1,
            enable_thinking=False,
        )
        result = generate(
            model,
            processor,
            formatted,
            image=[pil_img],
            max_tokens=VLM_MAX_TOKENS,
            temperature=0.1,
            verbose=False,
        )
        text = getattr(result, "text", str(result))
        try:
            mx.clear_cache()
        except Exception:
            pass
        _schedule_idle_unload()
        return _clean_vlm_output(text)


def analyze_diagram_image_bytes(raw: bytes, ocr_hint: str = "") -> str:
    """Analyse visuellement un schéma d'architecture depuis des octets en RAM (R8).

    Retourne une description structurée (composants, flèches, lecture/écriture, contrôles)
    ou "" en cas d'indisponibilité ou d'erreur (bascule transparente sur l'OCR seul).
    """
    if not is_vlm_available():
        return ""
    pil_img = _prepare_pil_image_ram(raw)
    prompt = _build_vlm_prompt(ocr_hint=ocr_hint)
    try:
        if settings.vlm_url:
            return _analyze_via_http(pil_img, prompt)
        return _analyze_via_mlx_vlm(pil_img, prompt)
    except Exception as exc:
        logger.warning("Analyse VLM locale indisponible (bascule OCR seul) : %s", exc)
        return ""
