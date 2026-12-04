"""
Query processing - NEW for the final project.

Course module: 12. Guidance notebook class: ConversationalInterface.
Requirements: handle multi-part questions and keep conversation context.

QueryProcessor.process_query("Show me positive tech news from this week")
    1. split into parts ("... and compare it with business" -> 2 questions)
    2. for each part: intent + details (IntentClassifier)
    3. a follow-up ("What about last month?") fills missing details from the last turn
    4. run the matching action on the article collection: search, summarize,
       analyze, compare, explain, help
    5. remember the turn (ConversationContext) and write the reply (ResponseGenerator)

"Today" is the newest date in the articles (or ``reference_date``), so "this week" means
the last 7 days of the data - the sample is historical news.
"""

import re

import numpy as np
import pandas as pd

from config import settings
from src.conversation.intent_classifier import IntentClassifier
from src.conversation.response_generator import ResponseGenerator
from src.utils.logger import get_logger

logger = get_logger(__name__)

FOLLOW_UP_STARTS = ("what about", "how about", "and what about", "what of", "same for",
                    "same but", "now ", "and ", "also ", "only ", "just ", "ok ", "okay ",
                    "then ", "instead ")
PRONOUNS = re.compile(r"\b(it|them|those|these|that|ones|they)\b")
# A new part of a multi-part question starts with one of these words
PART_STARTERS = {"summarize", "summarise", "compare", "show", "find", "search", "list", "analyze",
                 "analyse", "explain", "tell", "who", "what", "how", "give", "sum", "recap",
                 "contrast", "get", "is", "are", "which"}
_SPLIT_POINTS = re.compile(r"\s*;\s*(?:then\s+|and\s+)?|,?\s+and\s+(?:then\s+|also\s+)?|,?\s+then\s+|,?\s+also\s+",
                           re.IGNORECASE)
# Keys that hold one detail and, for some, a list of several of the same kind
_GROUPS = [("category", "categories"), ("sentiment", "sentiments"),
           ("timeframe", "timeframes"), ("names", None), ("topic", None), ("sort", None)]


class ConversationContext:
    """Remembers the last few turns so follow-ups like "what about last month?" work."""

    def __init__(self, max_turns: int = 10):
        self.max_turns = max_turns
        self.history = []          # list of {"query", "intent", "entities", "results"}
        self.last_entities = {}    # details of the last question (after follow-up merging)
        self.last_intent = None

    def add_turn(self, query, intent, entities, results):
        self.history.append({"query": query, "intent": intent,
                             "entities": entities, "results": results})
        self.history = self.history[-self.max_turns:]
        # the entities passed in are already merged for follow-ups, so they replace the old ones
        self.last_entities = dict(entities)
        self.last_intent = intent

    def reset(self):
        self.history, self.last_entities, self.last_intent = [], {}, None


class QueryProcessor:
    """Main entry point for natural-language questions to NewsBot.

    Args:
        newsbot_system: optional NewsBot2System; its components fill any not given here.
        articles: DataFrame of articles to answer from (title, content, and ideally
            date, source, category or predicted_category). Tone is scored if missing.
        search_engine: SemanticSearchEngine whose encode_documents() was run on these
            articles in the same order (topic matching by meaning; otherwise keywords).
        summarizer: IntelligentSummarizer (otherwise an extractive-only one is used).
        sentiment: SentimentEvolutionTracker (needed only if articles have no tone yet).
        graph: knowledge graph from build_knowledge_graph (for "explain" questions);
            its entity names are also recognised in lowercase questions.
        reference_date: what counts as "today" (default: newest article date).
    """

    def __init__(self, newsbot_system=None, articles=None, search_engine=None, summarizer=None,
                 sentiment=None, graph=None, entity_mapper=None, reference_date=None,
                 intent_classifier=None):
        bot = newsbot_system
        self.newsbot = bot
        self.search_engine = search_engine or getattr(bot, "search_engine", None)
        self.summarizer = summarizer or getattr(bot, "summarizer", None)
        self.sentiment = sentiment or getattr(bot, "sentiment", None)
        self.entity_mapper = entity_mapper or getattr(bot, "entity_mapper", None)
        self.graph = graph
        self.intents = intent_classifier or IntentClassifier(
            nlp=getattr(self.entity_mapper, "nlp", None))
        if graph is not None:
            self.intents.set_known_names(graph.nodes)
        self.responder = ResponseGenerator()
        self.context = ConversationContext()
        self.last_results = []    # details of the last process_query call (for notebooks)
        self.articles = None
        self.reference_date = None
        if articles is not None:
            self.set_articles(articles, reference_date)

    # ------------------------------------------------------------------
    # Data
    # ------------------------------------------------------------------
    def set_articles(self, articles: pd.DataFrame, reference_date=None):
        """Prepare the article collection: tone, dates, category column, search text."""
        df = articles.reset_index(drop=True).copy()
        for col in ("title", "content"):
            if col not in df.columns:
                df[col] = ""
        if "compound" not in df.columns:
            if self.sentiment is None:
                from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
                self.sentiment = SentimentEvolutionTracker()
            df = self.sentiment.score_articles(df)
        if "sentiment_label" not in df.columns:
            df["sentiment_label"] = np.where(
                df["compound"] >= settings.SENTIMENT_POSITIVE_THRESHOLD, "positive",
                np.where(df["compound"] <= settings.SENTIMENT_NEGATIVE_THRESHOLD, "negative", "neutral"))
        if "category" in df.columns and df["category"].notna().any():
            df["_category"] = df["category"]
        elif "predicted_category" in df.columns:
            df["_category"] = df["predicted_category"]
        else:
            df["_category"] = None
        df["_date"] = (pd.to_datetime(df["date"], errors="coerce", utc=True).dt.tz_localize(None)
                       if "date" in df.columns else pd.NaT)
        df["_text"] = df["title"].fillna("").astype(str) + ". " + df["content"].fillna("").astype(str)
        self.articles = df
        if reference_date is not None:
            self.reference_date = pd.Timestamp(reference_date)
        elif df["_date"].notna().any():
            self.reference_date = df["_date"].max()
        if self.search_engine is not None and self.search_engine.doc_embeddings is not None \
                and len(self.search_engine.doc_embeddings) != len(df):
            logger.warning("The search engine holds %d articles but %d were given - topic "
                           "matching will use keywords instead.",
                           len(self.search_engine.doc_embeddings), len(df))
        return self

    # ------------------------------------------------------------------
    # Main loop
    # ------------------------------------------------------------------
    def process_query(self, query: str) -> str:
        """Answer a question (or several joined with "and"/"then"/";")."""
        self.last_results = []
        parts = self.split_multi_part(query)
        answers = [self._process_one(part, part_number=i) for i, part in enumerate(parts)]
        if len(answers) == 1:
            return answers[0]
        return "\n\n".join(f"({i}) {part}\n{answer}"
                           for i, (part, answer) in enumerate(zip(parts, answers), start=1))

    def split_multi_part(self, query: str) -> list:
        """Split a question with several requests into separate questions.

        "Summarize tech news and compare it with business"
            -> ["Summarize tech news", "compare it with business"]
        A split only happens where the next word starts a new request (summarize,
        compare, show, who, how...), so "Compare Apple and Google" stays whole.
        """
        query = str(query or "").strip()
        parts, start = [], 0
        for m in _SPLIT_POINTS.finditer(query):
            following = query[m.end():].split()
            if following and following[0].lower().strip(",.?!") in PART_STARTERS:
                parts.append(query[start:m.start()])
                start = m.end()
        parts.append(query[start:])
        parts = [p.strip(" ,;.") for p in parts if p.strip(" ,;.?!")]
        return parts or [query]

    # ------------------------------------------------------------------
    def _is_follow_up(self, query: str, entities: dict, part_number: int) -> bool:
        if not self.context.history:
            return False
        q = query.lower().strip()
        if q.startswith(FOLLOW_UP_STARTS):
            return True
        has_subject = any(k in entities for k in ("category", "names", "topic"))
        if PRONOUNS.search(q) and not has_subject:
            return True
        # a later part of a multi-part question that refers back ("compare it with business")
        if part_number > 0 and PRONOUNS.search(q):
            return True
        # very short with only filters, e.g. "negative ones?" or "in Politics"
        if len(q.split()) <= 4 and not self.intents.keyword_intent(q) and entities:
            return True
        return False

    @staticmethod
    def _merge(previous: dict, new: dict) -> dict:
        """New details replace old ones of the same kind; everything else carries over."""
        merged = dict(previous)
        for single, many in _GROUPS:
            if single in new or (many and many in new):
                merged.pop(single, None)
                if many:
                    merged.pop(many, None)
        merged.update(new)
        return merged

    def _process_one(self, query: str, part_number: int = 0) -> str:
        info = self.intents.classify_intent(query)
        intent = info["intent"]
        new_entities = self.intents.extract_query_entities(query)
        entities = dict(new_entities)
        follow_up = self._is_follow_up(query, new_entities, part_number)
        previous = dict(self.context.last_entities)
        if follow_up:
            explicit = self.intents.keyword_intent(query)
            if explicit is None or explicit == "help":
                intent = self.context.last_intent or intent
            elif explicit != intent:
                intent = explicit
            if intent == "compare":
                entities = self._fill_compare_sides(entities, previous)
            else:
                entities = self._merge(previous, new_entities)
        elif intent == "compare":
            entities = self._fill_compare_sides(entities, {})
        try:
            results = self._run(intent, entities)
        except Exception as err:  # noqa: BLE001 - one bad question shouldn't break the chat
            logger.exception("Query failed: %s", query)
            results = {"action": "error", "message": str(err)}
        self.context.add_turn(query, intent, entities, results)
        self.last_results.append({"query": query, "intent": intent,
                                  "confidence": info["confidence"], "method": info["method"],
                                  "follow_up": follow_up, "entities": entities,
                                  "results": results})
        return self.responder.generate_response(results, intent, entities)

    @staticmethod
    def _fill_compare_sides(entities: dict, previous: dict) -> dict:
        """'compare it with business' after a Tech question -> compare Tech and Business."""
        out = dict(entities)
        for single, many, key in (("category", "categories", "categories"),
                                  ("timeframe", "timeframes", "timeframes"),
                                  ("sentiment", "sentiments", "sentiments")):
            if single in out and many not in out and previous.get(single) \
                    and previous[single] != out[single]:
                out[many] = [previous[single], out[single]]
        if len(out.get("names", [])) == 1 and previous.get("names") \
                and previous["names"][0] != out["names"][0]:
            out["names"] = [previous["names"][0], out["names"][0]]
        # keep the earlier question's other filters (e.g. its timeframe)
        for single, many in _GROUPS:
            if single in previous and single not in out and (not many or many not in out) \
                    and single not in ("topic", "sort"):
                out[single] = previous[single]
        return out

    # ------------------------------------------------------------------
    # Filters
    # ------------------------------------------------------------------
    def time_range(self, timeframe: str):
        """(start, end, label) for a timeframe, counted back from reference_date."""
        ref = self.reference_date
        if ref is None or not timeframe:
            return None, None, None
        end_of = lambda t: t.normalize() + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)  # noqa: E731
        day = ref.normalize()
        fmt = lambda a, b: f"{a:%b %d, %Y} - {b:%b %d, %Y}"  # noqa: E731
        if timeframe == "today":
            start, end, label = day, end_of(ref), f"today ({day:%b %d, %Y})"
        elif timeframe == "yesterday":
            d = day - pd.Timedelta(days=1)
            start, end, label = d, end_of(d), f"yesterday ({d:%b %d, %Y})"
        elif timeframe == "week":
            start, end = day - pd.Timedelta(days=6), end_of(ref)
            label = f"this week ({fmt(start, end)})"
        elif timeframe == "last_week":
            start, end = day - pd.Timedelta(days=13), end_of(day - pd.Timedelta(days=7))
            label = f"last week ({fmt(start, end)})"
        elif timeframe == "recent":
            start, end = day - pd.Timedelta(days=settings.RECENT_DAYS - 1), end_of(ref)
            label = f"the last {settings.RECENT_DAYS} days ({fmt(start, end)})"
        elif timeframe in ("month", "last_month"):
            p = ref.to_period("M") - (1 if timeframe == "last_month" else 0)
            start, end = p.start_time, (p.end_time if timeframe == "last_month" else end_of(ref))
            label = f"{'last month' if timeframe == 'last_month' else 'this month'} ({p.strftime('%B %Y')})"
        elif timeframe in ("year", "last_year"):
            p = ref.to_period("Y") - (1 if timeframe == "last_year" else 0)
            start, end = p.start_time, (p.end_time if timeframe == "last_year" else end_of(ref))
            label = f"{'last year' if timeframe == 'last_year' else 'this year'} ({p.year})"
        elif re.fullmatch(r"\d{4}-\d{2}", timeframe):
            p = pd.Period(timeframe, "M")
            start, end, label = p.start_time, p.end_time, p.strftime("%B %Y")
        elif timeframe.startswith("month:"):
            month = int(timeframe.split(":")[1])
            year = ref.year if month <= ref.month else ref.year - 1
            p = pd.Period(f"{year}-{month:02d}", "M")
            start, end, label = p.start_time, p.end_time, p.strftime("%B %Y")
        elif re.fullmatch(r"\d{4}", timeframe):
            p = pd.Period(timeframe, "Y")
            start, end, label = p.start_time, p.end_time, timeframe
        else:
            return None, None, None
        return start, end, label

    def _topic_scores(self, topic: str, idx: np.ndarray):
        """Similarity of each article (rows idx) to the topic, or None to use keywords."""
        se = self.search_engine
        if se is None or se.doc_embeddings is None or len(se.doc_embeddings) != len(self.articles):
            return None
        q = se._encode([topic])[0]
        return se.doc_embeddings[idx] @ q

    def select(self, entities: dict, use_lists: bool = True):
        """Articles matching the question's details, best first.

        Returns:
            (DataFrame with a ``match`` column, notes dict with time_label and
            how the topic was matched).
        """
        if self.articles is None:
            raise RuntimeError("No articles loaded - pass articles= or call set_articles().")
        df = self.articles
        mask = pd.Series(True, index=df.index)
        notes = {}
        if self.reference_date is not None:
            # nothing after "today" - those articles haven't been written yet
            mask &= ~(df["_date"] > self.reference_date.normalize() + pd.Timedelta(days=1))
        cats = entities.get("categories") if use_lists else None
        if cats:
            mask &= df["_category"].isin(cats)
        elif entities.get("category"):
            mask &= df["_category"] == entities["category"]
        sents = entities.get("sentiments") if use_lists else None
        if sents:
            mask &= df["sentiment_label"].isin(sents)
        elif entities.get("sentiment"):
            mask &= df["sentiment_label"] == entities["sentiment"]
        if entities.get("timeframe"):
            start, end, label = self.time_range(entities["timeframe"])
            notes["time_label"] = label
            if start is not None:
                mask &= df["_date"].between(start, end)
            else:
                notes["no_dates"] = True
        for name in entities.get("names", []):
            pattern = r"\b" + re.escape(name) + r"\b"
            mask &= df["_text"].str.contains(pattern, case=False, regex=True)
        out = df[mask].copy()
        out["match"] = 1.0
        topic = entities.get("topic")
        if topic and len(out):
            scores = self._topic_scores(topic, out.index.to_numpy())
            if scores is not None:
                out["match"] = scores
                out = out[out["match"] >= settings.TOPIC_MIN_SIMILARITY]
                notes["topic_method"] = "meaning"
            else:
                words = [w for w in topic.split() if len(w) > 2]
                hit = out["_text"].str.lower().apply(lambda t: sum(w in t for w in words))
                out["match"] = hit / max(len(words), 1)
                out = out[hit > 0]
                notes["topic_method"] = "keywords"
        out = out.drop_duplicates("title")  # the same story copied on several pages
        sort = entities.get("sort")
        if topic:
            out = out.sort_values("match", ascending=False)
        elif sort == "most_negative" or entities.get("sentiment") == "negative":
            out = out.sort_values("compound")
        elif sort == "most_positive" or entities.get("sentiment") == "positive":
            out = out.sort_values("compound", ascending=False)
        elif out["_date"].notna().any():
            out = out.sort_values("_date", ascending=False)
        return out, notes

    @staticmethod
    def _article(row) -> dict:
        return {"title": row["title"],
                "source": row.get("source"),
                "date": None if pd.isna(row["_date"]) else row["_date"].strftime("%Y-%m-%d"),
                "category": row["_category"],
                "tone": round(float(row["compound"]), 2),
                "match": round(float(row["match"]), 2)}

    @staticmethod
    def _tone_stats(df) -> dict:
        if not len(df):
            return {"count": 0}
        share = df["sentiment_label"].value_counts(normalize=True)
        return {"count": int(len(df)), "avg_tone": round(float(df["compound"].mean()), 3),
                "positive": round(float(share.get("positive", 0)), 3),
                "neutral": round(float(share.get("neutral", 0)), 3),
                "negative": round(float(share.get("negative", 0)), 3)}

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------
    def _run(self, intent: str, entities: dict) -> dict:
        if intent == "help":
            return {"action": "help"}
        if self.articles is None:
            return {"action": "error", "message": "no articles are loaded"}
        action = {"search": self._search, "summarize": self._summarize, "analyze": self._analyze,
                  "compare": self._compare, "explain": self._explain}.get(intent, self._search)
        return action(entities)

    def _search(self, entities):
        found, notes = self.select(entities)
        return {"action": "search", "count": int(len(found)), **notes,
                "articles": [self._article(r) for _, r in found.head(settings.MAX_SEARCH_RESULTS).iterrows()]}

    def _summarize(self, entities):
        found, notes = self.select(entities)
        use = found.head(settings.SUMMARY_MAX_ARTICLES)
        result = {"action": "summarize", "count": int(len(found)), "used": int(len(use)), **notes,
                  "articles": [self._article(r) for _, r in use.iterrows()]}
        if len(use):
            if self.summarizer is None:
                from src.language_models.summarizer import IntelligentSummarizer
                self.summarizer = IntelligentSummarizer(use_transformer=False)
            result["summary"] = self.summarizer.summarize_multiple_articles(use["content"].tolist())
            result["summary_method"] = self.summarizer.last_method
        return result

    def _analyze(self, entities):
        found, notes = self.select(entities)
        result = {"action": "analyze", **notes, **self._tone_stats(found)}
        if len(found):
            result["most_positive"] = self._article(found.loc[found["compound"].idxmax()])
            result["most_negative"] = self._article(found.loc[found["compound"].idxmin()])
            dated = found[found["_date"].notna()]
            if len(dated) >= 10:
                span = (dated["_date"].max() - dated["_date"].min()).days
                freq = "M" if span > 62 else "W"
                periods = dated.groupby(dated["_date"].dt.to_period(freq))["compound"].agg(["mean", "size"])
                periods = periods[periods["size"] >= 3].tail(12)
                result["by_period"] = [{"period": str(p if freq == "M" else p.start_time.date()),
                                        "avg_tone": round(float(r["mean"]), 3), "count": int(r["size"])}
                                       for p, r in periods.iterrows()]
                result["period_unit"] = "month" if freq == "M" else "week"
            if "dominant_non_neutral" in found.columns and found["dominant_non_neutral"].notna().any():
                result["top_emotion"] = found["dominant_non_neutral"].value_counts().index[0]
        return result

    def _compare(self, entities):
        sides = []
        for key, single, label in (("categories", "category", "category"),
                                   ("names", "names", "name"),
                                   ("timeframes", "timeframe", "timeframe"),
                                   ("sentiments", "sentiment", "tone")):
            values = entities.get(key) or []
            if len(values) >= 2:
                for value in values[:4]:
                    side = {k: v for k, v in entities.items()
                            if k not in ("categories", "timeframes", "sentiments", "sort")}
                    side[single] = [value] if single == "names" else value
                    found, notes = self.select(side, use_lists=False)
                    stats = self._tone_stats(found)
                    stats["label"] = value if key != "timeframes" else (notes.get("time_label") or value)
                    if len(found):
                        stats["top"] = self._article(found.iloc[0])
                    sides.append(stats)
                return {"action": "compare", "dimension": label, "sides": sides}
        if not entities.get("categories") and not entities.get("category") \
                and not entities.get("names") and self.articles["_category"].notna().any():
            # "rank the categories by tone" - compare every category
            for cat in sorted(self.articles["_category"].dropna().unique()):
                found, _ = self.select({**entities, "category": cat}, use_lists=False)
                sides.append({**self._tone_stats(found), "label": cat})
            return {"action": "compare", "dimension": "category", "sides": sides}
        return {"action": "compare", "dimension": None, "sides": [], "need_two": True}

    def _explain(self, entities):
        names = list(entities.get("names", []))
        subject = names[0] if names else entities.get("topic")
        if not subject:
            return {"action": "explain", "name": None}
        side = {k: v for k, v in entities.items() if k not in ("names", "topic")}
        side["names" if names else "topic"] = [subject] if names else subject
        found, notes = self.select(side, use_lists=False)
        result = {"action": "explain", "name": subject, **notes, **self._tone_stats(found)}
        if len(found):
            cats = found["_category"].value_counts(normalize=True)
            if len(cats):
                result["main_category"] = cats.index[0]
                result["main_category_share"] = round(float(cats.iloc[0]), 2)
            result["example"] = self._article(found.iloc[0])
        if self.graph is not None and self.graph.number_of_nodes():
            from src.analysis.ner_extractor import EntityRelationshipMapper as ERM
            try:
                node = ERM._resolve_name(self.graph, subject)
                result["graph_name"] = node
                result["graph_articles"] = int(self.graph.nodes[node].get("articles", 0))
                nbrs = sorted(self.graph[node].items(), key=lambda kv: kv[1].get("weight", 0),
                              reverse=True)[:5]
                result["often_with"] = [{"name": n, "articles": int(d.get("weight", 0)),
                                         "relations": list(d.get("relations", []))[:3]}
                                        for n, d in nbrs]
                if len(names) >= 2:
                    mapper = self.entity_mapper or ERM.__new__(ERM)
                    result["connection"] = ERM.find_entity_connections(mapper, self.graph,
                                                                       names[0], names[1])
            except ValueError:
                result["graph_name"] = None
        return result
