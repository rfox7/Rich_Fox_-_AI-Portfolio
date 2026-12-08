"""
Language detection - NEW for the final project (part of Multilingual, 20 points).

Course module: 11. Requirement: "Automatically identify article languages"
with confidence scores.
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from langdetect import DetectorFactory, LangDetectException, detect_langs

    DetectorFactory.seed = 0
    _HAS_LANGDETECT = True
except ImportError:
    _HAS_LANGDETECT = False


class LanguageDetector:
    """Works out which language an article is written in."""

    def __init__(self, min_confidence: float = 0.80):
        self.min_confidence = min_confidence

    def detect_language(self, text: str) -> dict:
        """Return {"language": "es", "confidence": 0.99, "reliable": True}."""
        cleaned = (text or "").strip()
        is_length_reliable = len(cleaned) >= 20

        if not cleaned:
            return {"language": "unknown", "confidence": 0.0, "reliable": False}

        if _HAS_LANGDETECT:
            try:
                candidates = detect_langs(cleaned)
                if candidates:
                    top = candidates[0]
                    conf = round(float(top.prob), 4)
                    return {
                        "language": str(top.lang),
                        "confidence": conf,
                        "reliable": bool(is_length_reliable and conf >= self.min_confidence),
                    }
            except LangDetectException:
                pass

        lower = cleaned.lower()
        spanish_markers = {" el ", " la ", " los ", " las ", " de ", " del ", " y ", " en ", " por ", " para "}
        padded = f" {lower} "
        es_hits = sum(1 for tok in spanish_markers if tok in padded) + sum(
            1 for ch in "áéíóúñ¿¡" if ch in lower
        )
        if es_hits >= 2:
            conf = 0.75
            return {
                "language": "es",
                "confidence": conf,
                "reliable": bool(is_length_reliable and conf >= self.min_confidence),
            }

        conf = 0.6
        return {
            "language": "en",
            "confidence": conf,
            "reliable": bool(is_length_reliable and conf >= self.min_confidence),
        }

    def detect_batch(self, texts) -> list:
        """Run detect_language for many texts (wrap each in try/except)."""
        results = []
        for item in texts:
            try:
                results.append(self.detect_language(item))
            except Exception as exc:
                logger.warning("Language detection failed for item: %s", exc)
                results.append({"language": "unknown", "confidence": 0.0, "reliable": False})
        return results