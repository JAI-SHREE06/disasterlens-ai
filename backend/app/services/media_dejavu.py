import hashlib
import io
import json
import logging
from pathlib import Path
from typing import Any

from app.config import settings

logger = logging.getLogger(__name__)

_ocr_reader: Any = None
_ocr_attempted = False


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def compute_phash(data: bytes) -> str | None:
    """Compute perceptual hash (64-bit hex) via Pillow + imagehash."""
    try:
        import imagehash
        from PIL import Image

        img = Image.open(io.BytesIO(data)).convert("RGB")
        return str(imagehash.phash(img))
    except Exception as exc:
        logger.warning("pHash unavailable (%s); returning None.", exc)
        return None


def hamming_distance_hex(h1: str, h2: str) -> int:
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except Exception:
        return 64


def load_archive_hashes() -> list[dict[str, Any]]:
    path = Path(settings.data_dir) / "media_archive" / "archive_hashes.json"
    if not path.exists():
        return []
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return []


def compare_with_archive(phash_hex: str | None, max_distance: int = 10) -> dict[str, Any]:
    """Compare perceptual hash against seeded past-disaster archive."""
    if not phash_hex:
        return {
            "dejavu_status": "No match found",
            "dejavu_match_id": None,
            "dejavu_similarity": None,
            "summary": "Perceptual hash could not be computed for this file.",
        }

    archive = load_archive_hashes()
    best_match = None
    best_dist = 65

    for entry in archive:
        ref_hash = entry.get("phash")
        if not ref_hash:
            continue
        dist = hamming_distance_hex(phash_hex, ref_hash)
        if dist < best_dist:
            best_dist = dist
            best_match = entry

    if best_match is not None and best_dist <= max_distance:
        similarity = round(max(0.0, 1.0 - (best_dist / 64.0)), 3)
        return {
            "dejavu_status": "Possible reuse",
            "dejavu_match_id": best_match.get("archive_id"),
            "dejavu_similarity": similarity,
            "summary": (
                f"Possible reuse: matches {best_match.get('archive_id')} "
                f"({best_match.get('title')}, {best_match.get('year')}) "
                f"with perceptual similarity {similarity}."
            ),
        }

    return {
        "dejavu_status": "No match found",
        "dejavu_match_id": None,
        "dejavu_similarity": round(max(0.0, 1.0 - (best_dist / 64.0)), 3) if best_dist <= 64 else 0.0,
        "summary": "No match found in the seeded past-disaster image archive.",
    }


def extract_ocr_text(file_path: str) -> str | None:
    """Lazy-load EasyOCR (en, ta, hi) to extract visible text from uploaded images."""
    global _ocr_reader, _ocr_attempted
    if not _ocr_attempted:
        _ocr_attempted = True
        if settings.enable_ml_models:
            try:
                import easyocr

                logger.info("Initializing EasyOCR reader for en/ta/hi...")
                _ocr_reader = easyocr.Reader(["en", "ta", "hi"], gpu=False)
            except Exception as exc:
                logger.warning("EasyOCR unavailable (%s); skipping OCR extraction.", exc)
                _ocr_reader = None
    if _ocr_reader is None:
        return None
    try:
        lines = _ocr_reader.readtext(file_path, detail=0)
        return " ".join(str(x).strip() for x in lines if str(x).strip()) or None
    except Exception as exc:
        logger.warning("OCR failed for %s: %s", file_path, exc)
        return None
