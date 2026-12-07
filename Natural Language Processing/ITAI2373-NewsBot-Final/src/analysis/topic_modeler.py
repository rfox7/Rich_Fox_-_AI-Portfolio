"""
Topic modeling - NEW for the final project (20 points).

Course module: 9. Guidance notebook class: TopicDiscoveryEngine.

Requirements from the project PDF:
    - LDA implementation to discover hidden topics
    - Topic evolution over time
    - Interactive topic visualization
    - Content clustering using topic distributions
"""

from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.decomposition import LatentDirichletAllocation, NMF
from sklearn.feature_extraction.text import CountVectorizer, TfidfVectorizer

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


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
        self.topic_labels = {}

    def _build_vectorizer(self, n_docs: int):
        min_df = 1 if n_docs < 10 else min(5, max(1, n_docs // 20))
        max_df = 1.0 if n_docs < 5 else 0.9
        if self.method == "lda":
            return CountVectorizer(max_df=max_df, min_df=min_df, stop_words="english")
        return TfidfVectorizer(max_df=max_df, min_df=min_df, stop_words="english")

    def fit_transform(self, processed_texts):
        """Train the topic model and return the document-topic matrix."""
        texts = [str(t) if t is not None else "" for t in processed_texts]
        if not texts:
            raise ValueError("processed_texts cannot be empty")

        self.vectorizer = self._build_vectorizer(len(texts))
        doc_term_matrix = self.vectorizer.fit_transform(texts)

        if self.method == "lda":
            self.model = LatentDirichletAllocation(
                n_components=self.n_topics,
                random_state=settings.RANDOM_STATE,
                learning_method="batch",
            )
        else:
            self.model = NMF(
                n_components=self.n_topics,
                random_state=settings.RANDOM_STATE,
                init="nndsvda",
                max_iter=400,
            )

        self.doc_topic_matrix = self.model.fit_transform(doc_term_matrix)
        self.topic_labels = {
            idx: f"Topic {idx}: " + ", ".join(self.get_topic_words(idx, n_words=3))
            for idx in range(self.n_topics)
        }
        logger.info(
            "Fitted %s topic model with %d topics on %d docs",
            self.method.upper(),
            self.n_topics,
            len(texts),
        )
        return self.doc_topic_matrix

    def get_topic_words(self, topic_id: int, n_words: int = 10) -> list:
        """Return top n words for one topic."""
        if self.model is None or self.vectorizer is None:
            raise RuntimeError("Model must be fitted before calling get_topic_words()")
        if not (0 <= topic_id < self.n_topics):
            raise IndexError(f"topic_id {topic_id} out of range for {self.n_topics} topics")

        feature_names = self.vectorizer.get_feature_names_out()
        weights = self.model.components_[topic_id]
        top_indices = np.argsort(weights)[::-1][:n_words]
        return [str(feature_names[i]) for i in top_indices]

    def get_topic_names(self, n_words: int = 3) -> dict:
        """Return short labels for all topics."""
        if self.model is None or self.vectorizer is None:
            raise RuntimeError("Model must be fitted before calling get_topic_names()")
        return {
            idx: f"T{idx} ({'/'.join(self.get_topic_words(idx, n_words=n_words))})"
            for idx in range(self.n_topics)
        }

    def get_article_topics(self, processed_text: str) -> dict:
        """Topic distribution for a single new article."""
        if self.model is None or self.vectorizer is None:
            raise RuntimeError("Model must be fitted before calling get_article_topics()")

        vec = self.vectorizer.transform([str(processed_text or "")])
        dist = self.model.transform(vec)[0]
        total = float(np.sum(dist))
        probs = (dist / total) if total > 0 else np.full(self.n_topics, 1.0 / self.n_topics)
        return {
            int(idx): round(float(prob), 4)
            for idx, prob in sorted(enumerate(probs), key=lambda x: x[1], reverse=True)
        }

    def find_optimal_topics(self, processed_texts, topic_range=range(5, 16)):
        """Evaluate candidate topic counts and pick the best score."""
        texts = [str(t) if t is not None else "" for t in processed_texts]
        vec = self._build_vectorizer(len(texts))
        dtm = vec.fit_transform(texts)
        feature_names = vec.get_feature_names_out()
        tokenized_docs = [doc.split() for doc in texts if doc.strip()]

        scores = {}
        try:
            from gensim.corpora import Dictionary
            from gensim.models.coherencemodel import CoherenceModel

            dictionary = Dictionary(tokenized_docs)
            corpus = [dictionary.doc2bow(doc) for doc in tokenized_docs]
            use_gensim = len(dictionary) > 0 and len(corpus) > 0
        except Exception:
            use_gensim = False

        for k in topic_range:
            if k < 2:
                continue
            if self.method == "lda":
                m = LatentDirichletAllocation(
                    n_components=k,
                    random_state=settings.RANDOM_STATE,
                    learning_method="batch",
                )
            else:
                m = NMF(
                    n_components=k,
                    random_state=settings.RANDOM_STATE,
                    init="nndsvda",
                    max_iter=400,
                )
            m.fit(dtm)

            if use_gensim:
                top_n_words = [
                    [feature_names[i] for i in np.argsort(comp)[::-1][:10]]
                    for comp in m.components_
                ]
                cm = CoherenceModel(
                    topics=top_n_words,
                    texts=tokenized_docs,
                    dictionary=dictionary,
                    coherence="c_v",
                )
                scores[int(k)] = round(float(cm.get_coherence()), 4)
            else:
                if hasattr(m, "perplexity"):
                    scores[int(k)] = round(float(-m.perplexity(dtm)), 4)
                else:
                    scores[int(k)] = round(float(-m.reconstruction_err_), 4)

        best_k = max(scores, key=scores.get) if scores else self.n_topics
        return {"best_n_topics": int(best_k), "scores": scores}

    def track_topic_trends(self, df: pd.DataFrame, date_col: str = "date", freq: str = "W") -> pd.DataFrame:
        """Average topic weight per time period - shows topics rising and falling."""
        if self.doc_topic_matrix is None:
            raise RuntimeError("Model must be fitted before calling track_topic_trends()")
        if date_col not in df.columns:
            raise ValueError(f"Column '{date_col}' not found in DataFrame")

        topic_df = pd.DataFrame(
            self.doc_topic_matrix,
            columns=[f"topic_{i}" for i in range(self.n_topics)],
            index=df.index,
        )
        dates = pd.to_datetime(df[date_col], errors="coerce")
        topic_df = topic_df.loc[dates.notna()].copy()
        topic_df["_period"] = dates.loc[dates.notna()].dt.to_period(freq).dt.to_timestamp()

        if topic_df.empty:
            return pd.DataFrame(columns=[f"topic_{i}" for i in range(self.n_topics)])

        return topic_df.groupby("_period").mean().sort_index()

    def cluster_articles(self, use_kmeans: bool = False):
        """Group articles by dominant topic or KMeans on topic distributions."""
        if self.doc_topic_matrix is None:
            raise RuntimeError("Model must be fitted before calling cluster_articles()")

        if use_kmeans:
            km = KMeans(n_clusters=self.n_topics, random_state=settings.RANDOM_STATE, n_init=10)
            return km.fit_predict(self.doc_topic_matrix)

        return np.argmax(self.doc_topic_matrix, axis=1)

    def visualize_topics(self, output_html=None):
        """Save an interactive Plotly bar chart of top words per topic to HTML."""
        if self.model is None or self.vectorizer is None:
            raise RuntimeError("Model must be fitted before calling visualize_topics()")

        if output_html is None:
            out_dir = Path(settings.RESULTS_DIR) if hasattr(settings, "RESULTS_DIR") else Path("data/results")
            out_dir.mkdir(parents=True, exist_ok=True)
            output_html = out_dir / f"topic_model_{self.method}.html"
        else:
            output_html = Path(output_html)
            output_html.parent.mkdir(parents=True, exist_ok=True)

        feature_names = self.vectorizer.get_feature_names_out()
        rows = []
        for topic_id in range(self.n_topics):
            weights = self.model.components_[topic_id]
            top_idx = np.argsort(weights)[::-1][:8]
            for rank, idx in enumerate(top_idx, start=1):
                rows.append({
                    "topic": f"Topic {topic_id}",
                    "rank": rank,
                    "word": str(feature_names[idx]),
                    "weight": round(float(weights[idx]), 4),
                })

        plot_df = pd.DataFrame(rows)
        try:
            import plotly.express as px

            fig = px.bar(
                plot_df,
                x="weight",
                y="word",
                color="topic",
                facet_col="topic",
                facet_col_wrap=2,
                orientation="h",
                title=f"Top Keywords per Topic ({self.method.upper()})",
            )
            fig.update_yaxes(matches=None)
            fig.write_html(str(output_html))
        except Exception:
            output_html.write_text(plot_df.to_html(index=False), encoding="utf-8")

        return str(output_html)