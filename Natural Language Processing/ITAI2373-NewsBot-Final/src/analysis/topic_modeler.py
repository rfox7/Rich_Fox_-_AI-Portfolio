"""
Topic modeling - NEW for the final project (20 points).

Course module: 9. Guidance notebook class: TopicDiscoveryEngine.

Requirements from the project PDF:
    - LDA implementation to discover hidden topics
    - Topic evolution over time
    - Interactive topic visualization
    - Content clustering using topic distributions
"""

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

    def fit_transform(self, processed_texts):
        """TODO: Train the topic model and return the document-topic matrix.

        Hints:
            - LDA works on word counts: CountVectorizer(max_df=0.9, min_df=5)
            - NMF works on TF-IDF
            - sklearn.decomposition.LatentDirichletAllocation(n_components=self.n_topics,
              random_state=settings.RANDOM_STATE)
        """
        raise NotImplementedError("TODO: fit topic model")

    def get_topic_words(self, topic_id: int, n_words: int = 10) -> list:
        """TODO: Top n words for one topic (sort self.model.components_[topic_id])."""
        raise NotImplementedError("TODO: topic words")

    def get_article_topics(self, processed_text: str) -> dict:
        """TODO: Topic distribution for a single new article."""
        raise NotImplementedError("TODO: article topics")

    def find_optimal_topics(self, processed_texts, topic_range=range(5, 16)):
        """TODO: Try several topic counts and pick the best by coherence
        (gensim CoherenceModel) or perplexity."""
        raise NotImplementedError("TODO: choose number of topics")

    def track_topic_trends(self, df, date_col: str = "date", freq: str = "W"):
        """TODO: Average topic weight per time period - shows topics rising and falling.
        Needs a dataset with dates."""
        raise NotImplementedError("TODO: topic evolution")

    def cluster_articles(self):
        """TODO: Group articles by their dominant topic (argmax of doc_topic_matrix)
        or run KMeans on the topic distributions."""
        raise NotImplementedError("TODO: clustering")

    def visualize_topics(self, output_html=None):
        """TODO: Interactive chart - pyLDAvis (pyLDAvis.lda_model.prepare) or a
        plotly bar chart per topic. Save to data/results/ for the docs."""
        raise NotImplementedError("TODO: topic visualization")
