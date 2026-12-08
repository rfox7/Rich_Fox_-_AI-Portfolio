"""
Topic modeling - NEW for the final project (20 points).

Course module: 9. Guidance notebook class: TopicDiscoveryEngine.

Requirements from the project PDF:
    - LDA implementation to discover hidden topics
    - Topic evolution over time
    - Interactive topic visualization
    - Content clustering using topic distributions

LDA works on word counts (CountVectorizer); NMF works on TF-IDF weights. Both turn
each article into a mix of topics, and each topic into a ranked list of words.
"""

from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import NMF, LatentDirichletAllocation
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, CountVectorizer, TfidfVectorizer

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Words that point to a news theme - used to give topics short human names.
# A topic is named after the theme with the most matches among its top words.
THEME_WORDS = {
    "Politics": ["labour", "tory", "party", "election", "minister", "government", "blair", "brown",
                 "vote", "voter", "campaign", "parliament", "mp", "president", "trump", "clinton",
                 "obama", "republican", "democrat", "senate", "congress", "policy", "political"],
    "Economy & business": ["economy", "growth", "rate", "bank", "market", "price", "sale", "firm",
                           "company", "share", "profit", "business", "investor", "dollar", "oil",
                           "inflation", "stock", "deal", "billion", "financial", "customer"],
    "Sport": ["game", "match", "win", "player", "team", "cup", "england", "champion", "club",
              "season", "coach", "league", "goal", "football", "rugby", "tennis", "olympic",
              "race", "victory", "final", "sport", "score", "wale", "ireland", "athletics",
              "sprinter", "iaaf", "doping", "athlete", "seed", "round", "open"],
    "Film & TV": ["film", "award", "oscar", "actor", "actress", "star", "director", "movie",
                  "festival", "nomination", "show", "tv", "television", "series", "comedy", "box"],
    "Music": ["music", "band", "album", "song", "singer", "chart", "concert", "record", "tour"],
    "Technology": ["technology", "software", "computer", "user", "net", "internet", "online",
                   "mobile", "phone", "digital", "data", "virus", "mail", "website", "device",
                   "apple", "google", "microsoft", "app", "broadband", "gadget"],
    "Games": ["console", "gaming", "xbox", "playstation", "nintendo", "gamers", "videogame"],
    "Health": ["health", "patient", "hospital", "doctor", "medical", "drug", "disease", "cancer",
               "care", "treatment", "nhs", "study"],
    "Crime & courts": ["police", "court", "judge", "case", "trial", "charge", "officer", "crime",
                       "prison", "arrested", "investigation", "law", "attack", "killed"],
    "World & conflict": ["war", "military", "force", "country", "china", "russia", "syria",
                         "security", "terror", "iraq", "refugee", "troop", "isis"],
    "Cars & transport": ["car", "vehicle", "driver", "engine", "motor", "electric", "road",
                         "airline", "flight", "automotive"],
    "Education": ["school", "student", "university", "college", "teacher", "education", "class"],
    "Food & lifestyle": ["food", "restaurant", "recipe", "wine", "beer", "chef", "travel", "hotel",
                         "fashion", "home"],
    "Weather & environment": ["climate", "weather", "storm", "energy", "water", "environment",
                              "carbon", "rain", "flood", "emission"],
}


def suggest_topic_name(words, min_matches: int = 2) -> str:
    """Short human name for a topic from its top words.

    "Politics: labour, election" when at least ``min_matches`` of the words belong to
    one theme in THEME_WORDS; otherwise just the first three words.
    """
    words = [str(w) for w in words]
    best, best_hits = None, 0
    for theme, vocab in THEME_WORDS.items():
        hits = sum(1 for w in words if w in vocab or w.rstrip("s") in vocab)
        if hits > best_hits:
            best, best_hits = theme, hits
    if best and best_hits >= min_matches:
        return f"{best}: {', '.join(words[:2])}"
    return ", ".join(words[:3])


class TopicModeler:
    """Finds the main themes in a set of articles with LDA or NMF."""

    def __init__(self, n_topics: int = settings.N_TOPICS, method: str = settings.TOPIC_METHOD):
        if method not in ("lda", "nmf"):
            raise ValueError("method must be 'lda' or 'nmf'")
        self.n_topics = n_topics
        self.method = method
        self.vectorizer = None   # CountVectorizer for LDA, TfidfVectorizer for NMF
        self.model = None        # sklearn LatentDirichletAllocation or NMF
        self.doc_topic_matrix = None
        self.topic_labels = {}   # topic number -> short human name
        self.coherence_scores = {}

    # ------------------------------------------------------------------
    # Fitting
    # ------------------------------------------------------------------
    def _build_vectorizer(self, n_docs: int):
        """Word counts for LDA, TF-IDF for NMF; common news filler words removed."""
        min_df = 1 if n_docs < 10 else min(5, max(1, n_docs // 20))
        max_df = 1.0 if n_docs < 5 else 0.9
        stop = sorted(ENGLISH_STOP_WORDS | set(settings.TOPIC_EXTRA_STOPWORDS))
        kwargs = dict(max_df=max_df, min_df=min_df, stop_words=stop,
                      token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b")  # words only, no numbers
        if self.method == "lda":
            return CountVectorizer(**kwargs)
        return TfidfVectorizer(**kwargs)

    def _new_model(self, k: int):
        if self.method == "lda":
            return LatentDirichletAllocation(n_components=k, random_state=settings.RANDOM_STATE,
                                             learning_method="batch")
        return NMF(n_components=k, random_state=settings.RANDOM_STATE, init="nndsvda", max_iter=400)

    @staticmethod
    def _clean(processed_texts):
        texts = [str(t) if t is not None and str(t) != "nan" else "" for t in processed_texts]
        if not texts:
            raise ValueError("processed_texts cannot be empty")
        return texts

    def fit_transform(self, processed_texts):
        """Train the topic model and return the document-topic matrix
        (one row per article, one column per topic)."""
        texts = self._clean(processed_texts)
        self.vectorizer = self._build_vectorizer(len(texts))
        doc_term_matrix = self.vectorizer.fit_transform(texts)
        self.model = self._new_model(self.n_topics)
        self.doc_topic_matrix = self.model.fit_transform(doc_term_matrix)
        self.topic_labels = self.suggest_topic_names()
        logger.info("Fitted %s topic model with %d topics on %d docs",
                    self.method.upper(), self.n_topics, len(texts))
        return self.doc_topic_matrix

    def _require_fit(self, what: str):
        if self.model is None or self.vectorizer is None:
            raise RuntimeError(f"Model must be fitted before calling {what}()")

    # ------------------------------------------------------------------
    # Topic words and names
    # ------------------------------------------------------------------
    def get_topic_words(self, topic_id: int, n_words: int = settings.TOPIC_TOP_WORDS) -> list:
        """Return the top n words for one topic, most important first."""
        self._require_fit("get_topic_words")
        if not (0 <= topic_id < self.n_topics):
            raise IndexError(f"topic_id {topic_id} out of range for {self.n_topics} topics")
        feature_names = self.vectorizer.get_feature_names_out()
        weights = self.model.components_[topic_id]
        top_indices = np.argsort(weights)[::-1][:n_words]
        return [str(feature_names[i]) for i in top_indices]

    def all_topic_words(self, n_words: int = settings.TOPIC_TOP_WORDS) -> list:
        """Top words for every topic (list of lists)."""
        return [self.get_topic_words(i, n_words) for i in range(self.n_topics)]

    def suggest_topic_names(self) -> dict:
        """Automatic short human names ("Sport: game, england"); duplicates get a number."""
        names, seen = {}, {}
        for i, words in enumerate(self.all_topic_words()):
            name = suggest_topic_name(words)
            seen[name] = seen.get(name, 0) + 1
            names[i] = name if seen[name] == 1 else f"{name} ({seen[name]})"
        return names

    def set_topic_names(self, names) -> dict:
        """Replace the automatic names, e.g. {0: "Film awards", 3: "Football"} or a list."""
        names = dict(enumerate(names)) if isinstance(names, (list, tuple)) else dict(names)
        self.topic_labels.update({int(k): str(v) for k, v in names.items()})
        return self.topic_labels

    def get_topic_names(self, n_words: int = 3) -> dict:
        """Topic number -> short label: the human name if there is one, else the top words."""
        self._require_fit("get_topic_names")
        return {i: self.topic_labels.get(i) or ", ".join(self.get_topic_words(i, n_words))
                for i in range(self.n_topics)}

    def topics_table(self, n_words: int = settings.TOPIC_TOP_WORDS) -> pd.DataFrame:
        """One row per topic: name, top words and share of the articles it leads."""
        self._require_fit("topics_table")
        leads = np.bincount(self.cluster_articles(), minlength=self.n_topics)
        return pd.DataFrame({
            "topic": range(self.n_topics),
            "name": [self.get_topic_names()[i] for i in range(self.n_topics)],
            "top_words": [", ".join(w) for w in self.all_topic_words(n_words)],
            "articles": leads,
            "share": (leads / max(leads.sum(), 1)).round(3),
        }).set_index("topic")

    def get_article_topics(self, processed_text: str) -> dict:
        """Topic mix for a single new article: {topic number: share}, largest first."""
        self._require_fit("get_article_topics")
        vec = self.vectorizer.transform([str(processed_text or "")])
        dist = self.model.transform(vec)[0]
        total = float(np.sum(dist))
        probs = (dist / total) if total > 0 else np.full(self.n_topics, 1.0 / self.n_topics)
        return {int(idx): round(float(prob), 4)
                for idx, prob in sorted(enumerate(probs), key=lambda x: x[1], reverse=True)}

    # ------------------------------------------------------------------
    # Choosing the number of topics
    # ------------------------------------------------------------------
    def coherence(self, processed_texts, n_words: int = settings.TOPIC_TOP_WORDS) -> float:
        """c_v coherence of the fitted topics on these texts (higher = topics whose
        words really appear together)."""
        from src.utils.evaluation import topic_coherence

        self._require_fit("coherence")
        analyzer = self.vectorizer.build_analyzer()
        tokenized = [analyzer(t) for t in self._clean(processed_texts)]
        vocab = set(self.vectorizer.vocabulary_)
        tokenized = [[w for w in doc if w in vocab] for doc in tokenized]
        return topic_coherence(self.all_topic_words(n_words), tokenized)

    def find_optimal_topics(self, processed_texts, topic_range=settings.TOPIC_RANGE,
                            n_words: int = settings.TOPIC_TOP_WORDS):
        """Fit a model for each topic count, score it with c_v coherence and pick the best.

        Uses src.utils.evaluation.topic_coherence(). Chart the result with
        src.utils.visualization.plot_topic_coherence().

        Returns:
            {"best_n_topics": k, "scores": {k: coherence}} (also kept in
            ``self.coherence_scores``). Doesn't change this model - fit it with the
            chosen number afterwards.
        """
        from src.utils.evaluation import topic_coherence

        texts = self._clean(processed_texts)
        vec = self._build_vectorizer(len(texts))
        dtm = vec.fit_transform(texts)
        feature_names = vec.get_feature_names_out()
        analyzer = vec.build_analyzer()
        vocab = set(vec.vocabulary_)
        tokenized = [[w for w in analyzer(t) if w in vocab] for t in texts]

        scores = {}
        for k in topic_range:
            if k < 2:
                continue
            m = self._new_model(int(k))
            m.fit(dtm)
            top_words = [[str(feature_names[i]) for i in np.argsort(comp)[::-1][:n_words]]
                         for comp in m.components_]
            scores[int(k)] = round(float(topic_coherence(top_words, tokenized)), 4)
            logger.info("%s with %d topics: coherence %.4f", self.method.upper(), k, scores[int(k)])
        best_k = max(scores, key=scores.get) if scores else self.n_topics
        self.coherence_scores = scores
        return {"best_n_topics": int(best_k), "scores": scores}

    # ------------------------------------------------------------------
    # Over time, clusters, chart
    # ------------------------------------------------------------------
    def _topic_shares(self) -> np.ndarray:
        """Each article's topic weights scaled to add up to 1, so every article counts
        the same (NMF weights aren't on a fixed scale)."""
        m = np.asarray(self.doc_topic_matrix, dtype=float)
        totals = m.sum(axis=1, keepdims=True)
        return np.divide(m, totals, out=np.zeros_like(m), where=totals > 0)

    def track_topic_trends(self, df: pd.DataFrame, date_col: str = "date", freq: str = "W",
                           min_articles: int = 1, named: bool = True) -> pd.DataFrame:
        """Average topic share per week ("W") or month ("M") - topics rising and falling.

        Args:
            df: the articles the model was fitted on, in the same order (needs dates).
            min_articles: leave out periods with fewer articles than this (too noisy).
            named: use the topic names as column names (else topic_0, topic_1, ...).

        Returns:
            DataFrame indexed by period start date (``period``), one column per topic;
            chart it with src.utils.visualization.plot_topic_trends().
        """
        if self.doc_topic_matrix is None:
            raise RuntimeError("Model must be fitted before calling track_topic_trends()")
        if date_col not in df.columns:
            raise ValueError(f"Column '{date_col}' not found in DataFrame")
        if len(df) != len(self.doc_topic_matrix):
            raise ValueError("df must be the articles the model was fitted on (same rows, same order)")

        columns = ([self.get_topic_names()[i] for i in range(self.n_topics)] if named
                   else [f"topic_{i}" for i in range(self.n_topics)])
        topic_df = pd.DataFrame(self._topic_shares(), columns=columns)
        dates = pd.to_datetime(pd.Series(df[date_col].to_numpy()), errors="coerce", utc=True)
        dates = dates.dt.tz_localize(None)
        topic_df = topic_df.loc[dates.notna().to_numpy()].copy()
        if topic_df.empty:
            return pd.DataFrame(columns=columns)
        topic_df["period"] = dates[dates.notna()].dt.to_period(freq).dt.to_timestamp().to_numpy()
        grouped = topic_df.groupby("period")
        trends = grouped.mean()
        counts = grouped.size()
        trends = trends[counts >= min_articles].sort_index()
        trends.attrs["n_articles"] = counts[counts >= min_articles].to_dict()
        return trends

    def cluster_articles(self, use_kmeans: bool = False):
        """Group articles: each one goes to its strongest topic, or (use_kmeans=True)
        KMeans with n_topics clusters on the topic shares."""
        if self.doc_topic_matrix is None:
            raise RuntimeError("Model must be fitted before calling cluster_articles()")
        if use_kmeans:
            km = KMeans(n_clusters=self.n_topics, random_state=settings.RANDOM_STATE, n_init=10)
            return km.fit_predict(self._topic_shares())
        return np.argmax(self.doc_topic_matrix, axis=1)

    def compare_clusters(self, categories, clusters=None) -> dict:
        """How well clusters match known categories.

        Returns:
            {"crosstab": table of clusters x categories,
             "purity": share of articles in their cluster's most common category,
             "adjusted_rand": 0 = no better than chance, 1 = perfect match,
             "nmi": normalized mutual information, 0..1}
        """
        from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score

        clusters = self.cluster_articles() if clusters is None else np.asarray(clusters)
        categories = np.asarray(categories)
        names = self.get_topic_names() if self.model is not None else {}
        labels = pd.Series([names.get(int(c), int(c)) for c in clusters], name="topic")
        table = pd.crosstab(labels, pd.Series(categories, name="category"))
        return {"crosstab": table,
                "purity": round(float(table.max(axis=1).sum() / table.to_numpy().sum()), 4),
                "adjusted_rand": round(float(adjusted_rand_score(categories, clusters)), 4),
                "nmi": round(float(normalized_mutual_info_score(categories, clusters)), 4)}

    def visualize_topics(self, output_html=None, n_words: int = 8):
        """Interactive plotly bar chart of each topic's top words, saved as HTML in
        data/results/ (plotly is loaded from the internet, so the file stays small)."""
        self._require_fit("visualize_topics")
        if output_html is None:
            out_dir = Path(settings.RESULTS_DIR)
            out_dir.mkdir(parents=True, exist_ok=True)
            output_html = out_dir / f"topic_model_{self.method}.html"
        else:
            output_html = Path(output_html)
            output_html.parent.mkdir(parents=True, exist_ok=True)

        names = self.get_topic_names()
        feature_names = self.vectorizer.get_feature_names_out()
        rows = []
        for topic_id in range(self.n_topics):
            weights = self.model.components_[topic_id]
            share = weights / weights.sum() if weights.sum() > 0 else weights
            for rank, idx in enumerate(np.argsort(weights)[::-1][:n_words], start=1):
                rows.append({"topic": f"{topic_id}. {names[topic_id]}", "rank": rank,
                             "word": str(feature_names[idx]), "weight": round(float(share[idx]), 4)})
        plot_df = pd.DataFrame(rows)
        try:
            import plotly.express as px

            cols = 3 if self.n_topics > 4 else 2
            fig = px.bar(plot_df, x="weight", y="word", color="topic", facet_col="topic",
                         facet_col_wrap=cols, orientation="h",
                         facet_row_spacing=min(0.08, 0.5 / max(1, -(-self.n_topics // cols))),
                         height=260 * -(-self.n_topics // cols),
                         title=f"Top words per topic ({self.method.upper()}, {self.n_topics} topics)",
                         labels={"weight": "share of the topic", "word": ""})
            fig.update_yaxes(matches=None, autorange="reversed", showticklabels=True)
            fig.update_xaxes(matches=None)
            fig.for_each_annotation(lambda a: a.update(text=a.text.split("=", 1)[-1]))
            fig.update_layout(showlegend=False, template="plotly_white")
            fig.write_html(str(output_html), include_plotlyjs="cdn")
        except ImportError:
            output_html.write_text(plot_df.to_html(index=False), encoding="utf-8")
        return str(output_html)
