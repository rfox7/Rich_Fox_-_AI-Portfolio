"""
Intent classification - NEW for the final project (part of Conversational, 15 points).

Course modules: 7 and 12. Works out what the user wants from a question like
"Show me positive tech news from this week".
"""

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Starting keyword lists - extend these, or train a small classifier on example queries
INTENT_KEYWORDS = {
    "search": ["show", "find", "search", "list", "articles about", "news about"],
    "summarize": ["summarize", "summary", "tl;dr", "brief", "overview"],
    "analyze": ["sentiment", "tone", "analyze", "trend", "how positive", "how negative"],
    "compare": ["compare", "versus", " vs ", "difference between"],
    "explain": ["who is", "what is", "relationship", "connected", "explain"],
    "help": ["help", "what can you do"],
}


class IntentClassifier:
    """Maps a user question to one of settings.SUPPORTED_INTENTS."""

    def __init__(self, keywords: dict = None):
        self.keywords = keywords or INTENT_KEYWORDS

    def classify_intent(self, query: str) -> dict:
        """TODO: Return {"intent": "search", "confidence": 0.8}.

        Simple version: count keyword hits per intent, highest wins, default "search".
        Better version: TF-IDF + LogisticRegression trained on ~20 example queries per
        intent (gives a real confidence score and handles new phrasings).
        """
        raise NotImplementedError("TODO: intent classification")

    def extract_query_entities(self, query: str) -> dict:
        """TODO: Pull parameters out of the question, e.g.
            "Show me positive tech news from this week" ->
            {"sentiment": "positive", "category": "Tech", "timeframe": "week"}
            "Compare Apple and Google coverage" -> {"entities": ["Apple", "Google"]}
        Use keyword lists for category/sentiment/timeframe and spaCy for names.
        """
        raise NotImplementedError("TODO: query entity extraction")
