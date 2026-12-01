"""
Semantic embeddings and search - NEW for the final project.

Course module: 10. Guidance notebook class: SemanticSearchEngine.
Requirement: "Semantic Search: Find similar articles using embeddings"
and "Query Expansion: Improve search with related terms".
"""

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SemanticSearchEngine:
    """Finds articles by meaning, not just matching keywords."""

    def __init__(self, model_name: str = settings.EMBEDDING_MODEL):
        self.model_name = model_name
        self.model = None             # sentence_transformers.SentenceTransformer
        self.doc_embeddings = None    # numpy array (n_docs x dim)
        self.documents = None         # the DataFrame/list the embeddings belong to

    def encode_documents(self, texts, documents=None):
        """TODO: self.model.encode(texts, normalize_embeddings=True); keep the
        documents so search results can return titles/categories. Consider caching
        the array to data/processed/ with numpy.save - encoding takes a while."""
        raise NotImplementedError("TODO: encode documents")

    def semantic_search(self, query: str, top_k: int = settings.MAX_SEARCH_RESULTS) -> list:
        """TODO: Encode the query, cosine similarity against doc_embeddings
        (dot product if normalized), return top_k (document, score) pairs."""
        raise NotImplementedError("TODO: semantic search")

    def find_similar_articles(self, article_index: int, top_k: int = 5) -> list:
        """TODO: Articles most similar to an existing one (exclude itself)."""
        raise NotImplementedError("TODO: similar articles")

    def expand_query(self, query: str, n_terms: int = 3) -> str:
        """TODO: Add related words to a query, e.g. WordNet synonyms or nearest
        neighbours in the embedding space ("economy" -> "economic growth inflation")."""
        raise NotImplementedError("TODO: query expansion")

    def cluster_similar_content(self, n_clusters: int = 8):
        """TODO: KMeans on doc_embeddings to group stories; also flags near-duplicates
        (similarity > 0.95)."""
        raise NotImplementedError("TODO: embedding clustering")
