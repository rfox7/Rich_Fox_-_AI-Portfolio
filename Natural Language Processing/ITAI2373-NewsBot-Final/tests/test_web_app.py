"""Tests for saving/loading NewsBot and the local web app's handlers (no browser needed)."""

import json

import pandas as pd
import pytest

from app import web
from src.newsbot_system import NewsBot2System
from tests.test_integration import fake_translate_batch, make_bot
from tests.test_language_models import FakeEncoder


@pytest.fixture
def saved(sample_df, monkeypatch, tmp_path):
    bot = make_bot(sample_df, monkeypatch)
    news = sample_df.assign(date=pd.date_range("2016-11-01", periods=len(sample_df), freq="2D"),
                            source="site.com").drop(columns=["category"])
    bot.index_articles(news, build_graph=False, reference_date="2016-12-31")
    folder = bot.save(tmp_path / "bundle")
    return bot, folder


def load(folder, monkeypatch):
    # the reloaded bot must not encode anything again - a stand-in model that would fail
    monkeypatch.setattr("src.language_models.embeddings.SemanticSearchEngine._load_model",
                        lambda self: (setattr(self, "model", self.model or FakeEncoder()), self.model)[1])
    bot = NewsBot2System.load(folder, load_ner=False, use_transformers=False)
    bot.translator.translate_batch = fake_translate_batch
    return bot


def test_save_writes_every_part(saved):
    _, folder = saved
    names = {p.name for p in folder.iterdir()}
    assert {"classifier.joblib", "topic_model.joblib", "articles.pkl", "embeddings.npy",
            "info.json"} <= names
    info = json.loads((folder / "info.json").read_text())
    assert info["articles"] > 0 and info["reference_date"] == "2016-12-31" and info["topics"]


def test_load_gives_the_same_answers(saved, monkeypatch):
    bot, folder = saved
    again = load(folder, monkeypatch)
    text = ("Bank raises rates", "The bank raised interest rates today as inflation rose.")
    assert again.analyze_article(*text)["classification"]["category"] == \
        bot.analyze_article(*text)["classification"]["category"]
    assert len(again.articles) == len(bot.articles)
    assert (again.search_engine.doc_embeddings == bot.search_engine.doc_embeddings).all()
    assert str(again.query_processor.reference_date.date()) == "2016-12-31"
    assert again.components().set_index("slot").loc["query_processor", "status"] == "ready"


def test_load_needs_a_saved_bot(tmp_path):
    with pytest.raises(FileNotFoundError):
        NewsBot2System.load(tmp_path / "nothing")


def test_analyze_handler(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    overview, probs, summary, names, details, insights, translation = web.analyze(
        bot, *web.EXAMPLE_ARTICLES[1])
    assert "**Category:**" in overview and "**Tone:**" in overview
    assert abs(sum(probs.values()) - 1) < 0.01
    assert "key sentences" in summary                     # AI summary unticked -> extractive
    assert names["text"].startswith("Bank of England") and translation == ""
    assert insights.startswith("- ")
    empty = web.analyze(bot, "", "")
    assert "Paste an article" in empty[0]


def test_ai_summary_switch_is_respected(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    bot.summarizer.model = object()                       # pretend BART is loaded
    calls = []
    monkeypatch.setattr(bot.summarizer, "_generate", lambda *a, **k: calls.append(1) or ["AI text."])
    web.analyze(bot, "T", "The bank raised rates today. Inflation rose.", ai_summary=False)
    assert calls == []                                     # unticked: BART not used even if loaded
    web.analyze(bot, "T", "The bank raised rates today. Inflation rose.", ai_summary=True)
    assert calls                                           # ticked: BART used
    assert bot.summarizer.use_transformer is True


def test_foreign_article_shows_translation(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    out = web.analyze(bot, "El banco subió las tasas", "El banco subió las tasas de interés hoy en Madrid. "
                      "El banco subió las tasas de interés hoy.")
    assert "Spanish" in out[0] and "translation" in out[0]
    assert out[6].startswith("the bank raised")
    assert "Madrid" in out[4]                              # cultural context


def test_chat_handler_and_reset(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    history, box = web.chat(bot, "show me sport news", [])
    assert box == "" and [m["role"] for m in history] == ["user", "assistant"]
    history, _ = web.chat(bot, "what about business?", history)
    assert len(history) == 4 and "Business" in history[-1]["content"]
    assert web.chat(bot, "   ", history)[0] == history
    assert web.new_conversation(bot) == ([], "")
    assert not bot.query_processor.context.history


def test_page_builds(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    page = web.build_ui(bot)
    assert type(page).__name__ == "Blocks"
    assert "News collection" in web.about_md(bot)


def test_explore_tab(saved, monkeypatch):
    bot = load(saved[1], monkeypatch)
    table = web.story_groups(bot, 3)
    assert table["articles"].sum() == len(bot.articles) and len(table) == 3
    assert {"described by", "example headlines", "main subject"} <= set(table.columns)
    md = web.coverage_gaps(bot, "bank rates")
    assert md.startswith('**"bank rates"**') and "- " in md
    assert "Type a topic" in web.coverage_gaps(bot, "  ")
