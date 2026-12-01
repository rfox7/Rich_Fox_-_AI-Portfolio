"""
Language detection - NEW for the final project (part of Multilingual, 20 points).

Course module: 11. Requirement: "Automatically identify article languages"
with confidence scores.
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)


class LanguageDetector:
    """Works out which language an article is written in."""

    def __init__(self, min_confidence: float = 0.80):
        self.min_confidence = min_confidence

    def detect_language(self, text: str) -> dict:
        """TODO: Return {"language": "es", "confidence": 0.99, "reliable": True}.

        Hint: langdetect.detect_langs(text) returns candidates with probabilities.
        Call langdetect.DetectorFactory.seed = 0 once so results repeat.
        Very short text is unreliable - mark reliable=False under ~20 characters.
        """
        raise NotImplementedError("TODO: language detection")

    def detect_batch(self, texts) -> list:
        """TODO: detect_language for many texts (wrap each in try/except)."""
        raise NotImplementedError("TODO: batch detection")
