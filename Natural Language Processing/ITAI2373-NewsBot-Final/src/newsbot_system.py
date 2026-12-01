"""
NewsBot 2.0 - main system that connects every module.

Grows out of the midterm NewsBotIntelligenceSystem class. Guidance notebook
classes: NewsBot2System / NewsBot2IntegratedSystem.

Usage:
    from src.newsbot_system import NewsBot2System
    bot = NewsBot2System()
    bot.train_classifier(df)
    bot.analyze_article("Headline", "Article text ...")
"""

from config import settings
from src.analysis.classifier import AdvancedNewsClassifier
from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
from src.data_processing.text_preprocessor import TextPreprocessor
from src.utils.logger import get_logger

logger = get_logger(__name__)


class NewsBot2System:
    """Runs every NewsBot component on an article and combines the results.

    Components that aren't built yet are skipped with a warning instead of
    crashing, so the system works at every stage of development.
    """

    def __init__(self, load_ner: bool = True):
        self.preprocessor = TextPreprocessor()
        self.sentiment = SentimentEvolutionTracker()
        self.classifier = AdvancedNewsClassifier(self.preprocessor, self.sentiment)

        self.entity_mapper = None
        if load_ner:
            try:
                from src.analysis.ner_extractor import EntityRelationshipMapper
                self.entity_mapper = EntityRelationshipMapper()
            except (ImportError, OSError) as err:
                logger.warning("NER disabled: %s", err)

        # TODO: create these as each module is finished
        self.topic_modeler = None      # src.analysis.topic_modeler.TopicModeler
        self.summarizer = None         # src.language_models.summarizer.IntelligentSummarizer
        self.search_engine = None      # src.language_models.embeddings.SemanticSearchEngine
        self.enhancer = None           # src.language_models.generator.ContentEnhancer
        self.language_detector = None  # src.multilingual.language_detector.LanguageDetector
        self.translator = None         # src.multilingual.translator.Translator
        self.query_processor = None    # src.conversation.query_processor.QueryProcessor

    # ------------------------------------------------------------------
    def train_classifier(self, df):
        """Train the category classifier on a DataFrame with title/content/category."""
        return self.classifier.train(df["title"], df["content"], df["category"])

    @staticmethod
    def _safe(step_name, func, *args, **kwargs):
        """Run one analysis step; log and return None if it fails or isn't built yet."""
        try:
            return func(*args, **kwargs)
        except NotImplementedError:
            logger.info("%s not implemented yet - skipped", step_name)
        except Exception as err:  # keep the rest of the analysis going
            logger.error("%s failed: %s", step_name, err)
        return None

    def analyze_article(self, title: str, content: str) -> dict:
        """Full analysis of one article (midterm process_article, expanded)."""
        full_text = f"{title} {content}"
        results = {
            "title": title,
            "classification": self._safe("Classification",
                                         self.classifier.predict_with_confidence, title, content),
            "sentiment": self._safe("Sentiment", self.sentiment.analyze_sentiment, full_text),
            "entities": (self._safe("NER", self.entity_mapper.extract_entities, full_text)
                         if self.entity_mapper else None),
            "topics": (self._safe("Topics", self.topic_modeler.get_article_topics,
                                  self.preprocessor.preprocess(full_text))
                       if self.topic_modeler else None),
            "summary": (self._safe("Summary", self.summarizer.summarize_article, content)
                        if self.summarizer else None),
            "language": (self._safe("Language", self.language_detector.detect_language, content)
                         if self.language_detector else None),
        }
        results["insights"] = self.generate_article_insights(results)
        return results

    def generate_article_insights(self, results: dict) -> list:
        """Plain-English insights for one article (from the midterm generate_insights)."""
        insights = []
        cls = results.get("classification")
        if cls:
            if cls["needs_review"]:
                insights.append(f"Low confidence ({cls['confidence']:.0%}) - flag for human review")
            else:
                insights.append(f"Category: {cls['category']} ({cls['confidence']:.0%} confident)")
        sent = results.get("sentiment")
        if sent:
            insights.append(f"Tone: {sent['sentiment_label']} (score {sent['compound']:.2f})")
        ents = results.get("entities")
        if ents:
            keys = [e["text"] for e in ents if e["label"] in settings.KEY_ENTITY_LABELS]
            if keys:
                insights.append("Key people/organizations/places: "
                                + ", ".join(list(dict.fromkeys(keys))[:3]))
        return insights

    def batch_analysis(self, df) -> list:
        """TODO: Analyze many articles with a progress bar (tqdm) and per-article
        error handling; use batch NER for speed."""
        raise NotImplementedError("TODO: batch analysis")

    def process_query(self, user_query: str) -> str:
        """Answer a natural-language question through the conversational module."""
        if self.query_processor is None:
            return "The conversational interface isn't built yet."
        return self.query_processor.process_query(user_query)

    def generate_insights_report(self, df, report_type: str = "comprehensive") -> dict:
        """TODO: Collection-level report: category mix, sentiment trends, top topics,
        top entities, cross-language comparison. Save with src.utils.export."""
        raise NotImplementedError("TODO: insights report")
