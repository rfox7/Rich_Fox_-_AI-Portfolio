"""
NewsBot 2.0 - main system that connects every module.

Grows out of the midterm NewsBotIntelligenceSystem class. Guidance notebook
classes: NewsBot2System / NewsBot2IntegratedSystem.

Usage:
    from src.newsbot_system import NewsBot2System
    bot = NewsBot2System()
    bot.train_classifier(bbc_df)              # categories + topics
    bot.index_articles(news_df)               # search, knowledge graph, conversation
    bot.analyze_article("Headline", "Article text ...")
    records = bot.batch_analysis(news_df.head(100))
    report = bot.generate_insights_report(news_df, records)
    bot.process_query("Show me positive tech news")

Big models (BART, MarianMT, the embedding and emotion models) are created here but
only loaded the first time they are used, so starting the system is quick.
"""

import json
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from config import settings
from src.analysis.classifier import AdvancedNewsClassifier
from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
from src.analysis.topic_modeler import TopicModeler
from src.conversation.intent_classifier import IntentClassifier
from src.conversation.query_processor import QueryProcessor
from src.data_processing.text_preprocessor import TextPreprocessor
from src.language_models.embeddings import SemanticSearchEngine
from src.language_models.generator import ContentEnhancer
from src.language_models.summarizer import IntelligentSummarizer
from src.multilingual.cross_lingual_analyzer import CrossLingualAnalyzer
from src.multilingual.language_detector import LanguageDetector
from src.multilingual.translator import Translator
from src.utils.logger import get_logger

logger = get_logger(__name__)

try:
    from tqdm.auto import tqdm
except ImportError:  # pragma: no cover
    def tqdm(iterable, **kwargs):
        return iterable

# Every section analyze_article() fills (None when a step is switched off or fails)
SECTIONS = ("language", "translation", "classification", "sentiment", "emotions", "entities",
            "relationships", "topics", "summary", "headline", "similar_articles",
            "cultural_context", "enhancement", "insights")


class NewsBot2System:
    """Runs every NewsBot component on an article or a collection and combines the results.

    Args:
        load_ner: load spaCy (names, relationships, knowledge graph).
        use_transformers: use BART for summaries and the emotion model. False = extractive
            summaries and no emotions (fast, no downloads).
        n_topics / topic_method: topic model fitted in train_classifier().
        device: "cpu" or "cuda" for every neural model; None = GPU if there is one.

    A step that fails is logged and recorded in the result's ``errors`` - the rest of the
    analysis still runs.
    """

    def __init__(self, load_ner: bool = True, use_transformers: bool = True,
                 n_topics: int = settings.N_TOPICS, topic_method: str = "nmf", device: str = None):
        self.device = device
        self.use_transformers = use_transformers
        self.preprocessor = TextPreprocessor()
        self.sentiment = SentimentEvolutionTracker()
        self.sentiment.device = device
        self.classifier = AdvancedNewsClassifier(self.preprocessor, self.sentiment)

        self.entity_mapper = None
        if load_ner:
            try:
                from src.analysis.ner_extractor import EntityRelationshipMapper
                self.entity_mapper = EntityRelationshipMapper()
            except (ImportError, OSError) as err:
                logger.warning("NER disabled: %s", err)

        nlp = getattr(self.entity_mapper, "nlp", None)
        self.topic_modeler = self._safe("TopicModeler", TopicModeler, n_topics=n_topics, method=topic_method)
        self.summarizer = self._safe("IntelligentSummarizer", IntelligentSummarizer,
                                     use_transformer=use_transformers, device=device)
        self.search_engine = self._safe("SemanticSearchEngine", SemanticSearchEngine, device=device)
        self.language_detector = self._safe("LanguageDetector", LanguageDetector)
        self.translator = self._safe("Translator", Translator, device=device)
        self.cross_lingual = self._safe("CrossLingualAnalyzer", CrossLingualAnalyzer,
                                        detector=self.language_detector, translator=self.translator,
                                        sentiment=self.sentiment, entity_mapper=self.entity_mapper)
        self.enhancer = self._safe("ContentEnhancer", ContentEnhancer,
                                   entity_mapper=self.entity_mapper, search_engine=self.search_engine,
                                   sentiment=self.sentiment, topics=self.topic_modeler,
                                   summarizer=self.summarizer, classifier=self.classifier)
        self.intent_classifier = self._safe("IntentClassifier", IntentClassifier, nlp=nlp)
        self.query_processor = self._safe("QueryProcessor", QueryProcessor, newsbot_system=self,
                                          intent_classifier=self.intent_classifier)
        self.info = {}          # what load() read from info.json
        self.graph = None       # knowledge graph of the indexed articles
        self.articles = None    # the indexed collection (search, conversation, similar articles)

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _safe(step_name, func, *args, **kwargs):
        """Run one step; log and return None if it fails or isn't built."""
        try:
            return func(*args, **kwargs)
        except NotImplementedError:
            logger.info("%s not implemented - skipped", step_name)
        except Exception as err:  # keep the rest going
            logger.error("%s failed: %s", step_name, err)
        return None

    def components(self) -> pd.DataFrame:
        """Which module fills each slot, and whether its model is loaded yet."""
        rows = []
        for slot in ("preprocessor", "classifier", "sentiment", "entity_mapper", "topic_modeler",
                     "summarizer", "search_engine", "enhancer", "language_detector", "translator",
                     "cross_lingual", "intent_classifier", "query_processor"):
            obj = getattr(self, slot, None)
            status = "missing"
            if obj is not None:
                status = "ready"
                if slot == "classifier" and obj.best_model is None:
                    status = "needs train_classifier()"
                elif slot == "topic_modeler" and obj.model is None:
                    status = "needs train_classifier()"
                elif slot == "summarizer":
                    status = ("extractive only" if not obj.use_transformer else
                              "BART loaded" if obj.model is not None else "BART loads on first use")
                elif slot == "search_engine":
                    status = (f"{len(obj.doc_embeddings):,} articles indexed" if obj.doc_embeddings
                              is not None else "needs index_articles()")
                elif slot == "translator":
                    status = f"{len(obj._models)} MarianMT model(s) loaded" if obj._models \
                        else "MarianMT loads on first use"
                elif slot == "query_processor":
                    status = "needs index_articles()" if obj.articles is None else "ready"
            rows.append({"slot": slot, "class": type(obj).__name__ if obj is not None else None,
                         "status": status})
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------
    # Training and indexing
    # ------------------------------------------------------------------
    def train_classifier(self, df, run_cv: bool = True):
        """Train the category classifier (title/content/category) and fit the topic model."""
        result = self.classifier.train(df["title"], df["content"], df["category"], run_cv=run_cv)
        if self.topic_modeler is not None:
            texts = (df["title"].fillna("") + " " + df["content"].fillna("")).tolist()
            processed = [self.preprocessor.preprocess(t) for t in texts]
            self._safe("TopicModeler fit", self.topic_modeler.fit_transform, processed)
        return result

    def index_articles(self, df, cache_name: str = None, build_graph: bool = True,
                       reference_date=None, embeddings=None, graph=None) -> pd.DataFrame:
        """Load the collection that search, similar articles, insights and conversation use.

        Adds predicted categories (if there is no category column) and tone, encodes the
        articles for semantic search, builds the knowledge graph and hands everything to
        the query processor. ``reference_date`` is "today" for questions like "this week".
        ``embeddings`` / ``graph``: already computed (from save()), so nothing is rebuilt.
        """
        df = df.reset_index(drop=True).copy()
        for col in ("title", "content"):
            if col not in df.columns:
                df[col] = ""
        has_category = "category" in df.columns and df["category"].notna().any()
        if not has_category and "predicted_category" not in df.columns:
            preds = self._safe("Category prediction", self.classifier.predict_batch,
                               df["title"], df["content"])
            if preds is not None:
                df = df.drop(columns=[c for c in preds.columns if c in df.columns]).join(preds)
                # one category column for search, insights and conversation (marked as predicted)
                df["category"] = df["predicted_category"]
                df["category_source"] = "predicted"
        if "compound" not in df.columns:
            df = self.sentiment.score_articles(df)
        texts = df["title"].fillna("").astype(str) + ". " + df["content"].fillna("").astype(str)
        if self.search_engine is not None and embeddings is not None:
            if len(embeddings) != len(df):
                raise ValueError(f"{len(embeddings)} embeddings for {len(df)} articles")
            eng = self.search_engine
            eng.texts, eng.documents = texts.tolist(), df.reset_index(drop=True)
            eng.doc_embeddings = np.asarray(embeddings)
            eng.vocab = eng.vocab_embeddings = None
            eng._tfidf = eng._tfidf_matrix = None
            eng._cache_name = cache_name
        elif self.search_engine is not None:
            self._safe("Search index", self.search_engine.encode_documents, texts,
                       documents=df, cache_name=cache_name)
        if graph is not None:
            self.graph = graph
        elif build_graph and self.entity_mapper is not None:
            ids = df["article_id"] if "article_id" in df.columns else None
            sources = df["source"] if "source" in df.columns else None
            self.graph = self._safe("Knowledge graph", self.entity_mapper.build_knowledge_graph,
                                    texts, article_ids=ids, sources=sources)
        if self.enhancer is not None:
            self.enhancer.graph = self.graph
            self.enhancer._scored_corpus = None
        if self.cross_lingual is not None and self.graph is not None:
            # how many English articles mention each name -> what needs explaining (cultural context)
            from collections import Counter
            self.cross_lingual.reference = Counter({
                name: len(data.get("_article_set") or ()) or int(data.get("articles", 0) or 0)
                for name, data in self.graph.nodes(data=True)})
            self.cross_lingual.reference_size = len(df)
        if self.query_processor is not None:
            self.query_processor.graph = self.graph
            if self.graph is not None and self.intent_classifier is not None:
                self.intent_classifier.set_known_names(self.graph.nodes)
            self.query_processor.set_articles(df, reference_date)
        self.articles = df
        return df

    # ------------------------------------------------------------------
    # Save and load (e.g. for the local web app)
    # ------------------------------------------------------------------
    def save(self, folder=None) -> Path:
        """Save everything that takes long to build, so it can be loaded in seconds.

        Writes to ``folder`` (default data/models/newsbot_app/, which git ignores):
        classifier.joblib, topic_model.joblib, articles.pkl (the indexed collection),
        embeddings.npy (its search vectors), knowledge_graph.joblib and info.json.
        The big pretrained models (BART, MarianMT, ...) aren't saved - they come from
        the Hugging Face cache.
        """
        folder = Path(folder or settings.MODELS_DIR / "newsbot_app")
        folder.mkdir(parents=True, exist_ok=True)
        if self.classifier.best_model is None:
            raise RuntimeError("Train the classifier first (train_classifier)")
        self.classifier.save(folder / "classifier.joblib")
        if self.topic_modeler is not None and self.topic_modeler.model is not None:
            joblib.dump(self.topic_modeler, folder / "topic_model.joblib")
        info = {"saved_at": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M"),
                "classifier": self.classifier.best_model_name,
                "topics": list(self.topic_modeler.get_topic_names().values())
                if self.topic_modeler is not None and self.topic_modeler.model is not None else []}
        if self.articles is not None:
            self.articles.to_pickle(folder / "articles.pkl")
            info["articles"] = int(len(self.articles))
            if self.search_engine is not None and self.search_engine.doc_embeddings is not None:
                np.save(folder / "embeddings.npy", self.search_engine.doc_embeddings)
            if self.graph is not None:
                joblib.dump(self.graph, folder / "knowledge_graph.joblib")
                info["graph_entities"] = int(self.graph.number_of_nodes())
            ref = getattr(self.query_processor, "reference_date", None)
            info["reference_date"] = None if ref is None else str(pd.Timestamp(ref).date())
            if "date" in self.articles.columns:
                d = pd.to_datetime(self.articles["date"], errors="coerce", utc=True)
                if d.notna().any():
                    info["from"], info["to"] = f"{d.min():%Y-%m-%d}", f"{d.max():%Y-%m-%d}"
        (folder / "info.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        logger.info("Saved NewsBot to %s", folder)
        return folder

    @classmethod
    def load(cls, folder=None, **kwargs) -> "NewsBot2System":
        """Load a system saved with save(). ``kwargs`` go to NewsBot2System(...)."""
        folder = Path(folder or settings.MODELS_DIR / "newsbot_app")
        if not (folder / "classifier.joblib").exists():
            raise FileNotFoundError(f"No saved NewsBot in {folder} - run the build step first")
        bot = cls(**kwargs)
        bot.classifier.load(folder / "classifier.joblib")
        if (folder / "topic_model.joblib").exists():
            bot.topic_modeler = joblib.load(folder / "topic_model.joblib")
            if bot.enhancer is not None:
                bot.enhancer.topics = bot.topic_modeler
        info_path = folder / "info.json"
        bot.info = json.loads(info_path.read_text(encoding="utf-8")) if info_path.exists() else {}
        if (folder / "articles.pkl").exists():
            articles = pd.read_pickle(folder / "articles.pkl")
            emb = np.load(folder / "embeddings.npy") if (folder / "embeddings.npy").exists() else None
            graph = joblib.load(folder / "knowledge_graph.joblib") \
                if (folder / "knowledge_graph.joblib").exists() else None
            bot.index_articles(articles, embeddings=emb, graph=graph, build_graph=False,
                               reference_date=bot.info.get("reference_date"))
        return bot

    # ------------------------------------------------------------------
    # One article
    # ------------------------------------------------------------------
    def analyze_article(self, title: str, content: str, summarize: bool = True,
                        translate: bool = True, emotions: bool = True, relationships: bool = True,
                        similar: bool = True, cultural_context: bool = True,
                        enhance: bool = False, language: str = None) -> dict:
        """Full analysis of one article (midterm process_article, expanded).

        Steps: language -> English translation (other languages) -> category -> tone ->
        emotions -> names -> relationships -> topics -> summary + headline -> similar
        articles (after index_articles) -> cultural context (other languages) ->
        enhancement (Wikipedia, only if ``enhance=True``) -> insights.

        Every section in SECTIONS is present (None if switched off or not possible).
        ``timings`` holds the seconds per step and ``errors`` any step that failed.
        """
        return self._analyze(title, content, language=language, summarize=summarize,
                             translate=translate, emotions=emotions, relationships=relationships,
                             similar=similar, cultural_context=cultural_context, enhance=enhance)

    def _step(self, results, name, func, *args, **kwargs):
        """Run one step, record its time and any error."""
        start = time.perf_counter()
        try:
            value = func(*args, **kwargs)
        except Exception as err:  # noqa: BLE001 - one step must not stop the rest
            logger.warning("%s failed: %s", name, err)
            results["errors"][name] = f"{type(err).__name__}: {err}"
            value = None
        results["timings"][name] = round(time.perf_counter() - start, 4)
        return value

    def _analyze(self, title, content, language=None, english=None, summary=None,
                 summarize=True, translate=True, emotions=True, relationships=True, similar=True,
                 cultural_context=True, enhance=False) -> dict:
        title, content = str(title or ""), str(content or "")
        r = {"title": title, **{s: None for s in SECTIONS}, "timings": {}, "errors": {}}
        original = f"{title}. {content}".strip(" .")

        # Language and translation
        if language is None and self.language_detector is not None:
            r["language"] = self._step(r, "language", self.language_detector.detect_language, original)
        elif language is not None:
            r["language"] = {"language": language, "confidence": None, "reliable": True}
        lang = (r["language"] or {}).get("language", "en")
        title_en, content_en = title, content
        if english is not None:
            title_en, content_en = english
            r["translation"] = {"title": title_en, "text": content_en, "source_language": lang}
        elif lang not in ("en", "unknown") and translate and self.translator is not None:
            out = self._step(r, "translation", self.translator.translate_batch, [title, content], lang)
            if out:
                title_en, content_en = out
                r["translation"] = {"title": title_en, "text": content_en, "source_language": lang}
        full_en = f"{title_en}. {content_en}".strip(" .")

        # Category, tone, emotions
        r["classification"] = self._step(r, "classification", self.classifier.predict_with_confidence,
                                         title_en, content_en)
        r["sentiment"] = self._step(r, "sentiment", self.sentiment.analyze_article_sentiment, full_en)
        if emotions and self.use_transformers and full_en:
            r["emotions"] = self._step(r, "emotions", self.sentiment.analyze_emotions, full_en)

        # Names and relationships
        if self.entity_mapper is not None:
            r["entities"] = self._step(r, "entities", self.entity_mapper.extract_entities, full_en)
            if relationships:
                r["relationships"] = self._step(r, "relationships",
                                                self.entity_mapper.extract_relationships, full_en)

        # Topics (named)
        if self.topic_modeler is not None and self.topic_modeler.model is not None and full_en:
            mix = self._step(r, "topics", self.topic_modeler.get_article_topics,
                             self.preprocessor.preprocess(full_en))
            if mix:
                names = self.topic_modeler.get_topic_names()
                r["topics"] = [{"topic": t, "name": names[t], "share": s}
                               for t, s in list(mix.items())[:3]]

        # Summary and headline
        if summary is not None:
            r["summary"] = summary
        elif summarize and self.summarizer is not None and content_en.strip():
            r["summary"] = self._step(r, "summary", self.summarizer.summarize_article, content_en)
            if r["summary"] is not None:
                r["summary_method"] = self.summarizer.last_method
            r["headline"] = self._step(r, "headline", self.summarizer.generate_headline, content_en)

        # Similar articles in the indexed collection
        if similar and self.search_engine is not None and self.search_engine.doc_embeddings is not None \
                and full_en:
            hits = self._step(r, "similar_articles", self.search_engine.semantic_search,
                              full_en[:2000], top_k=4)
            # an article that is already in the collection would find itself first
            hits = [h for h in (hits or []) if h["score"] < settings.DUPLICATE_SIMILARITY][:3]
            if hits:
                r["similar_articles"] = [{k: h.get(k) for k in ("title", "score", "category",
                                                                  "predicted_category", "source", "date")
                                          if k in h} for h in hits]

        # Cultural context (articles not in English)
        if cultural_context and lang not in ("en", "unknown") and self.cross_lingual is not None \
                and r["translation"]:
            r["cultural_context"] = self._step(r, "cultural_context",
                                               self.cross_lingual.extract_cultural_context,
                                               original, lang, translation=full_en)

        # Enhancement (related coverage, entity background, Wikipedia)
        if enhance and self.enhancer is not None:
            r["enhancement"] = self._step(r, "enhancement", self.enhancer.enhance_article, content_en,
                                          title=title_en, use_wikipedia=True)

        r["insights"] = self.generate_article_insights(r)
        r["total_seconds"] = round(sum(r["timings"].values()), 3)
        return r

    def generate_article_insights(self, results: dict) -> list:
        """Plain-English insights for one article (from the midterm generate_insights)."""
        insights = []
        lang = results.get("language")
        if lang and lang.get("language") not in (None, "en"):
            conf = lang.get("confidence")
            insights.append(f"Written in {lang['language']}"
                            + (f" ({conf:.0%} confident)" if conf is not None else "")
                            + ("; analyzed in English translation" if results.get("translation") else ""))
        cls = results.get("classification")
        if cls:
            if cls.get("needs_review"):
                insights.append(f"Category unclear: best guess {cls['category']} "
                                f"({cls['confidence']:.0%}) - flag for human review")
            else:
                insights.append(f"Category: {cls['category']} ({cls['confidence']:.0%} confident)")
        sent = results.get("sentiment")
        if sent:
            insights.append(f"Tone: {sent['sentiment_label']} (score {sent['compound']:.2f})")
        emo = results.get("emotions")
        if emo and emo.get("dominant_non_neutral"):
            insights.append(f"Strongest emotion apart from neutral: {emo['dominant_non_neutral']}")
        ents = results.get("entities")
        if ents:
            keys = [e["text"] for e in ents if e["label"] in settings.KEY_ENTITY_LABELS]
            if keys:
                insights.append("Key people/organizations/places: "
                                + ", ".join(list(dict.fromkeys(keys))[:3]))
        rels = results.get("relationships")
        if rels:
            first = rels[0]
            insights.append(f"Relationship: {first['source']} - {first['relation']} - {first['target']}")
        topics = results.get("topics")
        if topics:
            insights.append(f"Main topic: {topics[0]['name']} ({topics[0]['share']:.0%})")
        similar = results.get("similar_articles")
        if similar:
            insights.append(f"Most similar indexed article: \"{similar[0].get('title')}\" "
                            f"(similarity {similar[0]['score']:.2f})")
        ctx = results.get("cultural_context")
        if ctx and ctx.get("needs_context"):
            insights.append("May need explaining to English readers: "
                            + ", ".join(n["name"] for n in ctx["needs_context"][:3]))
        if results.get("errors"):
            insights.append("Steps that failed: " + ", ".join(results["errors"]))
        return insights

    # ------------------------------------------------------------------
    # Many articles
    # ------------------------------------------------------------------
    def batch_analysis(self, df, summarize: bool = True, translate: bool = True,
                       emotions: bool = False, relationships: bool = False, similar: bool = False,
                       cultural_context: bool = False, show_progress: bool = True) -> list:
        """Analyze many articles (title/content columns; optional language column).

        GPU-heavy steps run in batches first (language detection, translation per language,
        summaries), then each article is analyzed with a progress bar. A failure in one
        article (or one batch) is recorded in that article's ``error``/``errors`` and the
        rest carry on. Use results_table() to turn the result into a DataFrame.
        """
        started = time.perf_counter()
        df = df.reset_index(drop=False).rename(columns={"index": "row"})
        titles = df["title"].fillna("").astype(str).tolist() if "title" in df.columns else [""] * len(df)
        contents = df["content"].fillna("").astype(str).tolist() if "content" in df.columns else [""] * len(df)
        n = len(df)

        # 1. Languages
        if "language" in df.columns:
            langs = df["language"].fillna("en").tolist()
        elif self.language_detector is not None:
            langs = [d["language"] for d in self.language_detector.detect_batch(
                [f"{t}. {c}" for t, c in zip(titles, contents)])]
        else:
            langs = ["en"] * n

        # 2. Translation, one batch per language
        english = {}
        if translate and self.translator is not None:
            for lang in sorted(set(langs) - {"en", "unknown"}):
                rows = [i for i in range(n) if langs[i] == lang]
                try:
                    out = self.translator.translate_batch([titles[i] for i in rows]
                                                          + [contents[i] for i in rows], lang)
                    for k, i in enumerate(rows):
                        english[i] = (out[k], out[len(rows) + k])
                except Exception as err:  # noqa: BLE001
                    logger.error("Translating %s failed (%s); those articles are analyzed as they are.",
                                 lang, err)

        # 3. Summaries in batches (one failure -> retried one by one)
        summaries = {}
        if summarize and self.summarizer is not None:
            pending = [i for i in range(n) if (english.get(i, (titles[i], contents[i]))[1]).strip()]
            texts = [english.get(i, (titles[i], contents[i]))[1] for i in pending]
            try:
                for i, s in zip(pending, self.summarizer.summarize_many(texts, "balanced")):
                    summaries[i] = s
            except Exception as err:  # noqa: BLE001
                logger.error("Batch summaries failed (%s); trying one by one.", err)
                for i, t in zip(pending, texts):
                    try:
                        summaries[i] = self.summarizer.summarize_article(t)
                    except Exception as err2:  # noqa: BLE001
                        logger.error("Summary for row %s failed: %s", df.at[i, "row"], err2)

        # 4. Everything else, article by article
        records = []
        iterator = tqdm(range(n), total=n, desc="Analyzing articles", disable=not show_progress)
        for i in iterator:
            try:
                rec = self._analyze(titles[i], contents[i], language=langs[i], english=english.get(i),
                                    summary=summaries.get(i), summarize=False, translate=False,
                                    emotions=emotions, relationships=relationships, similar=similar,
                                    cultural_context=cultural_context)
                rec["row"] = df.at[i, "row"]
                rec["error"] = None
                for col in ("category", "date", "source"):
                    if col in df.columns:
                        rec[f"original_{col}"] = df.at[i, col]
            except Exception as err:  # noqa: BLE001 - one article must not stop the batch
                logger.error("Article %s failed: %s", df.at[i, "row"], err)
                rec = {"row": df.at[i, "row"], "title": titles[i], "error": f"{type(err).__name__}: {err}",
                       "insights": [], "timings": {}, "errors": {}}
            records.append(rec)
        # whole batch incl. the batched translation and summaries (per-article timings leave them out)
        per_article = round((time.perf_counter() - started) / max(n, 1), 3)
        for rec in records:
            rec["batch_seconds_per_article"] = per_article
        failed = sum(1 for r in records if r["error"] or r.get("errors"))
        if failed:
            logger.warning("%d of %d articles had a failed step (see 'error'/'errors').", failed, n)
        return records

    @staticmethod
    def results_table(records) -> pd.DataFrame:
        """One row per analyzed article - easy to read, filter and save as CSV."""
        rows = []
        for r in records:
            cls = r.get("classification") or {}
            sent = r.get("sentiment") or {}
            topics = r.get("topics") or []
            ents = r.get("entities") or []
            emo = r.get("emotions") or {}
            rows.append({
                "row": r.get("row"),
                "title": r.get("title"),
                "language": (r.get("language") or {}).get("language"),
                "title_en": (r.get("translation") or {}).get("title"),
                "category": cls.get("category"),
                "confidence": cls.get("confidence"),
                "needs_review": cls.get("needs_review"),
                "original_category": r.get("original_category"),
                "tone": sent.get("compound"),
                "sentiment_label": sent.get("sentiment_label"),
                "emotion": emo.get("dominant_non_neutral"),
                "main_topic": topics[0]["name"] if topics else None,
                "key_names": ", ".join(list(dict.fromkeys(
                    e["text"] for e in ents if e["label"] in settings.KEY_ENTITY_LABELS))[:5]),
                "summary": r.get("summary"),
                "date": r.get("original_date"),
                "source": r.get("original_source"),
                "seconds": round(sum((r.get("timings") or {}).values()), 3),
                "error": r.get("error") or ("; ".join(f"{k}: {v}" for k, v in r["errors"].items())
                                            if r.get("errors") else None),
            })
        return pd.DataFrame(rows)

    # ------------------------------------------------------------------
    # Conversation
    # ------------------------------------------------------------------
    def process_query(self, user_query: str) -> str:
        """Answer a natural-language question about the indexed articles."""
        if self.query_processor is None:
            return "The conversational interface isn't available."
        if self.query_processor.articles is None:
            return "No articles loaded yet - run index_articles(df) first."
        return self.query_processor.process_query(user_query)

    # ------------------------------------------------------------------
    # Collection report
    # ------------------------------------------------------------------
    def generate_insights_report(self, df=None, records=None, report_type: str = "comprehensive",
                                 name: str = "insights_report", save: bool = True,
                                 charts: bool = True) -> dict:
        """Collection-level report, saved as JSON and Markdown in data/results/.

        Args:
            df: the articles (default: the indexed collection).
            records: batch_analysis() output, to add a section about that batch.
            report_type: "comprehensive" (everything) or "brief" (overview + insights).

        Sections: overview, categories, sentiment (overall, by category, by month),
        topics, top entities, insights (plain-English findings), batch results, charts.
        """
        df = self.articles if df is None else df.reset_index(drop=True).copy()
        if df is None or len(df) == 0:
            raise ValueError("No articles - pass a DataFrame or run index_articles() first")
        df = df.copy()
        report_note = None
        if ("category" not in df.columns or df["category"].isna().all()) and "predicted_category" in df.columns:
            df["category"] = df["predicted_category"]
            report_note = "Categories are predicted by the BBC-trained classifier."
        elif "category_source" in df.columns and (df["category_source"] == "predicted").any():
            report_note = "Categories are predicted by the BBC-trained classifier."
        if "compound" not in df.columns:
            df = self.sentiment.score_articles(df)
        report = {"title": "NewsBot 2.0 insights report", "report_type": report_type,
                  "generated": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M")}
        if report_note:
            report["note"] = report_note

        # Overview
        overview = {"articles": int(len(df))}
        dates = pd.to_datetime(df["date"], errors="coerce", utc=True) if "date" in df.columns else None
        if dates is not None and dates.notna().any():
            overview["from"] = f"{dates.min():%Y-%m-%d}"
            overview["to"] = f"{dates.max():%Y-%m-%d}"
        if "source" in df.columns:
            overview["websites"] = int(df["source"].nunique())
        if "language" in df.columns:
            overview["languages"] = df["language"].value_counts().to_dict()
        elif self.language_detector is not None:
            sample = (df["title"].fillna("") + ". " + df["content"].fillna("")).head(200)
            found = pd.Series([d["language"] for d in self.language_detector.detect_batch(sample)])
            overview["languages (first 200)"] = found.value_counts().to_dict()
        report["overview"] = overview

        # Insights (plain English)
        if self.enhancer is not None:
            report["insights"] = self._safe("Insights", self.enhancer.generate_insights, df,
                                            graph=self.graph) or []
        else:
            report["insights"] = []

        if report_type == "comprehensive":
            if "category" in df.columns and df["category"].notna().any():
                counts = df["category"].value_counts()
                report["categories"] = {c: {"articles": int(k), "share": round(k / len(df), 3)}
                                        for c, k in counts.items()}
            # Sentiment
            sent = {"average_tone": round(float(df["compound"].mean()), 3),
                    "labels": df["sentiment_label"].value_counts(normalize=True).round(3).to_dict()}
            if "category" in df.columns and df["category"].notna().any():
                sent["by_category"] = df.groupby("category")["compound"].mean().round(3) \
                                        .sort_values().to_dict()
            if dates is not None and dates.notna().sum() >= 10:
                monthly = (df.assign(_m=dates.dt.tz_localize(None).dt.to_period("M"))
                             .groupby("_m")["compound"].agg(["mean", "size"]))
                monthly = monthly[monthly["size"] >= 10]
                sent["by_month"] = {str(k): round(float(v), 3) for k, v in monthly["mean"].items()}
            report["sentiment"] = sent
            # Topics
            if self.topic_modeler is not None and self.topic_modeler.model is not None:
                processed = [self.preprocessor.preprocess(t) for t in
                             (df["title"].fillna("") + " " + df["content"].fillna(""))]
                mix = self._safe("Topic shares", lambda: self.topic_modeler.model.transform(
                    self.topic_modeler.vectorizer.transform(processed)))
                names = self.topic_modeler.get_topic_names()
                if mix is not None:
                    lead = pd.Series(mix.argmax(axis=1)).value_counts(normalize=True)
                    report["topics"] = [{"topic": names[int(t)],
                                         "words": ", ".join(self.topic_modeler.get_topic_words(int(t), 6)),
                                         "share": round(float(s), 3)} for t, s in lead.items()]
            # Entities
            if self.graph is not None and self.graph.number_of_nodes():
                from src.analysis.ner_extractor import EntityRelationshipMapper
                top = EntityRelationshipMapper.top_entities(self.graph, n=10)
                report["top_entities"] = top.to_dict("records")

        # The analyzed batch
        if records:
            table = self.results_table(records)
            batch = {"articles": int(len(table)),
                     "failed": int(table["error"].notna().sum()),
                     "seconds_per_article": records[0].get("batch_seconds_per_article",
                                                           round(float(table["seconds"].mean()), 3)),
                     "per_article_steps_seconds": round(float(table["seconds"].mean()), 3),
                     "predicted_categories": table["category"].value_counts().to_dict(),
                     "needs_review": int(table["needs_review"].fillna(False).sum())}
            if table["original_category"].notna().any():
                both = table.dropna(subset=["original_category", "category"])
                batch["category_accuracy"] = round(float((both["original_category"] == both["category"]).mean()), 3)
            if table["language"].nunique() > 1:
                batch["tone_by_language"] = table.groupby("language")["tone"].mean().round(3).to_dict()
            batch["examples"] = table.head(5)[["title", "category", "sentiment_label", "summary"]] \
                .to_dict("records")
            report["batch"] = batch

        # Charts
        if save and charts and report_type == "comprehensive":
            report["charts"] = self._report_charts(df, dates, name)

        if save:
            from src.utils.export import export_json, export_markdown_report
            report["saved_to"] = {"json": export_json(report, name)}
            report["saved_to"]["markdown"] = export_markdown_report(report, name)
            if records:
                from src.utils.export import export_csv
                report["saved_to"]["batch_csv"] = export_csv(self.results_table(records), f"{name}_batch")
        return report

    def _report_charts(self, df, dates, name) -> dict:
        """Category mix and monthly tone charts (PNG) for the report."""
        import matplotlib.pyplot as plt
        from src.utils.visualization import save_figure

        out = {}
        try:
            if "category" in df.columns and df["category"].notna().any():
                fig, ax = plt.subplots(figsize=(6, 3.2))
                df["category"].value_counts().sort_values().plot.barh(ax=ax, color="#4c72b0")
                ax.set_title("Articles per category")
                ax.set_xlabel("articles")
                out["categories"] = save_figure(fig, f"{name}_categories").name
                plt.close(fig)
            if dates is not None and dates.notna().sum() >= 10:
                monthly = (df.assign(_m=dates.dt.tz_localize(None).dt.to_period("M").dt.to_timestamp())
                             .groupby("_m")["compound"].agg(["mean", "size"]))
                monthly = monthly[monthly["size"] >= 10]
                if len(monthly) >= 2:
                    fig, ax = plt.subplots(figsize=(7, 3.2))
                    ax.plot(monthly.index, monthly["mean"], marker="o")
                    ax.axhline(0, color="gray", linewidth=0.8)
                    ax.set_title("Average tone per month")
                    ax.set_ylabel("tone (-1 to 1)")
                    fig.autofmt_xdate()
                    out["tone_by_month"] = save_figure(fig, f"{name}_tone_by_month").name
                    plt.close(fig)
        except Exception as err:  # noqa: BLE001
            logger.warning("Report charts failed: %s", err)
        return out

    # ------------------------------------------------------------------
    # Timing
    # ------------------------------------------------------------------
    def benchmark(self, df, n: int = 100, steps=("classification", "ner", "summary",
                                                 "translation", "search"),
                  translation_language: str = None, max_seconds_per_step: float = 600) -> pd.DataFrame:
        """Time the main steps on ``n`` articles on this system's device.

        Uses the batched methods a real run would use. If a step would take longer than
        ``max_seconds_per_step`` (e.g. BART on a CPU), it is timed on fewer articles and
        scaled up (``scaled_from`` says from how many).

        Translation uses rows whose ``language`` column is ``translation_language`` (or
        any non-English language); it's skipped if there are none.
        """
        from src.utils.benchmark import time_steps
        return time_steps(self, df, n=n, steps=steps, translation_language=translation_language,
                          max_seconds_per_step=max_seconds_per_step)
