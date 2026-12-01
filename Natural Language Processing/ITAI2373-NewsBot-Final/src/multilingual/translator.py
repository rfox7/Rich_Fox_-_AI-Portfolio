"""
Translation - NEW for the final project.

Course module: 11. Requirement: "Translation Integration: Seamless
cross-language content access" with quality assessment.
Free option that needs no API key: Helsinki-NLP MarianMT models on Hugging Face.
"""

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class Translator:
    """Translates articles into a target language (English by default)."""

    def __init__(self, target_language: str = settings.DEFAULT_TARGET_LANGUAGE):
        self.target_language = target_language
        self._models = {}  # cache: (src, tgt) -> transformers pipeline

    def _get_pipeline(self, source_language: str, target_language: str):
        """TODO: Load and cache transformers.pipeline("translation",
        model=settings.TRANSLATION_MODEL_PATTERN.format(src=..., tgt=...))."""
        raise NotImplementedError("TODO: load translation model")

    def translate_text(self, text: str, source_language: str,
                       target_language: str = None) -> dict:
        """TODO: Return {"translation", "source_language", "target_language"}.
        Split long articles into sentences/chunks first - MarianMT handles ~512 tokens."""
        raise NotImplementedError("TODO: translation")

    def assess_translation_quality(self, original: str, translated: str,
                                   source_language: str) -> dict:
        """TODO: Back-translation check - translate back to the source language and
        compare with the original (BLEU via sacrebleu, or embedding similarity)."""
        raise NotImplementedError("TODO: translation quality")
