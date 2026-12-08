"""
Language detection - NEW for the final project (part of Multilingual, 20 points).

Course module: 11. Requirement: "Automatically identify article languages"
with confidence scores.

Uses langdetect. DetectorFactory.seed = 0 makes results repeat (langdetect is
random otherwise). Short texts are flagged as unreliable: a headline has too few
words for a confident guess.
"""

import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from langdetect import DetectorFactory, LangDetectException, detect_langs

    DetectorFactory.seed = 0
    _HAS_LANGDETECT = True
except ImportError:
    _HAS_LANGDETECT = False

UNKNOWN = {"language": "unknown", "confidence": 0.0, "reliable": False}


class LanguageDetector:
    """Works out which language an article is written in."""

    def __init__(self, min_confidence: float = settings.LANGUAGE_MIN_CONFIDENCE,
                 min_chars: int = settings.LANGUAGE_MIN_RELIABLE_CHARS):
        self.min_confidence = min_confidence
        self.min_chars = min_chars
        if not _HAS_LANGDETECT:
            logger.warning("langdetect isn't installed (pip install langdetect) - "
                           "every text will be 'unknown'.")

    def detect_language(self, text: str) -> dict:
        """Return {"language": "es", "confidence": 0.99, "reliable": True}.

        ``reliable`` is False when the text is shorter than ``min_chars`` characters
        or the confidence is below ``min_confidence``. Empty text, or text with no
        letters, gives "unknown".
        """
        cleaned = " ".join(str(text or "").split())
        if not cleaned or not any(ch.isalpha() for ch in cleaned) or not _HAS_LANGDETECT:
            return dict(UNKNOWN)
        try:
            top = detect_langs(cleaned)[0]
        except LangDetectException:
            return dict(UNKNOWN)
        conf = round(float(top.prob), 4)
        return {"language": str(top.lang), "confidence": conf,
                "reliable": bool(len(cleaned) >= self.min_chars and conf >= self.min_confidence)}

    def detect_batch(self, texts) -> list:
        """detect_language for many texts; a failure on one text gives "unknown"."""
        results = []
        for item in texts:
            try:
                results.append(self.detect_language(item))
            except Exception as exc:  # noqa: BLE001
                logger.warning("Language detection failed for item: %s", exc)
                results.append(dict(UNKNOWN))
        return results

    def detection_report(self, texts, true_languages) -> dict:
        """Accuracy against known languages.

        Returns:
            {"accuracy", "reliable_share", "accuracy_reliable" (on reliable ones only),
             "per_language": DataFrame, "details": DataFrame}
        """
        results = pd.DataFrame(self.detect_batch(texts))
        results["true"] = list(true_languages)
        results["correct"] = results["language"] == results["true"]
        reliable = results[results["reliable"]]
        per_lang = results.groupby("true").agg(
            texts=("correct", "size"), accuracy=("correct", "mean"),
            avg_confidence=("confidence", "mean"), reliable_share=("reliable", "mean")).round(3)
        return {"accuracy": round(float(results["correct"].mean()), 4),
                "reliable_share": round(float(results["reliable"].mean()), 4),
                "accuracy_reliable": round(float(reliable["correct"].mean()), 4) if len(reliable) else None,
                "per_language": per_lang, "details": results}
