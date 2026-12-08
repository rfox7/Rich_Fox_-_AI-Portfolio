"""
Content enhancement and insight generation - NEW for the final project.

Course modules: 10-11. Guidance notebook class: ContentEnhancer.
Requirement: "Content Enhancement: Add contextual information and insights".

enhance_article()  - one article plus context: related articles, background on its
                     key people/organizations/places, and how its tone compares
                     with other articles in the same category.
generate_insights() - plain-English findings across many articles.
"""

import re

import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

WIKIPEDIA_SUMMARY_URL = "https://en.wikipedia.org/api/rest_v1/page/summary/{}"
_TITLES = re.compile(r"^(?:mr|mrs|ms|miss|dr|sir|dame|lord|lady|prof|professor|president|"
                     r"prime minister|chancellor|minister|secretary|senator|judge|king|queen|"
                     r"prince|princess|chief executive|ceo)\.?\s+", re.IGNORECASE)
_USER_AGENT = "NewsBot2.0 student project (HCC ITAI 2373)"


def _pct(x: float) -> str:
    return f"{x:.0%}"


def _tone_word(score: float) -> str:
    if score >= settings.SENTIMENT_POSITIVE_THRESHOLD:
        return "positive"
    if score <= settings.SENTIMENT_NEGATIVE_THRESHOLD:
        return "negative"
    return "neutral"


class ContentEnhancer:
    """Adds context to an article and pulls insights out of a group of articles.

    All helpers are optional - each part of the output is skipped if the tool it
    needs wasn't given:
        entity_mapper  - EntityRelationshipMapper (key entities)
        search_engine  - SemanticSearchEngine with encode_documents() already run
                         (related articles, and the corpus used for background/tone)
        sentiment      - SentimentEvolutionTracker (tone)
        summarizer     - IntelligentSummarizer (headline + short summary)
        classifier     - AdvancedNewsClassifier (category when none is given)
        graph          - knowledge graph from build_knowledge_graph (who an entity
                         usually appears with)
    """

    def __init__(self, entity_mapper=None, search_engine=None, sentiment=None, topics=None,
                 summarizer=None, classifier=None, graph=None):
        self.entity_mapper = entity_mapper
        self.search_engine = search_engine
        self.sentiment = sentiment
        self.topics = topics
        self.summarizer = summarizer
        self.classifier = classifier
        self.graph = graph
        self._scored_corpus = None  # corpus with a compound tone column, made once

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    def _corpus(self):
        """(DataFrame, texts) of the search engine's articles, or (None, None)."""
        se = self.search_engine
        if se is None or se.documents is None:
            return None, None
        return se.documents, se.texts

    def _corpus_with_tone(self):
        docs, texts = self._corpus()
        if docs is None or self.sentiment is None:
            return None
        if self._scored_corpus is None:
            if "compound" in docs.columns:
                self._scored_corpus = docs
            else:
                logger.info("Scoring the tone of %d corpus articles (once)...", len(docs))
                tmp = docs.assign(_text=texts)
                title_col = "title" if "title" in docs.columns else "_text"
                self._scored_corpus = self.sentiment.score_articles(
                    tmp, title_col=title_col, content_col="_text").drop(columns="_text")
        return self._scored_corpus

    @staticmethod
    def wikipedia_summary(name: str, sentences: int = 2, timeout: float = 5.0):
        """First sentences of the entity's Wikipedia page, or None (no page, a
        disambiguation page, or no internet). Note this is today's Wikipedia, so
        it can describe things that happened after the article was written.
        It doesn't check that the page is the right one - see _wikipedia_background."""
        try:
            import requests
            resp = requests.get(WIKIPEDIA_SUMMARY_URL.format(name.replace(" ", "_")),
                                headers={"User-Agent": _USER_AGENT}, timeout=timeout)
            if resp.status_code != 200:
                return None
            data = resp.json()
            if data.get("type") == "disambiguation" or not data.get("extract"):
                return None
            from src.language_models.summarizer import split_sentences
            return " ".join(split_sentences(data["extract"])[:sentences])
        except Exception:  # noqa: BLE001 - offline, timeout, bad JSON
            return None

    def _wikipedia_background(self, name: str, label: str, text: str):
        """Wikipedia summary only when it's likely about the right thing.

        A one-word person name ("Fox", "Sandra") is skipped - it usually finds the
        wrong page (the animal). Otherwise the summary must be close in meaning to
        the article (embedding similarity >= WIKIPEDIA_MIN_SIMILARITY), when a
        search engine is available to measure that.

        Returns (summary or None, reason)."""
        if label == "PERSON" and len(name.split()) < 2:
            return None, "one-word name - too ambiguous to look up"
        summary = self.wikipedia_summary(name)
        if summary is None:
            return None, "no Wikipedia page found"
        se = self.search_engine
        if se is not None and (se.model is not None or se.doc_embeddings is not None):
            try:
                a, b = se._encode([summary, text[:2000]])
                sim = float(a @ b)
                if sim < settings.WIKIPEDIA_MIN_SIMILARITY:
                    return None, f"Wikipedia page looks unrelated (similarity {sim:.2f})"
            except Exception:  # noqa: BLE001 - keep the summary if the check can't run
                pass
        return summary, "ok"

    @staticmethod
    def _strip_title(name: str) -> str:
        """'Mrs Howard' -> 'Howard', 'Prime Minister Tony Blair' -> 'Tony Blair'."""
        previous = None
        while previous != name:
            previous, name = name, _TITLES.sub("", name).strip()
        return name

    def _key_entities(self, text: str, n: int) -> list:
        """Key people/organizations/places in one article, most-mentioned first.

        Titles are dropped, and a one-word name is counted under the full name it
        belongs to when exactly one full name in the article matches it
        ("Fox" -> "Liam Fox", "Sandra" -> "Sandra Howard"). If two full names match
        ("Howard" with both Michael and Sandra Howard), it stays on its own.
        """
        counts, labels = {}, {}
        for e in self.entity_mapper.extract_entities(text):
            if e["label"] not in settings.KEY_ENTITY_LABELS:
                continue
            name = self.entity_mapper.canonical_name(e["text"])
            if e["label"] == "PERSON":  # only people - "Lord of the Rings" keeps its "Lord"
                name = self._strip_title(name)
            if not name:
                continue
            counts[name] = counts.get(name, 0) + 1
            labels.setdefault(name, e["label"])
        for short in [k for k in counts if len(k.split()) == 1]:
            matches = [full for full in counts if len(full.split()) > 1
                       and labels[full] == labels[short]
                       and short.lower() in (full.split()[0].lower(), full.split()[-1].lower())]
            if len(matches) == 1:
                counts[matches[0]] += counts.pop(short)
        ranked = sorted(counts.items(), key=lambda kv: -kv[1])[:n]
        return [(name, labels[name], k) for name, k in ranked]

    def _corpus_background(self, name: str) -> dict:
        """How often the corpus mentions an entity and in which categories."""
        docs, texts = self._corpus()
        if docs is None:
            return {}
        pattern = re.compile(r"\b" + re.escape(name) + r"\b", re.IGNORECASE)
        hits = [i for i, t in enumerate(texts) if pattern.search(t)]
        info = {"corpus_articles": len(hits)}
        shares = (docs.iloc[hits]["category"].value_counts(normalize=True)
                  if hits and "category" in docs.columns else [])
        if len(shares):
            info["main_category"] = shares.index[0]
            info["main_category_share"] = round(float(shares.iloc[0]), 2)
        return info

    def _graph_neighbours(self, name: str, n: int = 3) -> list:
        if self.graph is None:
            return []
        from src.analysis.ner_extractor import EntityRelationshipMapper
        try:
            node = EntityRelationshipMapper._resolve_name(self.graph, name)
        except ValueError:
            return []
        nbrs = sorted(self.graph[node].items(), key=lambda kv: kv[1].get("weight", 0), reverse=True)
        return [other for other, _ in nbrs[:n]]

    # ------------------------------------------------------------------
    # One article
    # ------------------------------------------------------------------
    def enhance_article(self, text: str, title: str = None, category: str = None,
                        article_index: int = None, n_related: int = 3, n_entities: int = 3,
                        use_wikipedia: bool = False) -> dict:
        """The article plus extra context.

        Args:
            text: the article.
            title: its headline, if it has one.
            category: its category; if missing, taken from the corpus row
                (article_index) or predicted with the classifier.
            article_index: the article's row in the search engine's corpus, if it is
                one of them (so it isn't returned as its own related article).
            use_wikipedia: also fetch a 2-sentence Wikipedia summary per entity
                (needs internet).

        Returns:
            dict with headline/summary, category, tone, related_articles, entities
            (each with background) and notes - plain-English sentences.
        """
        out = {"title": title, "category": category, "notes": []}
        notes = out["notes"]
        docs, _ = self._corpus()

        # Category
        if out["category"] is None and article_index is not None and docs is not None \
                and "category" in docs.columns:
            out["category"] = docs.iloc[article_index]["category"]
        if out["category"] is None and self.classifier is not None:
            pred = self.classifier.predict_with_confidence(title or "", text)
            out["category"] = pred["category"]
            notes.append(f"Predicted category: {pred['category']} ({pred['confidence']:.0%} confident).")

        # Headline + summary
        if self.summarizer is not None:
            out["headline"] = self.summarizer.generate_headline(text)
            out["summary"] = self.summarizer.summarize_article(text, "brief")

        # Tone vs. its category
        if self.sentiment is not None:
            tone = self.sentiment.analyze_article_sentiment(text)
            out["tone"] = {"compound": tone["compound"], "label": tone["sentiment_label"]}
            corpus = self._corpus_with_tone()
            if corpus is not None and out["category"] is not None and "category" in corpus.columns:
                same = corpus.loc[corpus["category"] == out["category"], "compound"]
                if article_index is not None:
                    same = same.drop(index=article_index, errors="ignore")
                if len(same):
                    share_below = float((same < tone["compound"]).mean())
                    out["tone"].update({"category_average": round(float(same.mean()), 4),
                                        "more_positive_than": round(share_below, 2)})
                    if share_below >= 0.5:
                        notes.append(f"Tone is {tone['sentiment_label']} ({tone['compound']:+.2f}), "
                                     f"more positive than {_pct(share_below)} of "
                                     f"{out['category']} articles (average {same.mean():+.2f}).")
                    else:
                        notes.append(f"Tone is {tone['sentiment_label']} ({tone['compound']:+.2f}), "
                                     f"more negative than {_pct(1 - share_below)} of "
                                     f"{out['category']} articles (average {same.mean():+.2f}).")

        # Related articles
        if self.search_engine is not None and self.search_engine.doc_embeddings is not None:
            if article_index is not None:
                related = self.search_engine.find_similar_articles(article_index, top_k=n_related)
            else:
                related = [r for r in self.search_engine.semantic_search(text, top_k=n_related + 1)
                           if r["score"] < settings.DUPLICATE_SIMILARITY][:n_related]
            out["related_articles"] = related
            if related:
                notes.append("Related coverage: " + "; ".join(
                    f"\"{r.get('title', r['snippet'][:60])}\" ({r['score']:.2f})" for r in related))

        # Key entities + background
        if self.entity_mapper is not None:
            entities = []
            for name, label, n in self._key_entities(text, n_entities):
                info = {"name": name, "label": label, "mentions": n,
                        **self._corpus_background(name)}
                nbrs = self._graph_neighbours(name)
                if nbrs:
                    info["often_with"] = nbrs
                if use_wikipedia:
                    info["wikipedia"], info["wikipedia_note"] = self._wikipedia_background(name, label, text)
                entities.append(info)
                line = f"{name} ({label}) is mentioned {n} time{'s' if n > 1 else ''}"
                if info.get("corpus_articles"):
                    line += (f"; it appears in {info['corpus_articles']} "
                             f"article{'s' if info['corpus_articles'] > 1 else ''} overall")
                    if "main_category" in info:
                        line += f", mostly {info['main_category']} ({_pct(info['main_category_share'])})"
                if nbrs:
                    line += f", usually alongside {', '.join(nbrs)}"
                notes.append(line + ".")
            out["entities"] = entities
        return out

    # ------------------------------------------------------------------
    # Many articles
    # ------------------------------------------------------------------
    def generate_insights(self, df: pd.DataFrame, graph=None, max_insights: int = 12,
                          min_month_articles: int = 10) -> list:
        """Plain-English findings across a set of articles.

        Uses whichever columns exist: category, compound/sentiment_label (scored
        here if missing and a sentiment tracker was given), title, date, source,
        language, dominant_non_neutral (emotions). Pass a knowledge graph for the
        most-mentioned entities. Months with fewer than ``min_month_articles``
        articles are left out of the best/worst month (too few to mean anything).
        """
        if df is None or len(df) == 0:
            return ["No articles to analyze."]
        df = df.copy()
        insights = []
        n = len(df)
        has_cat = "category" in df.columns and df["category"].notna().any()

        if has_cat:
            shares = df["category"].value_counts(normalize=True)
            insights.append(f"{n:,} articles across {len(shares)} categories; the biggest is "
                            f"{shares.index[0]} ({_pct(shares.iloc[0])}) and the smallest "
                            f"{shares.index[-1]} ({_pct(shares.iloc[-1])}).")
        else:
            insights.append(f"{n:,} articles.")

        if "compound" not in df.columns and self.sentiment is not None and "content" in df.columns:
            title_col = "title" if "title" in df.columns else "content"
            df = self.sentiment.score_articles(df, title_col=title_col, content_col="content")
        if "compound" in df.columns:
            if "sentiment_label" not in df.columns:
                df["sentiment_label"] = df["compound"].apply(_tone_word)
            mix = df["sentiment_label"].value_counts(normalize=True)
            insights.append(f"Overall tone is {_tone_word(df['compound'].mean())} "
                            f"(average {df['compound'].mean():+.2f}): {_pct(mix.get('positive', 0))} positive, "
                            f"{_pct(mix.get('neutral', 0))} neutral, {_pct(mix.get('negative', 0))} negative.")
            if has_cat:
                by_cat = df.groupby("category").agg(
                    tone=("compound", "mean"),
                    negative=("sentiment_label", lambda s: (s == "negative").mean()))
                low, high = by_cat["tone"].idxmin(), by_cat["tone"].idxmax()
                insights.append(f"{low} coverage was the most negative: {_pct(by_cat.loc[low, 'negative'])} "
                                f"of its articles scored negative (average {by_cat.loc[low, 'tone']:+.2f}).")
                insights.append(f"{high} coverage was the most positive (average "
                                f"{by_cat.loc[high, 'tone']:+.2f}; only {_pct(by_cat.loc[high, 'negative'])} negative).")
            if "title" in df.columns:
                worst = df.loc[df["compound"].idxmin()]
                insights.append(f"Most negative article: \"{worst['title']}\" ({worst['compound']:+.2f}).")

        if "dominant_non_neutral" in df.columns and df["dominant_non_neutral"].notna().any():
            emo = df["dominant_non_neutral"].value_counts(normalize=True)
            line = f"Apart from neutral, the most common emotion is {emo.index[0]} ({_pct(emo.iloc[0])} of articles)"
            if has_cat:
                top = df.groupby("category")["dominant_non_neutral"].agg(
                    lambda s: s.value_counts().index[0] if s.notna().any() else None).dropna()
                odd = top[top != emo.index[0]]
                if len(odd):
                    line += "; exceptions: " + ", ".join(f"{c} leans {e}" for c, e in odd.items())
            insights.append(line + ".")

        if "date" in df.columns:
            dates = pd.to_datetime(df["date"], errors="coerce", utc=True).dt.tz_localize(None)
            if dates.notna().sum() >= 10:
                month = dates.dt.to_period("M")
                counts = month.value_counts()
                insights.append(f"Articles run from {dates.min():%b %Y} to {dates.max():%b %Y}; "
                                f"the busiest month was {counts.index[0].strftime('%b %Y')} "
                                f"({counts.iloc[0]:,} articles).")
                if "compound" in df.columns and month.nunique() >= 2:
                    monthly = df.assign(_m=month).groupby("_m")["compound"].agg(["mean", "size"])
                    monthly = monthly[monthly["size"] >= min_month_articles]
                    if len(monthly) >= 2:
                        low, high = monthly["mean"].idxmin(), monthly["mean"].idxmax()
                        insights.append(f"Most negative month: {low.strftime('%b %Y')} "
                                        f"({monthly.loc[low, 'mean']:+.2f}); most positive: "
                                        f"{high.strftime('%b %Y')} ({monthly.loc[high, 'mean']:+.2f}).")

        for col, what in (("language", "languages"), ("source", "sources")):
            if col in df.columns and df[col].nunique() > 1:
                vc = df[col].value_counts(normalize=True)
                insights.append(f"{df[col].nunique()} {what}; the largest is {vc.index[0]} ({_pct(vc.iloc[0])}).")

        graph = graph if graph is not None else self.graph
        if graph is not None and graph.number_of_nodes():
            from src.analysis.ner_extractor import EntityRelationshipMapper
            top = EntityRelationshipMapper.top_entities(graph, n=3)
            insights.append("Most-mentioned entities: " + ", ".join(
                f"{r.entity} ({r.articles} articles)" for r in top.itertuples()) + ".")

        return insights[:max_insights]

    def detect_information_gaps(self, df, topic: str) -> list:
        """TODO (optional): Which sources/languages/entities are missing from coverage."""
        raise NotImplementedError("TODO: information gaps")
