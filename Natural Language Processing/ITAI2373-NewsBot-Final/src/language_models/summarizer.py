"""
Text summarization - NEW for the final project (part of Language Models, 20 points).

Course module: 10. Guidance notebook class: IntelligentSummarizer.
"""

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

SUMMARY_LENGTHS = {  # (min_length, max_length) in tokens for abstractive models
    "brief": (20, 60),
    "balanced": (40, 120),
    "detailed": (80, 200),
}


class IntelligentSummarizer:
    """Short summaries of one article or a group of articles."""

    def __init__(self, model_name: str = settings.SUMMARIZER_MODEL, use_transformer: bool = True):
        self.model_name = model_name
        self.use_transformer = use_transformer
        self._pipeline = None  # loaded on first use - BART is ~1.6 GB

    def _load(self):
        """TODO: Lazy-load transformers.pipeline("summarization", model=self.model_name)."""
        raise NotImplementedError("TODO: load summarization model")

    def summarize_extractive(self, text: str, n_sentences: int = 3) -> str:
        """TODO: Pick the n most important sentences (e.g. highest TF-IDF sentence
        scores or TextRank). Fast, no GPU needed - a good fallback."""
        raise NotImplementedError("TODO: extractive summary")

    def summarize_article(self, text: str, summary_type: str = "balanced") -> str:
        """TODO: Abstractive summary with BART/T5; fall back to extractive if the
        model is unavailable. Truncate input to the model's max length (~1024 tokens)."""
        raise NotImplementedError("TODO: abstractive summary")

    def summarize_multiple_articles(self, texts, focus_topic: str = None) -> str:
        """TODO: One summary across several articles (summarize each, then summarize
        the combined summaries)."""
        raise NotImplementedError("TODO: multi-document summary")

    def generate_headline(self, text: str) -> str:
        """TODO: Very short summary used as a headline (useful because BBC has none)."""
        raise NotImplementedError("TODO: headline generation")

    def assess_summary_quality(self, reference: str, summary: str) -> dict:
        """TODO: ROUGE-1/2/L with the rouge-score package; see src/utils/evaluation.py."""
        raise NotImplementedError("TODO: ROUGE scoring")
