"""
Text summarization - NEW for the final project (part of Language Models, 20 points).

Course module: 10. Guidance notebook class: IntelligentSummarizer.

Two methods:
    - Extractive: picks the article's most important sentences (TF-IDF scores).
      Fast, needs no GPU and no download, and is the fallback when BART can't load.
    - Abstractive: facebook/bart-large-cnn writes a new summary in its own words.
      Loaded with AutoModelForSeq2SeqLM + generate(), not pipeline("summarization"),
      because Transformers v5 removed the summarization pipeline.
"""

import re

from sklearn.feature_extraction.text import TfidfVectorizer

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

SUMMARY_LENGTHS = {  # (min, max) new tokens BART may write
    "brief": (20, 60),
    "balanced": (40, 120),
    "detailed": (80, 200),
}
HEADLINE_LENGTH = (6, 40)  # room to finish a sentence; only the first sentence is kept

# BART-large-CNN's own generation settings, passed explicitly so they apply on any version
_BART_GENERATION = {"num_beams": 4, "length_penalty": 2.0, "no_repeat_ngram_size": 3,
                    "early_stopping": True}

_FALLBACK_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(])")


def split_sentences(text: str) -> list:
    """Split text into sentences (NLTK punkt; a simple regex if NLTK data is missing)."""
    text = " ".join(str(text or "").split())
    if not text:
        return []
    try:
        from nltk.tokenize import sent_tokenize
        try:
            sentences = sent_tokenize(text)
        except LookupError:
            import nltk
            nltk.download("punkt", quiet=True)
            nltk.download("punkt_tab", quiet=True)
            sentences = sent_tokenize(text)
    except Exception:  # noqa: BLE001 - no NLTK at all
        sentences = _FALLBACK_SPLIT.split(text)
    return [s.strip() for s in sentences if s.strip()]


class IntelligentSummarizer:
    """Short summaries of one article or a group of articles.

    Example:
        >>> summ = IntelligentSummarizer()
        >>> summ.summarize_extractive(article_text)          # no GPU needed
        >>> summ.summarize_article(article_text, "brief")     # BART
        >>> summ.generate_headline(article_text)
    """

    def __init__(self, model_name: str = settings.SUMMARIZER_MODEL, use_transformer: bool = True,
                 device: str = None):
        self._device = device   # "cpu" / "cuda"; None = GPU if there is one
        self.model_name = model_name
        self.use_transformer = use_transformer
        self.tokenizer = None
        self.model = None   # loaded on first use - BART is ~1.6 GB
        self.device = "cpu"
        self.last_method = None  # "bart" or "extractive" - what the last call actually used

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------
    def _load(self):
        """Load BART once. Returns True if it's ready; False means use the extractive fallback."""
        if not self.use_transformer:        # switched off (even if BART is already loaded)
            return False
        if self.model is not None:
            return True
        try:
            import torch
            from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

            self.device = self._device or ("cuda" if torch.cuda.is_available() else "cpu")
            logger.info("Loading %s on %s (first time downloads ~1.6 GB)...",
                        self.model_name, self.device)
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self.model = AutoModelForSeq2SeqLM.from_pretrained(self.model_name).to(self.device)
            self.model.eval()
            self._quiet_generation_config()
            if self.device == "cpu":
                logger.warning("No GPU found - BART will be slow (about 10-30 s per article).")
            return True
        except Exception as err:  # noqa: BLE001 - any load failure -> fallback
            logger.warning("Couldn't load %s (%s). Using extractive summaries instead.",
                           self.model_name, err)
            self.use_transformer = False
            return False

    def _quiet_generation_config(self):
        """BART-large-CNN ships with max_length=142 / min_length=56. We set lengths with
        max_new_tokens / min_new_tokens instead, so reset the old ones to the library
        defaults - otherwise Transformers prints a warning on every call. Also set
        forced_bos_token_id=0, which the model needs and Transformers v5 asks for."""
        from transformers import GenerationConfig

        defaults = GenerationConfig()
        gc = self.model.generation_config
        gc.max_length = defaults.max_length
        gc.min_length = defaults.min_length
        gc.forced_bos_token_id = 0

    def _generate(self, texts, min_new: int, max_new: int, batch_size: int) -> list:
        """Run BART on a list of texts. Input is cut to SUMMARIZER_MAX_INPUT_TOKENS."""
        import torch

        outputs = []
        for start in range(0, len(texts), batch_size):
            batch = [" ".join(str(t).split()) for t in texts[start:start + batch_size]]
            enc = self.tokenizer(batch, truncation=True, padding=True, return_tensors="pt",
                                 max_length=settings.SUMMARIZER_MAX_INPUT_TOKENS).to(self.device)
            # Don't ask for a summary longer than a short input
            longest = int(enc["attention_mask"].sum(dim=1).max())
            max_tokens = max(8, min(max_new, longest))
            min_tokens = min(min_new, max_tokens // 2)
            with torch.no_grad():
                ids = self.model.generate(**enc, min_new_tokens=min_tokens,
                                          max_new_tokens=max_tokens, **_BART_GENERATION)
            outputs.extend(s.strip() for s in
                           self.tokenizer.batch_decode(ids, skip_special_tokens=True))
        return outputs

    @staticmethod
    def _check_type(summary_type: str):
        if summary_type not in SUMMARY_LENGTHS:
            raise ValueError(f"summary_type must be one of {list(SUMMARY_LENGTHS)}, "
                             f"not {summary_type!r}")

    # ------------------------------------------------------------------
    # Extractive (no model)
    # ------------------------------------------------------------------
    def summarize_extractive(self, text: str, n_sentences: int = 3) -> str:
        """The n most important sentences, kept in their original order.

        Each sentence's score is the sum of its words' TF-IDF weights, where the
        "documents" are the article's own sentences - so words that matter in this
        article but don't appear in every sentence score highest.
        """
        sentences = split_sentences(text)
        if len(sentences) <= n_sentences:
            self.last_method = "extractive"
            return " ".join(sentences)
        try:
            tfidf = TfidfVectorizer(stop_words="english").fit_transform(sentences)
            scores = tfidf.sum(axis=1).A1
        except ValueError:  # only stop words - keep the opening sentences
            scores = [-i for i in range(len(sentences))]
        top = sorted(sorted(range(len(sentences)), key=lambda i: scores[i], reverse=True)[:n_sentences])
        self.last_method = "extractive"
        return " ".join(sentences[i] for i in top)

    # ------------------------------------------------------------------
    # Abstractive (BART, falls back to extractive)
    # ------------------------------------------------------------------
    def summarize_article(self, text: str, summary_type: str = "balanced") -> str:
        """Summary of one article in BART's own words.

        Args:
            summary_type: "brief" (~1-2 sentences), "balanced" (~3) or "detailed" (~5).

        Falls back to an extractive summary of matching size if BART is unavailable.
        """
        return self.summarize_many([text], summary_type)[0]

    def summarize_many(self, texts, summary_type: str = "balanced",
                       batch_size: int = settings.SUMMARIZER_BATCH_SIZE) -> list:
        """Summaries for a list of articles in batches (much faster on a GPU)."""
        self._check_type(summary_type)
        texts = [str(t or "") for t in texts]
        if self._load():
            try:
                min_new, max_new = SUMMARY_LENGTHS[summary_type]
                results = self._generate(texts, min_new, max_new, batch_size)
                self.last_method = "bart"
                return [r if t.strip() else "" for r, t in zip(results, texts)]
            except Exception as err:  # noqa: BLE001 - e.g. GPU out of memory
                logger.warning("BART failed (%s); using extractive summaries.", err)
        n = settings.EXTRACTIVE_SENTENCES[summary_type]
        return [self.summarize_extractive(t, n) for t in texts]

    def summarize_multiple_articles(self, texts, focus_topic: str = None,
                                    summary_type: str = "balanced") -> str:
        """One summary across several articles.

        Each article is summarized briefly first, then the brief summaries are
        summarized together. With ``focus_topic``, only articles that mention it
        (case-insensitive) are used.
        """
        texts = [str(t) for t in texts if str(t or "").strip()]
        if focus_topic:
            matching = [t for t in texts if focus_topic.lower() in t.lower()]
            if not matching:
                return f"None of the {len(texts)} articles mention '{focus_topic}'."
            texts = matching
        if not texts:
            return ""
        briefs = self.summarize_many(texts, "brief")
        combined = " ".join(briefs)
        if self.last_method == "bart":
            return self.summarize_many([combined], summary_type)[0]
        return self.summarize_extractive(combined, settings.EXTRACTIVE_SENTENCES[summary_type])

    def generate_headline(self, text: str) -> str:
        """A one-line headline (useful because BBC articles have none).

        BART-large-CNN wasn't trained to write headlines, so this asks it for a very
        short summary and keeps the first complete sentence (so it's never cut off
        mid-sentence, but can be longer than a real headline). Fallback: the top
        extractive sentence cut to 12 words.
        """
        if not str(text or "").strip():
            return ""
        if self._load():
            try:
                short = self._generate([text], *HEADLINE_LENGTH, batch_size=1)[0]
                self.last_method = "bart"
                first = split_sentences(short)
                return (first[0] if first else short).rstrip(".")
            except Exception as err:  # noqa: BLE001
                logger.warning("BART headline failed (%s); using extractive.", err)
        words = self.summarize_extractive(text, 1).split()
        return " ".join(words[:12]).rstrip(".,;:") + ("..." if len(words) > 12 else "")

    def assess_summary_quality(self, reference: str, summary: str) -> dict:
        """ROUGE-1/2/L F1 against a reference summary (see src/utils/evaluation.py)."""
        from src.utils.evaluation import rouge_scores
        return rouge_scores(reference, summary)
