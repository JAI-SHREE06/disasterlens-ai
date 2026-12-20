import hashlib
import logging
import math
import re
from pathlib import Path
from typing import Any

from app.config import settings
from app.services.claim_atoms import EVENT_KEYWORDS, KNOWN_PLACES

logger = logging.getLogger(__name__)

# Concept groups so the lightweight fallback (when sentence-transformers/faiss aren't installed
# on local Python 3.14) still aligns EN/TA/HI paraphrases on shared disaster semantics.
CONCEPT_GROUPS: list[list[str]] = [
    ["chembarambakkam", "செம்பரம்பாக்கம்", "चेंबारामबक्कम", "चेम्बरमबक्कम", "reservoir", "dam", "அணை", "ஏரி", "बांध", "डैम"],
    ["collapse", "collapsed", "broke", "breach", "breached", "failed", "gate", "wall", "மதகு", "உடை", "கதவு", "गेट टूट", "दीवार टूटी", "टूटी"],
    ["forward", "share", "alert", "urgent", "breaking", "பகிர", "அனுப்புங்கள்", "अवसर", "அவசரம்", "फॉरवर्ड", "शेयर", "तुरंत", "ब्रेकिंग"],
    ["velachery", "vijayanagar", "வேளச்சேரி", "விஜயநகர்", "वेलाचेरी", "विजयनगर"],
    ["kaiveli", "velachery main road", "traffic", "open", "closed", "road"],
    ["waterlogging", "standing water", "water", "rainwater", "மழைநீர்", "தண்ணீர்", "जलभराव", "पानी"],
    ["flood", "flooding", "flooded", "வெள்ளம்", "बाढ़"],
    ["heavy rain", "rainfall", "downpour", "கனமழை", "மழை", "भारी बारिश", "बारिश"],
    ["earthquake", "tremor", "quake", "நிலநடுக்கம்", "भूकंप"],
    ["madipakkam", "boat", "rescue", "மடிப்பாக்கம்", "படகு", "மீட்பு", "नाव", "बचाव"],
    ["t. nagar", "t nagar", "underpass", "g.n. chetty", "தி.நகர்", "சுரங்கப்பாதை"],
    ["adyar", "tidel", "அடையாறு", "अड्यार"],
    ["tambaram", "power", "outage", "transformer", "தாம்பரம்", "மின்தடை", "बिजली"],
    ["anna nagar", "metro", "green line", "station", "மெட்ரோ", "मेट्रो"],
    ["porur", "medicine", "drinking water", "போரூர்", "மருந்து", "पोरूर", "दवाई"],
    ["marina", "tide", "waves", "shoreline", "மெரினா", "மணல்", "புயல்"],
    ["guindy", "drain", "pumping", "கிண்டி"],
    ["sholinganallur", "omr", "shuttle", "சோழிங்கநல்லூர்"],
    ["mylapore", "tank", "மயிலாப்பூர்"],
    ["avadi", "shelter", "community hall", "ஆவடி", "முகாம்"],
    ["saidapet", "bridge", "சைதாப்பேட்டை"],
    ["egmore", "help desk", "suburban", "எழும்பூர்"],
]

FALLBACK_DIM = 128

_st_model: Any = None
_st_load_attempted = False
_faiss_module: Any = None
_faiss_load_attempted = False


def _get_st_model():
    global _st_model, _st_load_attempted
    if _st_load_attempted:
        return _st_model
    _st_load_attempted = True
    if not settings.enable_ml_models:
        return None
    try:
        from sentence_transformers import SentenceTransformer

        logger.info("Loading sentence-transformers model paraphrase-multilingual-MiniLM-L12-v2...")
        _st_model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
    except Exception as exc:
        logger.warning("sentence-transformers unavailable (%s); using multilingual concept-vector fallback.", exc)
        _st_model = None
    return _st_model


def _get_faiss():
    global _faiss_module, _faiss_load_attempted
    if _faiss_load_attempted:
        return _faiss_module
    _faiss_load_attempted = True
    try:
        import faiss

        _faiss_module = faiss
    except Exception:
        _faiss_module = None
    return _faiss_module


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec))
    if norm == 0.0:
        return vec
    return [v / norm for v in vec]


def _concept_embed(text: str) -> list[float]:
    """Deterministic EN/TA/HI semantic concept vector fallback (128-dim L2-normalized)."""
    lowered = text.lower()
    vec = [0.0] * FALLBACK_DIM

    # 1) Strong weights for cross-lingual concept groups (slots 0..31)
    for idx, terms in enumerate(CONCEPT_GROUPS):
        if any(term.lower() in lowered for term in terms):
            vec[idx] += 2.2

    # 2) Event type signals (slots 32..47)
    for idx, (_ev, kws) in enumerate(EVENT_KEYWORDS.items()):
        if idx < 16 and any(kw.lower() in lowered for kw in kws):
            vec[32 + idx] += 1.4

    # 3) Canonical place aliases (slots 48..71)
    for idx, (_place, aliases) in enumerate(KNOWN_PLACES):
        if idx < 24 and any(alias.lower() in lowered for alias in aliases):
            vec[48 + idx] += 1.8

    # 4) Character 3-gram hashing into remaining slots (72..127)
    cleaned = re.sub(r"\s+", " ", lowered).strip()
    for i in range(max(0, len(cleaned) - 2)):
        tri = cleaned[i : i + 3]
        h = int(hashlib.md5(tri.encode("utf-8")).hexdigest(), 16)
        slot = 72 + (h % (FALLBACK_DIM - 72))
        vec[slot] += 0.08

    return _normalize(vec)


def embed_text(text: str) -> list[float]:
    model = _get_st_model()
    if model is not None:
        arr = model.encode([text], normalize_embeddings=True)[0]
        return [float(x) for x in arr]
    return _concept_embed(text)


def cosine_similarity(a: list[float], b: list[float]) -> float:
    if len(a) != len(b):
        # Fallback if index/model dimensionality changed between runs
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(max(-1.0, min(1.0, dot / (na * nb))))


def make_dna_fingerprint(text: str, vector: list[float] | None = None, place_hint: str | None = None) -> str:
    """Create a short human-readable Disaster DNA fingerprint code."""
    vec = vector if vector is not None else embed_text(text)
    # Quantize first 24 dimensions by sign into 6 hex chars so similar meanings yield similar codes
    bits = "".join("1" if v >= 0.0 else "0" for v in vec[:24])
    hex_code = f"{int(bits, 2):06X}" if bits else hashlib.sha256(text.encode("utf-8")).hexdigest()[:6].upper()
    prefix = "CH" if (place_hint and "chennai" in place_hint.lower()) or "chennai" in text.lower() else "DL"
    return f"DNA-{prefix}-{hex_code}"


def persist_faiss_vector(vector: list[float], item_id: int) -> bool:
    """Store vector in FAISS index on disk when faiss-cpu is available."""
    faiss = _get_faiss()
    if faiss is None:
        return False
    try:
        import numpy as np

        idx_path = Path(settings.faiss_index_path)
        idx_path.parent.mkdir(parents=True, exist_ok=True)
        arr = np.array([vector], dtype="float32")
        faiss.normalize_L2(arr)
        dim = arr.shape[1]
        if idx_path.exists():
            index = faiss.read_index(str(idx_path))
            if index.d != dim:
                index = faiss.IndexIDMap(faiss.IndexFlatIP(dim))
        else:
            index = faiss.IndexIDMap(faiss.IndexFlatIP(dim))
        index.add_with_ids(arr, np.array([item_id], dtype="int64"))
        faiss.write_index(index, str(idx_path))
        return True
    except Exception as exc:
        logger.warning("Failed to persist FAISS vector: %s", exc)
        return False


def active_embedding_backend() -> str:
    return "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2" if _get_st_model() is not None else "multilingual-concept-fallback"
