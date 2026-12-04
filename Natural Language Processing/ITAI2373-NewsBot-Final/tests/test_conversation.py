"""Tests for Module D - intents, question details, follow-ups, multi-part questions, replies.

Uses a small built-in article set (no downloads). spaCy is used for names when it's
installed; the tests that need it are skipped otherwise.
"""

import networkx as nx
import pandas as pd
import pytest

from src.conversation.intent_classifier import IntentClassifier
from src.conversation.intent_examples import TEST_EXAMPLES, TRAIN_EXAMPLES
from src.conversation.query_processor import ConversationContext, QueryProcessor
from src.conversation.response_generator import ResponseGenerator, describe
from src.utils.evaluation import intent_accuracy

try:
    import spacy
    spacy.load("en_core_web_sm")
    HAS_SPACY = True
except Exception:  # noqa: BLE001
    HAS_SPACY = False
needs_spacy = pytest.mark.skipif(not HAS_SPACY, reason="spaCy en_core_web_sm not installed")

END = pd.Timestamp("2016-12-31")
ROWS = [
    # (category, days before END, tone, title)
    ("Tech", 1, 0.5, "Apple launches a phone"),
    ("Tech", 3, 0.3, "Google opens a lab"),
    ("Tech", 4, -0.5, "Hackers hit Apple store"),
    ("Tech", 40, 0.4, "Microsoft profits jump"),
    ("Tech", 45, -0.3, "Google fined in Europe"),
    ("Business", 2, 0.2, "Shares rise on growth"),
    ("Business", 38, -0.6, "Oil prices crash"),
    ("Politics", 5, -0.4, "Donald Trump attacks Hillary Clinton"),
    ("Politics", 35, -0.2, "Election campaign turns bitter"),
    ("Sport", 2, 0.6, "Team wins the cup"),
]


@pytest.fixture(scope="module")
def clf():
    return IntentClassifier(nlp=False).train()


@pytest.fixture
def articles():
    return pd.DataFrame([{
        "title": t, "content": f"{t}. More text about {t.lower()}.", "predicted_category": c,
        "date": END - pd.Timedelta(days=d), "source": "example.com", "compound": tone,
    } for c, d, tone, t in ROWS])


@pytest.fixture
def qp(articles, clf):
    graph = nx.Graph()
    graph.add_node("Donald Trump", label="PERSON", articles=3)
    graph.add_node("Hillary Clinton", label="PERSON", articles=2)
    graph.add_edge("Donald Trump", "Hillary Clinton", weight=2, relations=["attack"], article_ids=[])
    return QueryProcessor(articles=articles, intent_classifier=clf, graph=graph)


# ---------------------------------------------------------------------------
# Intents
# ---------------------------------------------------------------------------
def test_example_sets():
    from collections import Counter
    assert set(Counter(i for _, i in TRAIN_EXAMPLES).values()) == {20}
    assert not set(TRAIN_EXAMPLES) & set(TEST_EXAMPLES)       # test questions never trained on


def test_classify_intent(clf):
    assert clf.classify_intent("Show me positive tech news from this week")["intent"] == "search"
    assert clf.classify_intent("summarize the business news")["intent"] == "summarize"
    assert clf.classify_intent("compare tech and sport")["intent"] == "compare"
    assert clf.classify_intent("who is Tim Cook")["intent"] == "explain"
    assert clf.classify_intent("what can you do")["intent"] == "help"
    result = clf.classify_intent("what is the tone of politics news")
    assert result["intent"] == "analyze" and 0 < result["confidence"] <= 1
    assert isinstance(result["intent"], str)
    assert clf.classify_intent("")["intent"] == "help"


def test_intent_accuracy_on_unseen_questions(clf):
    acc, details = intent_accuracy(TEST_EXAMPLES, clf, return_details=True)
    assert acc >= 0.8
    assert len(details) == len(TEST_EXAMPLES) and {"expected", "predicted", "correct"} <= set(details)
    assert intent_accuracy([("help", "help")], clf) == 1.0


def test_keyword_fallback(clf):
    assert clf.keyword_intent("please summarise this") == "summarize"
    assert clf.keyword_intent("zzz") is None


# ---------------------------------------------------------------------------
# Details in the question
# ---------------------------------------------------------------------------
def test_extract_example_from_brief(clf):
    assert clf.extract_query_entities("Show me positive tech news from this week") == \
        {"sentiment": "positive", "category": "Tech", "timeframe": "week"}


def test_extract_timeframes_and_topic(clf):
    e = clf.extract_query_entities("find articles about climate change in November 2016")
    assert e["timeframe"] == "2016-11" and e["topic"] == "climate change"
    e = clf.extract_query_entities("compare this month with last month")
    assert e["timeframes"] == ["month", "last_month"]
    assert clf.extract_query_entities("what happened last week")["timeframe"] == "last_week"
    assert clf.extract_query_entities("the latest news")["timeframe"] == "recent"


def test_comparison_words_are_not_filters(clf):
    e = clf.extract_query_entities("Is business more positive than tech?")
    assert e["categories"] == ["Business", "Tech"] and "sentiment" not in e
    assert "sentiment" not in clf.extract_query_entities("how negative is politics coverage")
    e = clf.extract_query_entities("find the most negative politics stories")
    assert e["sort"] == "most_negative"


def test_known_names_match_lowercase():
    c = IntentClassifier(nlp=False, known_names=["Apple", "Google", "US", "Tech", "WHO"])
    assert c.extract_query_entities("compare apple and google")["names"] == ["Apple", "Google"]
    assert "names" not in c.extract_query_entities("tell us about it")   # 2-letter names skipped
    # names that are also question words (seen in the first notebook 06 run)
    assert "names" not in c.extract_query_entities("show me positive tech news")
    assert c.extract_query_entities("who is connected to apple")["names"] == ["Apple"]
    assert c.extract_query_entities("news about the WHO")["names"] == ["WHO"]


@needs_spacy
def test_spacy_names(clf):
    c = IntentClassifier()
    e = c.extract_query_entities("Compare Apple and Google coverage")
    assert e["names"] == ["Apple", "Google"]
    assert "names" not in c.extract_query_entities("Show me Tech news")    # not a name


# ---------------------------------------------------------------------------
# Processing, follow-ups, multi-part
# ---------------------------------------------------------------------------
def test_nothing_after_today(articles, clf):
    future = pd.concat([articles, pd.DataFrame([{
        "title": "Car show press release", "content": "Tech cars.", "predicted_category": "Tech",
        "date": END + pd.Timedelta(days=60), "source": "x.com", "compound": 0.9}])])
    bot = QueryProcessor(articles=future, intent_classifier=clf, reference_date=END)
    bot.process_query("show me tech news")
    r = bot.last_results[0]["results"]
    assert r["count"] == 5 and all(a["date"] <= "2016-12-31" for a in r["articles"])


def test_split_multi_part(qp):
    assert qp.split_multi_part("Summarize tech news and compare it with business") == \
        ["Summarize tech news", "compare it with business"]
    assert qp.split_multi_part("Compare Apple and Google") == ["Compare Apple and Google"]
    assert qp.split_multi_part("show tech news; then summarize politics") == \
        ["show tech news", "summarize politics"]


def test_search_with_filters(qp):
    reply = qp.process_query("Show me positive tech news from this week")
    r = qp.last_results[0]["results"]
    assert r["count"] == 2                                  # Apple phone + Google lab (Dec 25-31)
    assert r["articles"][0]["title"] == "Apple launches a phone"   # most positive first
    assert reply.startswith("I found 2 positive Tech articles this week")


def test_follow_up_keeps_details(qp):
    qp.process_query("Show me positive tech news from this week")
    reply = qp.process_query("What about last month?")
    turn = qp.last_results[0]
    assert turn["follow_up"] and turn["intent"] == "search"
    assert turn["entities"] == {"category": "Tech", "sentiment": "positive", "timeframe": "last_month"}
    assert turn["results"]["count"] == 1 and "Microsoft" in reply   # November 2016
    qp.process_query("Only the negative ones")
    assert qp.last_results[0]["results"]["articles"][0]["title"] == "Google fined in Europe"


def test_follow_up_can_change_intent(qp):
    qp.process_query("Show me tech news")
    qp.process_query("now summarize them")
    turn = qp.last_results[0]
    assert turn["intent"] == "summarize" and turn["entities"]["category"] == "Tech"
    assert turn["results"]["summary"]


def test_multi_part_question(qp):
    reply = qp.process_query("Summarize tech news and compare it with business")
    assert [t["intent"] for t in qp.last_results] == ["summarize", "compare"]
    sides = qp.last_results[1]["results"]["sides"]
    assert [s["label"] for s in sides] == ["Tech", "Business"]
    assert reply.startswith("(1) Summarize tech news") and "(2) compare it with business" in reply


def test_analyze_and_compare(qp):
    qp.process_query("how has the tone of tech news changed")
    r = qp.last_results[0]["results"]
    assert r["count"] == 5 and r["most_negative"]["title"] == "Hackers hit Apple store"
    qp.process_query("compare this month with last month")
    sides = qp.last_results[0]["results"]["sides"]
    assert sides[0]["count"] == 6 and sides[1]["count"] == 4
    assert "December 2016" in sides[0]["label"]


def test_explain_uses_graph(qp):
    reply = qp.process_query("who is Donald Trump")
    r = qp.last_results[0]["results"]
    assert r["count"] == 1 and r["often_with"][0]["name"] == "Hillary Clinton"
    assert "Often mentioned with: Hillary Clinton" in reply


def test_nothing_found_is_helpful(qp):
    reply = qp.process_query("show me positive politics news from this week")
    assert reply.startswith("I couldn't find any") and "Try" in reply
    reply = qp.process_query("find articles about volcanoes")
    assert "couldn't find" in reply


def test_help_and_errors(qp, monkeypatch):
    assert "I can help" in qp.process_query("help")
    monkeypatch.setattr(qp, "_search", lambda e: 1 / 0)
    assert qp.process_query("show me tech news").startswith("Sorry, something went wrong")


def test_no_articles_loaded(clf):
    reply = QueryProcessor(intent_classifier=clf).process_query("show me tech news")
    assert "Sorry" in reply


def test_context_reset():
    ctx = ConversationContext(max_turns=2)
    for i in range(3):
        ctx.add_turn(f"q{i}", "search", {"category": "Tech"}, {})
    assert len(ctx.history) == 2 and ctx.last_intent == "search"
    ctx.reset()
    assert ctx.history == [] and ctx.last_entities == {}


def test_describe():
    e = {"sentiment": "negative", "category": "Tech", "names": ["Apple"], "timeframe": "week"}
    assert describe(e) == "negative Tech articles mentioning Apple this week"
    assert ResponseGenerator().generate_response({"action": "compare", "sides": []}, "compare", {}) \
        .startswith("To compare")
