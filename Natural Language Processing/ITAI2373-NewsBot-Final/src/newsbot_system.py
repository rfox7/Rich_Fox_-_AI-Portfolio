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

from pathlib import Path
import pandas as pd

from config import settings
from src.analysis.classifier import AdvancedNewsClassifier
from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
from src.analysis.topic_modeler import TopicModeler
from src.data_processing.text_preprocessor import TextPreprocessor
from src.multilingual.language_detector import LanguageDetector
from src.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from tqdm import tqdm
except ImportError:
    def tqdm(iterable, **kwargs):
        return iterable


class NewsBot2System:
    """Runs every NewsBot component on an article and combines the results.

    Components that aren't built yet are skipped with a warning instead of
    crashing, so the system works at every stage of development.
    """

    def __init__(self, load_ner: bool = True, n_topics: int = settings.N_TOPICS):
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

        # Connected finished modules
        self.topic_modeler = self._safe("TopicModeler init", TopicModeler, n_topics=n_topics)
        self.language_detector = self._safe("LanguageDetector init", LanguageDetector)

        # Remaining optional modules not yet wired
        self.summarizer = None         # src.language_models.summarizer.IntelligentSummarizer
        self.search_engine = None      # src.language_models.embeddings.SemanticSearchEngine
        self.enhancer = None           # src.language_models.generator.ContentEnhancer
        self.translator = None         # src.multilingual.translator.Translator
        self.query_processor = None    # src.conversation.query_processor.QueryProcessor

    # ------------------------------------------------------------------
    def train_classifier(self, df):
        """Train the category classifier on a DataFrame with title/content/category."""
        result = self.classifier.train(df["title"], df["content"], df["category"])
        if self.topic_modeler is not None and getattr(self.topic_modeler, "model", None) is None:
            texts = (df["title"].fillna("") + " " + df["content"].fillna("")).tolist()
            processed = [self.preprocessor.preprocess(t) for t in texts]
            self._safe("TopicModeler fit", self.topic_modeler.fit_transform, processed)
        return result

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
                       if self.topic_modeler and getattr(self.topic_modeler, "model", None) is not None
                       else None),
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
        topics = results.get("topics")
        if topics:
            top_topic_id, top_prob = next(iter(topics.items()))
            insights.append(f"Top topic: Topic {top_topic_id} ({top_prob:.0%})")
        lang = results.get("language")
        if lang:
            insights.append(f"Language: {lang.get('language')} ({lang.get('confidence', 0):.0%})")
        return insights

    def batch_analysis(self, df) -> list:
        """Analyze many articles with a progress bar (tqdm) and per-article error handling."""
        records = []
        for idx, row in tqdm(df.iterrows(), total=len(df), desc="Analyzing articles"):
            title = str(row.get("title", "") or "")
            content = str(row.get("content", "") or "")
            try:
                res = self.analyze_article(title, content)
                res["index"] = idx
                records.append(res)
            except Exception as err:
                logger.error("Batch item %s failed: %s", idx, err)
                records.append({"index": idx, "title": title, "error": str(err), "insights": []})
        return records

    def process_query(self, user_query: str) -> str:
        """Answer a natural-language question through the conversational module."""
        if self.query_processor is None:
            return "The conversational interface isn't built yet."
        return self.query_processor.process_query(user_query)

    def generate_insights_report(self, df, report_type: str = "comprehensive") -> dict:
        """Collection-level report: category mix, sentiment trends, top topics, language mix."""
        report = {
            "report_type": report_type,
            "total_articles": int(len(df)),
            "category_mix": (
                df["category"].value_counts().to_dict() if "category" in df.columns else {}
            ),
            "topic_summary": {},
            "language_mix": {},
        }

        if self.topic_modeler is not None and getattr(self.topic_modeler, "model", None) is not None:
            report["topic_summary"] = {
                tid: self.topic_modeler.get_topic_words(tid, n_words=6)
                for tid in range(self.topic_modeler.n_topics)
            }

        if self.language_detector is not None and "content" in df.columns:
            sample_texts = df["content"].fillna("").astype(str).head(100).tolist()
            lang_res = self.language_detector.detect_batch(sample_texts)
            lang_counts = {}
            for item in lang_res:
                code = item.get("language", "unknown")
                lang_counts[code] = lang_counts.get(code, 0) + 1
            report["language_mix"] = lang_counts

        try:
            out_dir = Path(settings.RESULTS_DIR) if hasattr(settings, "RESULTS_DIR") else Path("data/results")
            out_dir.mkdir(parents=True, exist_ok=True)
            report_path = out_dir / "newsbot2_insights_report.json"
            pd.Series(report, dtype="object").to_json(report_path, indent=2)
            report["saved_to"] = str(report_path)
        except Exception as err:
            logger.warning("Could not save insights report: %s", err)

        return report
