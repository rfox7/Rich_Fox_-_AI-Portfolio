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
            pending = part.index[out.loc[part.index].isna()]
            if not len(pending):
                continue
            if lang == "en":
                out.loc[pending] = df.loc[pending, text_col].astype(str)
            elif self.translator is None:
                raise ValueError(f"{len(pending)} {lang} articles have no English version and no translator was given")
            else:
                out.loc[pending] = self.translator.translate_batch(df.loc[pending, text_col].tolist(), lang)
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

    # ------------------------------------------------------------------
    # The same story in different languages
    # ------------------------------------------------------------------
    def _embed(self, texts) -> np.ndarray:
        """Multilingual sentence embeddings (normalized). Uses the translator's model
        when there is one, so it's loaded only once."""
        if self.translator is not None and hasattr(self.translator, "_embed"):
            return self.translator._embed(list(texts))
        if getattr(self, "_embedder", None) is None:
            from sentence_transformers import SentenceTransformer
            self._embedder = SentenceTransformer(settings.MULTILINGUAL_EMBEDDING_MODEL)
        return np.asarray(self._embedder.encode(list(texts), normalize_embeddings=True,
                                                convert_to_numpy=True))

    @staticmethod
    def _story_text(df, title_col, text_col, chars=400) -> list:
        """Headline + start of the article: what the story is about, short enough for
        the embedding model (it reads about 128 tokens)."""
        titles = df[title_col].fillna("").astype(str) if title_col in df.columns else ""
        body = df[text_col].fillna("").astype(str).str.slice(0, chars)
        return (titles + ". " + body).str.strip(" .").tolist() if title_col in df.columns else body.tolist()

    def compare_story_coverage(self, df, query: str = None, anchor_language: str = "en",
                               language_col: str = "language", text_col: str = "text",
                               title_col: str = "title", date_col: str = "date",
                               english_col: str = "text_en", min_similarity: float = 0.6,
                               query_min_similarity: float = 0.35, max_days: int = 3,
                               min_languages: int = 2, n_stories: int = 5) -> dict:
        """Find the same story in different languages and compare how each covers it.

        Articles are matched on their ORIGINAL text with a multilingual embedding model
        ('paraphrase-multilingual-MiniLM-L12-v2' puts "Der Papst besucht Kuba" and "The
        Pope visits Cuba" close together), so nothing has to be translated to find
        matches. Only the matched articles are translated, to compare them.

        Two ways to use it:
            - query="pope visits Cuba": the best match in each language for that topic.
            - query=None: stories that ``anchor_language`` articles share with other
              languages - for each anchor article, the closest article in each other
              language published within ``max_days`` days (similarity >= min_similarity).

        For each story and language: headline (in English), website, date, how close it
        is to the story, tone (VADER on the English version) and the names it mentions.
        Names every version mentions are "shared"; names only one language mentions show
        what that language adds or focuses on.

        Returns:
            {"stories": [{"story", "coverage": DataFrame (one row per language),
                          "shared_names", "only_in": {language: names}, "tone_range"}],
             "table": one row per story (languages, average similarity, tone per language)}
        """
        df = df.reset_index(drop=True)
        if language_col not in df.columns:
            raise ValueError(f"No '{language_col}' column")
        emb = self._embed(self._story_text(df, title_col, text_col))
        langs = df[language_col].to_numpy()
        dates = None
        if date_col in df.columns and max_days is not None:
            d = pd.to_datetime(df[date_col], errors="coerce", utc=True, format="mixed")
            dates = (d - pd.Timestamp("1970-01-01", tz="UTC")).dt.total_seconds().to_numpy() / 86400

        groups = []          # (story label, {language: (row index, similarity)})
        if query:
            q = self._embed([query])[0]
            sims = emb @ q
            match = {}
            for lang in pd.unique(langs):
                idx = np.where(langs == lang)[0]
                best = idx[np.argmax(sims[idx])]
                if sims[best] >= query_min_similarity:
                    match[lang] = (int(best), float(sims[best]))
            if match:
                groups.append((query, match))
        else:
            anchors = np.where(langs == anchor_language)[0]
            by_lang = {lang: np.where(langs == lang)[0] for lang in pd.unique(langs) if lang != anchor_language}
            for anchor in anchors:
                match = {anchor_language: (int(anchor), 1.0)}
                for lang, idx in by_lang.items():
                    if dates is not None and not np.isnan(dates[anchor]):
                        idx = idx[np.abs(dates[idx] - dates[anchor]) <= max_days]
                    if not len(idx):
                        continue
                    sims = emb[idx] @ emb[anchor]
                    best = int(np.argmax(sims))
                    if sims[best] >= min_similarity:
                        match[lang] = (int(idx[best]), float(sims[best]))
                if len(match) >= min_languages:
                    groups.append((None, match))
            # strongest matches first; each foreign article belongs to one story only
            groups.sort(key=lambda g: -np.mean([s for l, (_, s) in g[1].items() if l != anchor_language]))
            used, kept = set(), []
            for label, match in groups:
                rows = {i for i, _ in match.values()}
                if rows & used:
                    continue
                used |= rows
                kept.append((label, match))
                if len(kept) == n_stories:
                    break
            groups = kept

        if not groups:
            return {"stories": [], "table": pd.DataFrame()}

        # Translate (if needed) only the matched articles, then tone and names
        rows = sorted({i for _, m in groups for i, _ in m.values()})
        part = df.loc[rows]
        english = self.english_texts(part, language_col, text_col, english_col)
        if title_col in part.columns:
            titles_en = part[title_col].fillna("").astype(str).copy()
            if self.translator is not None:
                for lang, sub in part.groupby(language_col):
                    if lang != "en":
                        titles_en.loc[sub.index] = self.translator.translate_batch(
                            sub[title_col].fillna("").astype(str).tolist(), lang)
        else:
            titles_en = english.str.slice(0, 100)
        if self.sentiment is None:
            from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
            self.sentiment = SentimentEvolutionTracker()
        tone = {i: self.sentiment.analyze_article_sentiment(english[i])["compound"] for i in rows}
        names = dict(zip(rows, ({n for n, _ in s} for s in self._entities(english[rows]))))

        stories, table = [], []
        for label, match in groups:
            order = sorted(match, key=lambda l: (l != anchor_language, l))
            coverage = pd.DataFrame([{
                "language": lang,
                "headline_en": titles_en[i],
                "source": df.at[i, "source"] if "source" in df.columns else None,
                "date": df.at[i, date_col] if date_col in df.columns else None,
                "similarity": round(sim, 3),
                "tone": round(float(tone[i]), 3),
                "names": ", ".join(sorted(names[i])[:8]),
            } for lang in order for i, sim in [match[lang]]]).set_index("language")
            sets = {lang: names[match[lang][0]] for lang in order}
            shared = set.intersection(*sets.values()) if sets else set()
            only_in = {lang: sorted(s - set().union(*(o for l, o in sets.items() if l != lang)))
                       for lang, s in sets.items()}
            story = label or coverage["headline_en"].iloc[0]
            tones = coverage["tone"]
            stories.append({"story": story, "coverage": coverage, "shared_names": sorted(shared),
                             "only_in": only_in,
                             "tone_range": round(float(tones.max() - tones.min()), 3)})
            others = coverage.drop(index=anchor_language, errors="ignore")["similarity"]
            table.append({"story": story, "languages": ", ".join(order),
                          "avg_similarity": round(float(others.mean()), 3) if len(others) else None,
                          **{f"tone_{lang}": coverage.at[lang, "tone"] for lang in order},
                          "shared_names": ", ".join(sorted(shared)[:5])})
        return {"stories": stories, "table": pd.DataFrame(table)}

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
