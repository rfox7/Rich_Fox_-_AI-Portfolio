"""End-to-end tests for NewsBot2System, the report export and the timing helper.

Big models aren't downloaded: BART is switched off (extractive summaries), the
search engine uses the bag-of-words stand-in from test_language_models, and the
translator is a word-for-word stand-in.
"""

import json

import numpy as np
import pandas as pd
import pytest

from src.newsbot_system import SECTIONS, NewsBot2System
from src.utils.export import export_csv, export_markdown_report, report_to_markdown
from tests.test_language_models import FakeEncoder

SPANISH = {"el": "the", "banco": "bank", "subió": "raised", "las": "the", "tasas": "rates",
           "de": "of", "interés": "interest", "hoy": "today", "en": "in", "madrid": "Madrid"}


def fake_translate_batch(texts, source_language, target_language=None):
    return [" ".join(SPANISH.get(w.strip(".").lower(), w.strip(".")) for w in str(t).split()) + "."
            for t in texts]


def make_bot(sample_df, monkeypatch, load_ner=False):
    monkeypatch.setattr("config.settings.TFIDF_MIN_DF", 1)
    monkeypatch.setattr("config.settings.TFIDF_MAX_DF", 1.0)
    bot = NewsBot2System(load_ner=load_ner, use_transformers=False, n_topics=2)
    bot.search_engine.model = FakeEncoder()
    bot.translator.translate_batch = fake_translate_batch
    bot.train_classifier(sample_df, run_cv=False)
    return bot


@pytest.fixture
def bot(sample_df, monkeypatch):
    return make_bot(sample_df, monkeypatch)


@pytest.fixture
def news(sample_df):
    df = sample_df.head(12).copy()
    df["date"] = pd.date_range("2016-01-01", periods=12, freq="5D")
    df["source"] = ["a.com", "b.com", "c.com"] * 4
    return df


def test_every_slot_is_filled(bot):
    table = bot.components()
    missing = table[table["class"].isna()]["slot"].tolist()
    assert missing == ["entity_mapper"]                 # load_ner=False in these tests
    status = dict(zip(table["slot"], table["status"]))
    assert status["summarizer"] == "extractive only"
    assert status["search_engine"] == "needs index_articles()"
    assert status["topic_modeler"] == "ready"


def test_analyze_article_fills_every_section(bot, news):
    bot.index_articles(news, build_graph=False)
    r = bot.analyze_article("Bank raises rates", "The bank raised interest rates today as inflation rose. "
                            "Investors sold shares after the news.")
    for key in SECTIONS:
        assert key in r
    assert r["classification"]["category"] in ("Sport", "Business")
    assert r["sentiment"]["sentiment_label"] in ("positive", "negative", "neutral")
    assert r["topics"] and r["topics"][0]["name"]
    assert r["summary"] and r["summary_method"] == "extractive"
    assert r["headline"]
    assert r["similar_articles"] and "title" in r["similar_articles"][0]
    assert r["translation"] is None and r["cultural_context"] is None      # English article
    assert r["emotions"] is None                                           # transformers off
    assert r["errors"] == {} and set(r["timings"]) >= {"classification", "sentiment", "summary"}
    assert any(i.startswith("Category") or i.startswith("Category unclear") for i in r["insights"])


def test_foreign_article_is_translated_first(bot):
    r = bot.analyze_article("El banco subió las tasas", "El banco subió las tasas de interés hoy en Madrid.",
                            language="es")
    assert r["translation"]["text"].startswith("the bank raised the rates")
    assert r["cultural_context"] is not None
    assert "es" in r["insights"][0]


def test_one_failing_step_does_not_stop_the_rest(bot):
    def broken(*a, **k):
        raise ValueError("boom")
    bot.sentiment.analyze_article_sentiment = broken
    r = bot.analyze_article("Bank raises rates", "The bank raised interest rates today.")
    assert r["sentiment"] is None and "sentiment" in r["errors"]
    assert r["classification"] is not None and r["summary"]
    assert any("failed" in i for i in r["insights"])


def test_empty_article(bot):
    r = bot.analyze_article("", "")
    assert r["sentiment"]["sentiment_label"] == "neutral"


def test_batch_analysis_keeps_going(bot, news, monkeypatch):
    real = bot.classifier.predict_with_confidence

    def sometimes_broken(title, content):
        if "striker" in content:
            raise RuntimeError("bad article")
        return real(title, content)
    monkeypatch.setattr(bot.classifier, "predict_with_confidence", sometimes_broken)
    records = bot.batch_analysis(news, show_progress=False)
    assert len(records) == len(news)
    table = NewsBot2System.results_table(records)
    assert table["error"].notna().sum() == 1                       # only the striker article
    ok = table[table["error"].isna()]
    assert ok["category"].notna().all() and ok["summary"].str.len().gt(0).all()
    assert table["original_category"].notna().all() and table["date"].notna().all()


def test_batch_translates_each_language_once(bot):
    calls = []

    def counting(texts, lang, target_language=None):
        calls.append((lang, len(texts)))
        return fake_translate_batch(texts, lang)
    bot.translator.translate_batch = counting
    df = pd.DataFrame({"title": ["El banco", "Bank news", "El banco subió"],
                       "content": ["El banco subió las tasas hoy.", "The bank raised rates.",
                                   "El banco subió las tasas de interés."],
                       "language": ["es", "en", "es"]})
    records = bot.batch_analysis(df, show_progress=False)
    assert calls == [("es", 4)]                                    # 2 titles + 2 texts, one batch
    assert records[0]["translation"]["text"].startswith("the bank raised")
    assert records[1]["translation"] is None


def test_insights_report_and_exports(bot, news, tmp_path, monkeypatch):
    monkeypatch.setattr("config.settings.RESULTS_DIR", tmp_path)
    bot.index_articles(news, build_graph=False)
    records = bot.batch_analysis(news.head(4), show_progress=False)
    report = bot.generate_insights_report(news, records, name="test_report")
    assert report["overview"]["articles"] == 12 and report["overview"]["websites"] == 3
    assert set(report["categories"]) == {"Sport", "Business"}
    assert "average_tone" in report["sentiment"] and report["topics"]
    assert report["batch"]["articles"] == 4 and report["batch"]["failed"] == 0
    # whole-batch time (incl. batched steps) is at least the per-article steps alone
    assert report["batch"]["seconds_per_article"] >= report["batch"]["per_article_steps_seconds"]
    assert report["insights"]
    md = (tmp_path / "test_report.md").read_text(encoding="utf-8")
    for heading in ("# NewsBot 2.0 insights report", "## Overview", "## Key insights", "## Categories",
                    "## Sentiment", "## Topics", "## Analyzed batch", "## Charts"):
        assert heading in md
    assert "![categories](test_report_categories.png)" in md
    assert (tmp_path / "test_report_categories.png").exists()
    saved = json.loads(open(report["saved_to"]["json"], encoding="utf-8").read())
    assert saved["overview"]["articles"] == 12
    assert pd.read_csv(report["saved_to"]["batch_csv"]).shape[0] == 4


def test_markdown_writes_unknown_sections_too(tmp_path):
    md = report_to_markdown({"title": "T", "insights": ["one", "two"],
                             "extra_table": [{"a": 1, "b": "x|y"}], "note": "hello", "comment": "plain text",
                             "numbers": {"n": np.int64(3), "share": 0.25}})
    assert "- one" in md and "| a | b |" in md and "x\\|y" in md
    assert "> hello" in md and "## Comment" in md and "plain text" in md and "| n | 3 |" in md
    path = export_markdown_report({"title": "T"}, "r", folder=tmp_path)
    assert path.endswith("r.md")
    assert export_csv([{"a": 1}], "t", folder=tmp_path).endswith("t.csv")


def test_conversation_through_the_system(bot, news):
    assert "index_articles" in bot.process_query("show me sport news")
    bot.index_articles(news, build_graph=False)
    answer = bot.process_query("show me sport news")
    assert isinstance(answer, str) and answer


def test_benchmark_table(bot, news):
    times = bot.benchmark(news, n=6, steps=("classification", "summary", "search"))
    assert list(times["step"]) == ["classification", "search: encode articles", "search: answer queries"]
    assert (times["seconds"] >= 0).all() and (times["articles"] == 6).all()   # BART off -> no summary row


def test_knowledge_graph_and_entities_with_spacy(sample_df, news, monkeypatch):
    pytest.importorskip("spacy")
    bot = make_bot(sample_df, monkeypatch, load_ner=True)
    if bot.entity_mapper is None:
        pytest.skip("spaCy model not installed")
    news = news.copy()
    news.loc[0, "content"] = "Apple CEO Tim Cook met Donald Trump in Washington. Trump praised Apple."
    bot.index_articles(news)
    assert bot.graph is not None and bot.graph.number_of_nodes() > 0
    r = bot.analyze_article("Apple and Microsoft", "Microsoft acquired LinkedIn. Satya Nadella said "
                            "Microsoft will keep LinkedIn independent.")
    assert any(e["text"] == "Microsoft" for e in r["entities"])
    assert r["relationships"] and r["relationships"][0]["source"] == "Microsoft"


def test_empty_category_column_is_predicted(bot, news, tmp_path, monkeypatch):
    monkeypatch.setattr("config.settings.RESULTS_DIR", tmp_path)
    df = news.assign(category=None)                  # like CC-News
    indexed = bot.index_articles(df, build_graph=False)
    assert indexed["predicted_category"].notna().all()
    report = bot.generate_insights_report(df=indexed, save=False)
    assert set(report["categories"]) <= {"Sport", "Business"} and "predicted" in report["note"]


def test_slow_steps_are_timed_on_fewer_articles_and_scaled(bot, news):
    import time as _time
    summ = bot.summarizer
    summ.use_transformer, summ.model = True, object()          # pretend BART is loaded

    def slow(texts, summary_type="balanced", batch_size=8):
        _time.sleep(0.02 * len(texts))
        return ["s"] * len(texts)
    summ.summarize_many = slow
    more = pd.concat([news] * 5, ignore_index=True)              # 60 articles
    t = bot.benchmark(more, n=60, steps=("summary",), max_seconds_per_step=0.3)
    row = t.iloc[0]
    assert row["step"] == "summary" and row["scaled_from"] < 60
    assert 0.9 < row["seconds"] < 2.5                           # ~0.02 s x 60, scaled up
