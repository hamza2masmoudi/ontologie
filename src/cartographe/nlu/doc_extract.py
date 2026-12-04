"""src/cartographe/nlu/doc_extract.py — Extraction en RAM (texte + OCR local) de supports d'architecture
(.pdf, .pptx, .png, .jpg, .webp, .svg, .drawio, .md, .txt).

Règle R8 (confidentialité) : les octets envoyés par l'utilisateur ne sont JAMAIS écrits sur disque
ni journalisés ; toute l'extraction (y compris pdftoppm et Tesseract OCR) s'effectue strictement
en mémoire vive (io.BytesIO / stdin → stdout).
"""

from __future__ import annotations

import base64
import html
import io
import re
import shutil
import subprocess
import time
import urllib.parse
import xml.etree.ElementTree as ET
import zipfile
import zlib
from dataclasses import dataclass

from cartographe.nlu.vision_vlm import analyze_diagram_image_bytes, is_vlm_available

MAX_FILE_BYTES = 16 * 1024 * 1024  # 16 Mo
MAX_UNCOMPRESSED_BYTES = 48 * 1024 * 1024  # 48 Mo (anti ZIP bomb)
MAX_IMAGE_PIXELS = 25_000_000  # 25 MP (anti decompression bomb)
MAX_EXTRACTED_CHARS = 7500
MAX_OCR_PDF_PAGES = 12
MAX_OCR_PPTX_IMAGES = 6
MAX_VLM_EMBEDDED_IMAGES = 2
MAX_OCR_BUDGET_SECONDS = 35.0
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}


def is_ocr_available() -> bool:
    return bool(shutil.which("tesseract"))


@dataclass
class ExtractedDoc:
    filename: str
    kind: str
    pages_or_slides: int
    extracted_text: str
    truncated: bool = False
    used_vlm: bool = False


def _clean_block(text: str) -> str:
    text = html.unescape(text or "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def _normalize_image_for_ocr(raw: bytes) -> bytes:
    """Convertit en RAM toute image (PNG/JPG/WebP/TIFF/BMP) en PNG niveaux de gris optimisé pour l'OCR."""
    from PIL import Image, ImageOps

    Image.MAX_IMAGE_PIXELS = MAX_IMAGE_PIXELS
    try:
        with Image.open(io.BytesIO(raw)) as im:
            w0, h0 = im.size
            if w0 * h0 > MAX_IMAGE_PIXELS:
                raise ValueError("Image trop volumineuse (résolution maximale 25 mégapixels).")
            if im.mode in ("RGBA", "LA", "P"):
                bg = Image.new("RGB", im.size, (255, 255, 255))
                conv = im.convert("RGBA")
                bg.paste(conv, mask=conv.split()[-1])
                im = bg
            else:
                im = im.convert("RGB")
            im = ImageOps.grayscale(im)
            w, h = im.size
            # Agrandir les petits schémas pour améliorer la lisibilité OCR des libellés fins
            if 0 < w < 1100 and h < 1600:
                scale = min(2.0, 1200.0 / max(w, 1))
                im = im.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)
            out = io.BytesIO()
            im.save(out, format="PNG")
            return out.getvalue()
    except Image.DecompressionBombError as exc:
        raise ValueError("Image refusée : résolution excessive (protection anti-bombe).") from exc
    except ValueError:
        raise
    except Exception:
        return b""


def _ocr_image_bytes(raw: bytes) -> str:
    """Exécute Tesseract OCR strictement en RAM (stdin → stdout, zéro fichier temporaire)."""
    tess = shutil.which("tesseract")
    if not tess:
        return ""
    png_bytes = _normalize_image_for_ocr(raw)
    if not png_bytes:
        return ""
    for lang in ("fra+eng", "eng"):
        try:
            proc = subprocess.run(
                [tess, "stdin", "stdout", "-l", lang, "--psm", "6"],
                input=png_bytes,
                capture_output=True,
                timeout=20,
                check=False,
            )
            if proc.returncode == 0:
                txt = _clean_block(proc.stdout.decode("utf-8", errors="replace"))
                if txt:
                    return txt
        except Exception:
            continue
    return ""


def _render_pdf_page_png(raw: bytes, page_num: int) -> bytes:
    """Rend une page PDF en PNG strictement en RAM via pdftoppm (stdin → stdout)."""
    pdftoppm = shutil.which("pdftoppm")
    if not pdftoppm:
        return b""
    try:
        proc = subprocess.run(
            [pdftoppm, "-png", "-r", "180", "-f", str(page_num), "-l", str(page_num)],
            input=raw,
            capture_output=True,
            timeout=20,
            check=False,
        )
        if proc.returncode == 0 and proc.stdout:
            return proc.stdout
    except Exception:
        return b""
    return b""


def _extract_pptx_bytes(raw: bytes) -> tuple[str, int, bool, bool]:
    """Extrait les textes des diapositives, notes, SmartArt + OCR & VLM sur les images/schémas intégrés en RAM."""
    parts: list[str] = []
    slide_count = 0
    used_ocr = False
    used_vlm = False
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        total_uncompressed = sum(info.file_size for info in zf.infolist())
        if total_uncompressed > MAX_UNCOMPRESSED_BYTES:
            raise ValueError("Archive PPTX refusée : taille décompressée excessive (limite 48 Mo).")
        names = zf.namelist()

        def _slide_num(p: str) -> int:
            m = re.search(r"(\d+)\.xml$", p)
            return int(m.group(1)) if m else 0

        slides = sorted([n for n in names if re.match(r"^ppt/slides/slide\d+\.xml$", n)], key=_slide_num)
        notes = sorted([n for n in names if re.match(r"^ppt/notesSlides/notesSlide\d+\.xml$", n)], key=_slide_num)
        diagrams = sorted([n for n in names if re.match(r"^ppt/diagrams/data\d+\.xml$", n)], key=_slide_num)
        media_imgs = sorted([
            n for n in names
            if n.startswith("ppt/media/") and ("." + n.rsplit(".", 1)[-1].lower() if "." in n else "") in IMAGE_EXTS
        ])

        def _xml_texts(xml_bytes: bytes) -> list[str]:
            root = ET.fromstring(xml_bytes)
            lines: list[str] = []
            for elem in root.iter():
                tag = elem.tag.rsplit("}", 1)[-1]
                if tag == "t" and elem.text and elem.text.strip():
                    lines.append(elem.text.strip())
            return lines

        slide_count = len(slides)
        for idx, sp in enumerate(slides, 1):
            txts = _xml_texts(zf.read(sp))
            if txts:
                parts.append(f"[Slide {idx}] " + " · ".join(txts))

        for idx, np in enumerate(notes, 1):
            txts = _xml_texts(zf.read(np))
            cleaned = [t for t in txts if not t.isdigit()]
            if cleaned:
                parts.append(f"[Notes slide {idx}] " + " ".join(cleaned))

        for idx, dp in enumerate(diagrams, 1):
            txts = _xml_texts(zf.read(dp))
            if txts:
                parts.append(f"[Schéma {idx}] " + " → ".join(txts))

        ocr_attempts = 0
        ocr_found = 0
        vlm_attempts = 0
        vlm_ready = is_vlm_available()
        deadline = time.monotonic() + MAX_OCR_BUDGET_SECONDS
        for mp in media_imgs:
            if ocr_attempts >= MAX_OCR_PPTX_IMAGES or time.monotonic() > deadline:
                break
            img_bytes = zf.read(mp)
            if len(img_bytes) < 12_000:  # ignorer les petites icônes/logos
                continue
            ocr_attempts += 1
            ocr_txt = _ocr_image_bytes(img_bytes)
            vlm_txt = ""
            if (
                vlm_ready
                and len(img_bytes) >= 25_000
                and vlm_attempts < MAX_VLM_EMBEDDED_IMAGES
                and time.monotonic() <= deadline - 5.0
            ):
                vlm_attempts += 1
                vlm_txt = _clean_block(analyze_diagram_image_bytes(img_bytes, ocr_hint=ocr_txt))
                if vlm_txt:
                    used_vlm = True
            if vlm_txt or len(ocr_txt) >= 18:
                ocr_found += 1
                if vlm_txt:
                    parts.append(f"[Schéma intégré {ocr_found} — VLM] {vlm_txt}")
                if len(ocr_txt) >= 18:
                    used_ocr = True
                    parts.append(f"[Image intégrée {ocr_found} — OCR] {ocr_txt}")

    return _clean_block("\n".join(parts)), slide_count, used_ocr, used_vlm


def _extract_pdf_bytes(raw: bytes) -> tuple[str, int, bool, bool]:
    """Extrait le texte d'un PDF en RAM via pypdf, avec bascule OCR + VLM sur les pages scannées / schémas."""
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(raw))
    total_pages = len(reader.pages)
    pages_txt: list[str] = []
    used_ocr = False
    used_vlm = False
    ocr_pages_done = 0
    vlm_pages_done = 0
    vlm_ready = is_vlm_available()

    deadline = time.monotonic() + MAX_OCR_BUDGET_SECONDS
    for idx, page in enumerate(reader.pages[:40], 1):
        txt = (page.extract_text() or "").strip()
        if len(txt) >= 40:
            pages_txt.append(f"[Page {idx}] {txt}")
        elif ocr_pages_done < MAX_OCR_PDF_PAGES and time.monotonic() <= deadline:
            ocr_pages_done += 1
            png = _render_pdf_page_png(raw, idx)
            if png:
                ocr_txt = _ocr_image_bytes(png)
                vlm_txt = ""
                if (
                    vlm_ready
                    and vlm_pages_done < MAX_VLM_EMBEDDED_IMAGES
                    and time.monotonic() <= deadline - 5.0
                ):
                    vlm_pages_done += 1
                    vlm_txt = _clean_block(analyze_diagram_image_bytes(png, ocr_hint=ocr_txt))
                    if vlm_txt:
                        used_vlm = True
                if vlm_txt:
                    pages_txt.append(f"[Page {idx} — VLM] {vlm_txt}")
                if ocr_txt:
                    used_ocr = True
                    pages_txt.append(f"[Page {idx} — OCR] {ocr_txt}")
                elif not vlm_txt and txt:
                    pages_txt.append(f"[Page {idx}] {txt}")
        elif txt:
            pages_txt.append(f"[Page {idx}] {txt}")

    return _clean_block("\n\n".join(pages_txt)), total_pages, used_ocr, used_vlm


def _extract_svg_bytes(raw: bytes) -> tuple[str, int]:
    """Extrait les libellés d'un schéma d'architecture SVG (<text>, <tspan>, <title>, <desc>)."""
    root = ET.fromstring(raw)
    labels: list[str] = []
    seen: set[str] = set()
    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1].lower()
        if tag in ("text", "tspan", "title", "desc"):
            txt = "".join(elem.itertext()).strip()
            txt = re.sub(r"\s+", " ", txt)
            if txt and len(txt) >= 2 and txt not in seen:
                seen.add(txt)
                labels.append(txt)
    return _clean_block("Schéma d'architecture SVG — composants et flux détectés : " + " · ".join(labels)), 1


def _extract_drawio_bytes(raw: bytes) -> tuple[str, int]:
    """Extrait les boîtes et libellés d'un diagramme .drawio / XML (y compris payloads <diagram> compressés deflate+base64)."""
    root = ET.fromstring(raw)
    labels: list[str] = []
    seen: set[str] = set()

    def _collect_from_tree(node: ET.Element) -> None:
        for elem in node.iter():
            val = elem.attrib.get("value") or elem.attrib.get("label") or ""
            if val:
                val_clean = re.sub(r"<[^>]+>", " ", html.unescape(val))
                val_clean = re.sub(r"\s+", " ", val_clean).strip()
                if val_clean and len(val_clean) >= 2 and val_clean not in seen:
                    seen.add(val_clean)
                    labels.append(val_clean)

    _collect_from_tree(root)
    # Décompresser les blocs <diagram> compressés (format par défaut de diagrams.net / draw.io)
    for elem in root.iter():
        tag = elem.tag.rsplit("}", 1)[-1].lower()
        if tag == "diagram" and elem.text and elem.text.strip():
            payload = elem.text.strip()
            try:
                inflated = zlib.decompress(base64.b64decode(payload), -15)
                decoded_xml = urllib.parse.unquote(inflated.decode("utf-8", errors="replace"))
                inner_root = ET.fromstring(decoded_xml)
                _collect_from_tree(inner_root)
            except Exception:
                continue

    return _clean_block("Diagramme d'architecture — éléments extraits : " + " · ".join(labels)), 1


def extract_document_from_base64(filename: str, content_base64: str) -> ExtractedDoc:
    """Décode un document en RAM et retourne un texte d'architecture prêt pour l'analyse."""
    clean_name = (filename or "document").strip().split("/")[-1].split("\\")[-1]
    ext = ("." + clean_name.rsplit(".", 1)[-1].lower()) if "." in clean_name else ".txt"

    try:
        raw = base64.b64decode(content_base64, validate=True)
    except Exception as exc:
        raise ValueError("Contenu base64 invalide.") from exc

    if len(raw) == 0:
        raise ValueError("Fichier vide.")
    if len(raw) > MAX_FILE_BYTES:
        raise ValueError("Fichier trop volumineux (limite 16 Mo).")

    used_vlm = False
    try:
        if ext == ".pptx":
            text, count, used_ocr, used_vlm = _extract_pptx_bytes(raw)
            if used_vlm and used_ocr:
                kind = "PowerPoint + VLM + OCR (.pptx)"
            elif used_vlm:
                kind = "PowerPoint + VLM (.pptx)"
            elif used_ocr:
                kind = "PowerPoint + OCR (.pptx)"
            else:
                kind = "PowerPoint (.pptx)"
        elif ext == ".pdf":
            text, count, used_ocr, used_vlm = _extract_pdf_bytes(raw)
            if used_vlm and used_ocr:
                kind = "PDF + VLM + OCR (.pdf)"
            elif used_vlm:
                kind = "PDF + VLM (.pdf)"
            elif used_ocr:
                kind = "PDF + OCR (.pdf)"
            else:
                kind = "PDF (.pdf)"
        elif ext in IMAGE_EXTS:
            ocr_txt = _ocr_image_bytes(raw)
            vlm_txt = _clean_block(analyze_diagram_image_bytes(raw, ocr_hint=ocr_txt))
            used_vlm = bool(vlm_txt)
            blocks: list[str] = []
            if vlm_txt:
                blocks.append(f"[Analyse visuelle VLM — composants & flux]\n{vlm_txt}")
            if ocr_txt:
                blocks.append(f"[Texte OCR]\n{ocr_txt}")
            text = _clean_block("\n\n".join(blocks)) if blocks else ""
            count = 1
            if vlm_txt and ocr_txt:
                kind = f"Image VLM + OCR ({ext})"
            elif vlm_txt:
                kind = f"Image VLM ({ext})"
            else:
                kind = f"Image OCR ({ext})"
        elif ext == ".svg":
            text, count = _extract_svg_bytes(raw)
            kind = "Schéma SVG (.svg)"
        elif ext in (".drawio", ".xml"):
            text, count = _extract_drawio_bytes(raw)
            kind = "Diagramme (.drawio/.xml)"
        elif ext in (".txt", ".md", ".yaml", ".yml", ".json", ".csv"):
            text = _clean_block(raw.decode("utf-8", errors="replace"))
            count = 1
            kind = f"Document texte ({ext})"
        else:
            raise ValueError(
                f"Format non pris en charge ({ext}). Formats acceptés : .pdf, .pptx, .png, .jpg, .webp, .svg, .drawio, .md, .txt, .yaml, .json."
            )
    except ValueError:
        raise
    except (zipfile.BadZipFile, ET.ParseError) as exc:
        raise ValueError(f"Fichier « {clean_name} » corrompu ou illisible ({type(exc).__name__}).") from exc
    except Exception as exc:
        raise ValueError(f"Impossible de lire le document « {clean_name} » : {exc}") from exc

    if not text:
        raise ValueError(
            f"Aucun texte lisible n'a pu être extrait de « {clean_name} » (même via OCR local). Vérifiez la netteté de l'image ou ajoutez quelques mots de contexte."
        )

    truncated = len(text) > MAX_EXTRACTED_CHARS
    if truncated:
        text = text[:MAX_EXTRACTED_CHARS].rsplit(" ", 1)[0] + "…"

    return ExtractedDoc(
        filename=clean_name,
        kind=kind,
        pages_or_slides=count,
        extracted_text=text,
        truncated=truncated,
        used_vlm=used_vlm,
    )
