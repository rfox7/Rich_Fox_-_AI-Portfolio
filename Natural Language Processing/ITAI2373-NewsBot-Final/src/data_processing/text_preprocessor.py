"""
Text preprocessing - enhanced from the midterm.

Midterm functions ``clean_text`` and ``preprocess_text`` are kept as-is so
results match. New for the final: ``keep_case`` option, because the NER and
entity-relationship steps need capital letters (lowercase text was a known
midterm limitation).
"""

import re

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

_NLTK_PACKAGES = [
    "punkt", "punkt_tab", "stopwords", "wordnet", "vader_lexicon",
    "averaged_perceptron_tagger", "averaged_perceptron_tagger_eng", "universal_tagset",
]


def download_nltk_data() -> None:
    """Download the NLTK data packages NewsBot needs (safe to call more than once)."""
    for pkg in _NLTK_PACKAGES:
        nltk.download(pkg, quiet=True)


class TextPreprocessor:
    """Cleans and normalizes article text.

    Example:
        >>> pre = TextPreprocessor()
        >>> pre.preprocess("Apple Inc. announced record earnings!")
        'apple inc announced record earning'
    """

    def __init__(self, remove_stopwords: bool = True, lemmatize: bool = True):
        download_nltk_data()
        self.remove_stopwords = remove_stopwords
        self.lemmatize = lemmatize
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words("english"))

    # ------------------------------------------------------------------
    # Midterm functions
    # ------------------------------------------------------------------
    @staticmethod
    def clean_text(text, keep_case: bool = False) -> str:
        """Remove HTML, URLs, emails, numbers and symbols; collapse whitespace.

        Args:
            text: Raw article text. ``None``/NaN returns an empty string.
            keep_case: If True, do not lowercase (use this before NER).
        """
        if text is None or (isinstance(text, float) and text != text):  # NaN check
            return ""
        text = str(text)
        if not keep_case:
            text = text.lower()
        text = re.sub(r"<[^>]+>", "", text)                              # HTML tags
        text = re.sub(r"http\S+|www\S+|https\S+", "", text, flags=re.MULTILINE)  # URLs
        text = re.sub(r"\S+@\S+", "", text)                              # emails
        text = re.sub(r"[^a-zA-Z\s]", " ", text)                         # numbers/symbols
        return re.sub(r"\s+", " ", text).strip()

    def preprocess(self, text) -> str:
        """Full pipeline: clean, tokenize, drop stopwords/short tokens, lemmatize."""
        cleaned = self.clean_text(text)
        if not cleaned:
            return ""
        tokens = word_tokenize(cleaned)
        if self.remove_stopwords:
            tokens = [t for t in tokens
                      if t not in self.stop_words and len(t) >= settings.MIN_TOKEN_LENGTH]
        if self.lemmatize:
            tokens = [self.lemmatizer.lemmatize(t) for t in tokens]
        return " ".join(tokens)

    def preprocess_series(self, texts):
        """Apply :meth:`preprocess` to a pandas Series or list."""
        return [self.preprocess(t) for t in texts]

    # ------------------------------------------------------------------
    # Possible improvements (not needed for this project)
    # ------------------------------------------------------------------
    # - Language-aware stopwords for non-English articles (Module C)
    # - Light cleaning mode for transformer models (they prefer raw text)
