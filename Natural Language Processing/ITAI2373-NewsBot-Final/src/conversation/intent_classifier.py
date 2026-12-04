"""
Intent classification - NEW for the final project (part of Conversational, 15 points).

Course modules: 7 and 12. Works out what the user wants from a question like
"Show me positive tech news from this week".

Two parts:
    classify_intent()        - search / summarize / analyze / compare / explain / help,
                               from a TF-IDF + Logistic Regression model trained on
                               ~20 example questions per intent (intent_examples.py).
                               Low-confidence predictions fall back to keyword rules.
    extract_query_entities() - category, sentiment, timeframe, names and the remaining
                               topic words, from keyword lists plus spaCy for names.
"""

import re

from config import settings
from src.conversation.intent_examples import TRAIN_EXAMPLES
from src.utils.logger import get_logger

logger = get_logger(__name__)

# Keyword rules - used when the model isn't confident (or isn't trained)
INTENT_KEYWORDS = {
    "search": ["show", "find", "search", "list", "articles about", "news about", "look up"],
    "summarize": ["summarize", "summarise", "summary", "sum up", "tl;dr", "recap", "gist",
                  "overview", "highlights", "brief me"],
    "analyze": ["sentiment", "tone", "analyze", "analyse", "trend", "how positive",
                "how negative", "mood", "feel"],
    "compare": ["compare", "versus", " vs ", "vs.", "difference between", "differ",
                "more positive than", "more negative than", "contrast"],
    "explain": ["who is", "what is", "tell me about", "relationship", "connected",
                "explain", "background", "linked"],
    "help": ["help", "what can you do", "how do i", "example"],
}

# Words that point to each BBC category
CATEGORY_WORDS = {
    "Business": ["business", "economy", "economic", "finance", "financial", "market", "markets",
                 "stock", "stocks", "money", "company", "companies", "trade", "banking"],
    "Entertainment": ["entertainment", "film", "films", "movie", "movies", "music", "celebrity",
                      "celebrities", "tv", "television", "showbiz", "cinema", "hollywood"],
    "Politics": ["politics", "political", "election", "elections", "government", "parliament",
                 "congress", "policy"],
    "Sport": ["sport", "sports", "football", "soccer", "tennis", "rugby", "cricket", "olympics",
              "athletics", "golf", "basketball"],
    "Tech": ["tech", "technology", "technological", "computer", "computers", "internet",
             "software", "gadget", "gadgets", "digital", "online", "smartphone", "smartphones"],
}
SENTIMENT_WORDS = {
    "positive": ["positive", "good", "happy", "happier", "upbeat", "optimistic", "cheerful",
                 "uplifting", "hopeful"],
    "negative": ["negative", "bad", "sad", "worrying", "pessimistic", "gloomy", "depressing",
                 "grim", "unhappy"],
    "neutral": ["neutral"],
}
# (pattern, timeframe label) - checked in order, longest phrases first
TIMEFRAME_PATTERNS = [
    (r"\b(?:last|past|previous) week\b", "last_week"),
    (r"\b(?:last|past|previous) month\b", "last_month"),
    (r"\b(?:last|past|previous) year\b", "last_year"),
    (r"\bthis week'?s?\b|\bthe week\b", "week"),
    (r"\bthis month'?s?\b", "month"),
    (r"\bthis year'?s?\b", "year"),
    (r"\btoday'?s?\b", "today"),
    (r"\byesterday'?s?\b", "yesterday"),
    (r"\b(?:latest|recent|recently|lately)\b", "recent"),
]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
          "september", "october", "november", "december"]
_MONTH_RE = re.compile(r"\b(" + "|".join(MONTHS) + r")(?:\s+(\d{4}))?\b", re.IGNORECASE)
_YEAR_RE = re.compile(r"\b(?:in\s+)?(20\d\d|19\d\d)\b")

# Words that are part of how people ask, not what they ask about
QUESTION_WORDS = set("""
show me find search list get give display pull up look bring any some articles article news
stories story coverage about on of for from the a an and or with please i want to read is are
there what whats what's how has have had been do does did which who tell more summarize
summarise summary sum gist tldr tl;dr recap brief overview highlights main points key short
quick version analyze analyse analysis sentiment tone mood trend trends feel feels
changed over time compare compared comparison versus vs vs. difference different between
contrast side by explain background relationship connected connection linked information
it them those these that this mostly overall like can you in nutshell most more less than
mentioning mentions mention talk talking up lately latest recent recently week month year
today yesterday last past previous this's covered cover gets was were only ones one just
all also happened happening now same again instead then were being me my
rank ranked ranking category categories help use using work works example examples
anything something stuff things thing
""".split())

NAME_LABELS = {"PERSON", "ORG", "GPE", "LOC", "NORP", "PRODUCT", "EVENT", "FAC", "WORK_OF_ART"}


class IntentClassifier:
    """Maps a user question to one of settings.SUPPORTED_INTENTS and pulls out its details."""

    def __init__(self, keywords: dict = None, examples=None, nlp=None, known_names=None):
        """
        Args:
            keywords: keyword rules per intent (fallback).
            examples: (question, intent) pairs to train on; default TRAIN_EXAMPLES.
            nlp: a loaded spaCy pipeline for names (loaded on first use if None).
            known_names: optional names NewsBot knows (e.g. knowledge-graph entities),
                matched case-insensitively - catches lowercase names spaCy misses.
        """
        self.keywords = keywords or INTENT_KEYWORDS
        self.examples = list(examples if examples is not None else TRAIN_EXAMPLES)
        self.model = None
        self._nlp = nlp
        self.known_names = {}
        if known_names:
            self.set_known_names(known_names)

    # ------------------------------------------------------------------
    # Intent
    # ------------------------------------------------------------------
    def train(self, examples=None):
        """Fit TF-IDF (words and 2-word phrases) + Logistic Regression on example questions."""
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.linear_model import LogisticRegression
        from sklearn.pipeline import make_pipeline

        if examples is not None:
            self.examples = list(examples)
        texts, labels = zip(*self.examples)
        self.model = make_pipeline(
            TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, lowercase=True,
                            token_pattern=r"(?u)\b\w[\w;']*\b"),
            LogisticRegression(C=10, max_iter=2000, random_state=settings.RANDOM_STATE),
        )
        self.model.fit(texts, labels)
        logger.info("Intent model trained on %d examples", len(texts))
        return self

    def keyword_intent(self, query: str):
        """Keyword-rule intent (or None if no rule matches)."""
        q = f" {query.lower()} "
        hits = {intent: sum(k in q for k in words) for intent, words in self.keywords.items()}
        best = max(hits, key=hits.get)
        return best if hits[best] else None

    def classify_intent(self, query: str) -> dict:
        """What the user wants.

        Returns:
            {"intent": "search", "confidence": 0.82, "method": "model" | "keywords" | "default",
             "scores": {intent: probability}}
        """
        if not str(query or "").strip():
            return {"intent": "help", "confidence": 1.0, "method": "default", "scores": {}}
        if self.model is None:
            self.train()
        probs = self.model.predict_proba([query])[0]
        scores = {str(c): float(p) for c, p in zip(self.model.classes_, probs.round(3))}
        intent = max(scores, key=scores.get)
        confidence = float(scores[intent])
        if confidence >= settings.INTENT_MIN_CONFIDENCE:
            return {"intent": intent, "confidence": confidence, "method": "model", "scores": scores}
        rule = self.keyword_intent(query)
        if rule:
            return {"intent": rule, "confidence": confidence, "method": "keywords", "scores": scores}
        # Unsure and no keyword: search is the safest action if there's something to search for
        return {"intent": intent, "confidence": confidence, "method": "model (low confidence)",
                "scores": scores}

    # ------------------------------------------------------------------
    # Details in the question
    # ------------------------------------------------------------------
    def set_known_names(self, names):
        """Names to recognise even in lowercase ("apple" -> "Apple"). Two-letter names are
        skipped (they match too many ordinary words)."""
        self.known_names = {str(n).lower(): str(n) for n in names if len(str(n)) > 2}

    def _spacy(self):
        if self._nlp is None:
            import spacy
            try:
                self._nlp = spacy.load(settings.SPACY_MODEL)
            except OSError:
                logger.warning("spaCy model missing - names will come from known_names only")
                self._nlp = False
        return self._nlp or None

    @staticmethod
    def _all_found(words_by_key: dict, text: str) -> list:
        found = []
        for key, words in words_by_key.items():
            for w in words:
                m = re.search(r"\b" + re.escape(w) + r"\b", text)
                if m:
                    found.append((m.start(), key, w))
                    break
        return [key for _, key, _ in sorted(found)]

    def _names(self, query: str) -> list:
        names = []
        filler = set(QUESTION_WORDS)
        for words in list(CATEGORY_WORDS.values()) + list(SENTIMENT_WORDS.values()):
            filler.update(words)
        nlp = self._spacy()
        if nlp is not None:
            for ent in nlp(query).ents:
                if ent.label_ not in NAME_LABELS:
                    continue
                name = re.sub(r"^(?:the|a|an)\s+", "", ent.text.strip(" ?.!,'\""), flags=re.I)
                name = re.sub(r"'s$", "", name)
                words = name.lower().split()
                if not words or all(w in filler for w in words):
                    continue  # "Show", "Tech", "Summarize" at the start of a question
                if words[0] in filler:                       # "Show Apple" -> "Apple"
                    name = " ".join(name.split()[1:])
                if name and name.lower() not in [n.lower() for n in names]:
                    names.append(name)
        q = query.lower()
        from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
        for low, proper in sorted(self.known_names.items(), key=lambda kv: -len(kv[0])):
            # Skip names that are also ordinary question words ("Tech", "WHO" in "who is...")
            if any(n.lower() == low for n in names):
                continue
            if proper.isupper():   # acronyms must match exactly: "WHO" but not "who"
                found = re.search(r"\b" + re.escape(proper) + r"\b", query)
            elif low in filler or low in ENGLISH_STOP_WORDS:
                continue
            else:
                found = re.search(r"\b" + re.escape(low) + r"\b", q)
            if found and not any(low in n.lower() for n in names):
                names.append(proper)
        # keep them in the order they appear in the question
        return sorted(names, key=lambda n: q.find(n.lower()) if n.lower() in q else len(q))

    def extract_query_entities(self, query: str) -> dict:
        """The details in a question.

        Example:
            "Show me positive tech news from this week" ->
            {"category": "Tech", "sentiment": "positive", "timeframe": "week"}
            "Compare Apple and Google coverage" -> {"names": ["Apple", "Google"]}

        Keys (only those found are included):
            category / categories, sentiment / sentiments, timeframe / timeframes
            ("today", "yesterday", "week", "last_week", "month", "last_month", "year",
            "last_year", "recent", "2016-11" for a month, "2016" for a year),
            names (people, organizations, places - spaCy plus known_names),
            topic (leftover subject words, e.g. "climate change").
        """
        text = " " + str(query or "").lower() + " "
        out = {}

        cats = self._all_found(CATEGORY_WORDS, text)
        if cats:
            out["category"] = cats[0]
            if len(cats) > 1:
                out["categories"] = cats
        # "most negative" = sort order (and a filter); "more positive than" = a comparison
        # measure, not a filter
        m = re.search(r"\b(most|least)\s+(positive|negative|upbeat|gloomy)\b", text)
        if m:
            neg = m.group(2) in ("negative", "gloomy")
            out["sort"] = "most_negative" if (neg == (m.group(1) == "most")) else "most_positive"
        compare_measure = re.search(r"\b(more|less)\s+(positive|negative|upbeat|gloomy)\b|"
                                    r"\bhow\s+(?:positive|negative|upbeat|gloomy)\b|"
                                    r"\bhappier\b|\bsadder\b|\bpositive or negative\b", text)
        sents = [] if compare_measure else self._all_found(SENTIMENT_WORDS, text)
        if sents:
            out["sentiment"] = sents[0]
            if len(sents) > 1:
                out["sentiments"] = sents

        frames = []
        for pattern, label in TIMEFRAME_PATTERNS:
            for m in re.finditer(pattern, text):
                frames.append((m.start(), label))
        for m in _MONTH_RE.finditer(text):
            if m.group(1).lower() == "may" and not m.group(2):
                continue  # "may" is usually the verb
            month = MONTHS.index(m.group(1).lower()) + 1
            frames.append((m.start(), f"{m.group(2)}-{month:02d}" if m.group(2) else f"month:{month:02d}"))
        for m in _YEAR_RE.finditer(text):
            if not any(m.group(1) in f for _, f in frames):
                frames.append((m.start(), m.group(1)))
        frames = [f for _, f in sorted(frames)]
        if frames:
            out["timeframe"] = frames[0]
            if len(frames) > 1:
                out["timeframes"] = list(dict.fromkeys(frames))

        names = self._names(str(query or ""))
        if names:
            out["names"] = names

        # Topic: whatever is left once question words, filters and names are removed
        used = set(QUESTION_WORDS) | set(MONTHS)
        for words in list(CATEGORY_WORDS.values()) + list(SENTIMENT_WORDS.values()):
            used.update(words)
        for n in names:
            used.update(n.lower().split())
        tokens = re.findall(r"[a-z][a-z'\-]*", text)
        topic = [t for t in tokens if t not in used and t.rstrip("'s") not in used and len(t) > 2]
        if topic:
            out["topic"] = " ".join(topic)
        return out
