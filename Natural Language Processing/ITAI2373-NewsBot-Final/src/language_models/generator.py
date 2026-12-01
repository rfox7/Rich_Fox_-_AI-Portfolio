"""
Content enhancement and insight generation - NEW for the final project.

Course modules: 10-11. Guidance notebook class: ContentEnhancer.
Requirement: "Content Enhancement: Add contextual information and insights".
"""

from src.utils.logger import get_logger

logger = get_logger(__name__)


class ContentEnhancer:
    """Adds context to an article and pulls insights out of a group of articles."""

    def __init__(self, entity_mapper=None, search_engine=None, sentiment=None, topics=None):
        self.entity_mapper = entity_mapper
        self.search_engine = search_engine
        self.sentiment = sentiment
        self.topics = topics

    def enhance_article(self, text: str) -> dict:
        """TODO: Return the article plus extra context, for example:
            - background on key entities (e.g. Wikipedia summary via the `wikipedia` package)
            - 3 related articles from the semantic search engine
            - how this article's tone compares with others in its category
        """
        raise NotImplementedError("TODO: article enhancement")

    def generate_insights(self, df) -> list:
        """TODO: Plain-English findings across many articles, e.g.
            "Politics coverage was 47% negative", "Top entity this week: ...",
            "Topic 'elections' grew 30% from last month".
        The midterm NewsBotIntelligenceSystem.generate_insights is a starting point for
        single-article insights (now in src/newsbot_system.py)."""
        raise NotImplementedError("TODO: collection insights")

    def detect_information_gaps(self, df, topic: str) -> list:
        """TODO (optional): Which sources/languages/entities are missing from coverage."""
        raise NotImplementedError("TODO: information gaps")
