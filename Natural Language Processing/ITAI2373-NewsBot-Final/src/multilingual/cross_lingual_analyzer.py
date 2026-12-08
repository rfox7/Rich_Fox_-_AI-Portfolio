"""
Cross-language analysis - NEW for the final project.

Course modules: 8, 9, 11. Requirements: "Cross-Lingual Analysis: Compare
coverage across languages" and "Cultural Context: Understand regional perspectives".

Everything is measured on the English version of each article (the original for
English, a MarianMT translation for the others), so the same English-only tools
(VADER tone, spaCy names, one topic model) can compare all four languages fairly.
"""

from collections import Counter

import numpy as np
import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

PLACE_LABELS = {"GPE", "LOC", "FAC"}
GROUP_LABELS = {"NORP"}
ORG_LABELS = {"ORG"}
PERSON_LABELS = {"PERSON"}
CONTEXT_LABELS = PLACE_LABELS | GROUP_LABELS | ORG_LABELS | PERSON_LABELS


class CrossLingualAnalyzer:
    """Compares how news is covered in different languages.

    Args:
        detector: LanguageDetector (optional - to fill a missing language column).
        translator: Translator (to make English versions when they're missing).
        sentiment: SentimentEvolutionTracker (tone).
        entity_mapper: EntityRelationshipMapper (names, English spaCy).
        topics: a TopicModeler; if it isn't fitted, an NMF model is fitted on the
            English versions of all articles so every language shares the same topics.
    """

    def __init__(self, detector=None, translator=None, sentiment=None,
                 entity_mapper=None, topics=None):
        self.detector = detector
        self.translator = translator
        self.sentiment = sentiment
        self.entity_mapper = entity_mapper
        self.topics = topics
        self.reference = None          # Counter: entity -> English articles mentioning it
        self.reference_size = 0
        self.last_details = None       # per-article tone and topic of the last analysis

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def english_texts(self, df, language_col="language", text_col="text",
                      english_col="text_en") -> pd.Series:
        """English version of every article: ``english_col`` if present, the original
        for English rows, otherwise translated now (needs a translator)."""
        if english_col in df.columns and df[english_col].notna().all():
            return df[english_col].astype(str)
        out = pd.Series(index=df.index, dtype=object)
        if english_col in df.columns:
            out[:] = df[english_col]
        for lang, part in df.groupby(language_col):
            todo = part.index[out.loc[part.index].isna()]
            if not len(todo):
                continue
            if lang == "en":
                out.loc[todo] = df.loc[todo, text_col].astype(str)
            elif self.translator is None:
                raise ValueError(f"{len(todo)} {lang} articles have no English version and no translator was given")
            else:
                out.loc[todo] = self.translator.translate_batch(df.loc[todo, text_col].tolist(), lang)
        return out.astype(str)

    def _entities(self, texts) -> list:
        """Per article: set of (canonical name, label) for people/orgs/places/groups."""
        mapper = self.entity_mapper
        if mapper is None:
            from src.analysis.ner_extractor import EntityRelationshipMapper
            mapper = self.entity_mapper = EntityRelationshipMapper()
        found = []
        for ents in mapper.extract_entities_batch(list(texts)):
            names = set()
            for e in ents:
                if e["label"] in CONTEXT_LABELS:
                    name = self.tidy_name(mapper.canonical_name(e["text"]))
                    if name:
                        names.add((name, e["label"]))
            found.append(names)
        return found

    @staticmethod
    def tidy_name(name: str) -> str:
        """Drop names that are translation or page clutter, and even out capitals.

        "" for names with digits (street addresses, dates), more than 5 words, or a
        word repeated 3+ times ("F Fest Fest Fest..."); "CONGRESS" -> "Congress".
        """
        name = " ".join(str(name or "").split())
        words = name.split()
        if len(name) < 2 or any(ch.isdigit() for ch in name) or len(words) > 5:
            return ""
        if words and max(words.count(w) for w in words) >= 3:
            return ""
        if name.isupper() and len(name) > 5:
            name = name.title()
        return name

    # ------------------------------------------------------------------
    # Comparison
    # ------------------------------------------------------------------
    def analyze_cross_lingual(self, df, language_col: str = "language", text_col: str = "text",
                              english_col: str = "text_en", n_entities: int = 5,
                              n_topic_words: int = 3, n_topics: int = 8) -> dict:
        """For each language: article count, average tone (on the English version),
        top entities and top topics.

        Args:
            df: articles with a language column, the original text and (ideally) an
                English version in ``english_col``.
            n_topics: topics to fit when no fitted TopicModeler was given.

        Returns:
            {"summary": one row per language,
             "topic_shares": language x topic table (average share of coverage),
             "entities": {language: Counter of names (articles mentioning them)}}
        """
        if language_col not in df.columns:
            if self.detector is None:
                raise ValueError(f"No '{language_col}' column and no detector to fill it")
            df = df.assign(**{language_col: [r["language"] for r in self.detector.detect_batch(df[text_col])]})
        df = df.reset_index(drop=True)
        english = self.english_texts(df, language_col, text_col, english_col).reset_index(drop=True)

        # Tone
        if self.sentiment is None:
            from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
            self.sentiment = SentimentEvolutionTracker()
        tones = [self.sentiment.analyze_article_sentiment(t) for t in english]
        details = pd.DataFrame({"language": df[language_col],
                                "compound": [t["compound"] for t in tones],
                                "sentiment_label": [t["sentiment_label"] for t in tones]})

        # Topics - one model for all languages, fitted on the English versions
        from src.data_processing.text_preprocessor import TextPreprocessor
        processed = TextPreprocessor().preprocess_series(english)
        if self.topics is None:
            from src.analysis.topic_modeler import TopicModeler
            self.topics = TopicModeler(n_topics=n_topics, method="nmf")
        if self.topics.doc_topic_matrix is None or len(self.topics.doc_topic_matrix) != len(df):
            self.topics.fit_transform(processed)
        names = self.topics.get_topic_names()
        shares = self.topics._topic_shares()
        topic_shares = pd.DataFrame(shares, columns=[names[i] for i in range(shares.shape[1])])
        topic_shares["language"] = details["language"].to_numpy()
        topic_by_lang = topic_shares.groupby("language").mean().round(3)
        details["main_topic"] = [names[i] for i in shares.argmax(axis=1)]

        # Entities
        per_article = self._entities(english)
        entity_counts = {}
        for lang in details["language"].unique():
            c = Counter()
            for names_set, l in zip(per_article, details["language"]):
                if l == lang:
                    c.update(n for n, _ in names_set)
            entity_counts[lang] = c

        rows = []
        for lang, part in details.groupby("language"):
            mix = part["sentiment_label"].value_counts(normalize=True)
            top_topics = topic_by_lang.loc[lang].sort_values(ascending=False).head(n_topic_words)
            rows.append({
                "language": lang, "articles": len(part),
                "avg_tone": round(float(part["compound"].mean()), 3),
                "positive": round(float(mix.get("positive", 0)), 3),
                "negative": round(float(mix.get("negative", 0)), 3),
                "top_entities": ", ".join(f"{n} ({k})" for n, k in entity_counts[lang].most_common(n_entities)),
                "top_topics": ", ".join(f"{t} ({v:.0%})" for t, v in top_topics.items()),
            })
        self.last_details = details
        return {"summary": pd.DataFrame(rows).set_index("language"),
                "topic_shares": topic_by_lang, "entities": entity_counts}

    def compare_story_coverage(self, df, query: str) -> dict:
        """TODO (optional): Find the same story in each language (multilingual embeddings
        such as 'paraphrase-multilingual-MiniLM-L12-v2') and compare tone and focus."""
        raise NotImplementedError("TODO: story coverage comparison")

    # ------------------------------------------------------------------
    # Cultural context
    # ------------------------------------------------------------------
    def build_reference(self, english_texts) -> Counter:
        """Count how many English articles mention each name. Names that English news
        rarely mentions are the ones an English-speaking reader may need explained."""
        per_article = self._entities(english_texts)
        self.reference = Counter(n for names in per_article for n, _ in names)
        self.reference_size = len(per_article)
        return self.reference

    def extract_cultural_context(self, text: str, source_language: str, translation: str = None,
                                 min_english_mentions: int = 2, explain: bool = False) -> dict:
        """Regional references in an article that an outside reader may need explained.

        Names (places, groups, organizations, people) are found with spaCy on the English
        translation. A name "needs context" when English articles mention it fewer than
        ``min_english_mentions`` times (needs build_reference() first; without it, every
        place and group counts as regional).

        Args:
            translation: the English version (translated here if missing).
            explain: add a short Wikipedia summary for up to 3 names that need context
                (only summaries close in meaning to the article are kept).

        Returns:
            {"source_language", "places", "groups", "organizations", "people",
             "needs_context": [{"name", "label", "english_articles"}], "explanations"}
        """
        if translation is None:
            if source_language == "en":
                translation = text
            elif self.translator is None:
                raise ValueError("Give the English translation or a translator")
            else:
                translation = self.translator.translate_text(text, source_language)["translation"]
        found = sorted(self._entities([translation])[0])
        groups = {"places": PLACE_LABELS, "groups": GROUP_LABELS,
                  "organizations": ORG_LABELS, "people": PERSON_LABELS}
        out = {"source_language": source_language,
               **{k: [n for n, l in found if l in labels] for k, labels in groups.items()}}
        needs = []
        for name, label in found:
            seen = self.reference.get(name, 0) if self.reference is not None else None
            regional = (seen < min_english_mentions) if seen is not None else label in PLACE_LABELS | GROUP_LABELS
            if regional:
                needs.append({"name": name, "label": label, "english_articles": seen})
        out["needs_context"] = needs
        out["explanations"] = {}
        if explain:
            from src.language_models.generator import ContentEnhancer
            candidates = [n for n in needs if not (n["label"] == "PERSON" and len(n["name"].split()) < 2)]
            for item in candidates:
                if len(out["explanations"]) == 3:
                    break
                summary = ContentEnhancer.wikipedia_summary(item["name"])
                if summary and self._relevant(summary, translation):
                    out["explanations"][item["name"]] = summary
        return out

    def _relevant(self, summary: str, article: str) -> bool:
        """Keep a Wikipedia summary only if it's close in meaning to the article (same
        check as notebook 04 - stops "CSU" or "Fox" pulling up the wrong page). Without
        an embedding model the summary is kept."""
        embedder = getattr(self.translator, "_embed", None)
        if embedder is None:
            return True
        try:
            a, b = embedder([summary, article[:2000]])
            return float(a @ b) >= settings.WIKIPEDIA_MIN_SIMILARITY
        except Exception:  # noqa: BLE001
            return True
