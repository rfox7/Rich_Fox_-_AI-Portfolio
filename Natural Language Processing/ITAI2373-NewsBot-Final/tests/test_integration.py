"""End-to-end tests for NewsBot2System."""

import pytest

from src.newsbot_system import NewsBot2System


@pytest.fixture
def bot(sample_df, monkeypatch):
    monkeypatch.setattr("config.settings.TFIDF_MIN_DF", 1)
    monkeypatch.setattr("config.settings.TFIDF_MAX_DF", 1.0)
    system = NewsBot2System(load_ner=False)  # NER needs the spaCy model; tested separately
    system.classifier.train(sample_df["title"], sample_df["content"],
                            sample_df["category"], run_cv=False)
    return system


def test_analyze_article_returns_all_sections(bot):
    result = bot.analyze_article("Bank raises rates", "The bank raised interest rates today.")
    for key in ("classification", "sentiment", "entities", "topics", "summary",
                "language", "insights"):
        assert key in result
    assert result["classification"]["category"] in ("Sport", "Business")
    assert result["insights"]


def test_analyze_article_handles_empty_text(bot):
    result = bot.analyze_article("", "")
    assert result["sentiment"]["sentiment_label"] == "neutral"


def test_query_without_conversation_module(bot):
    assert "isn't built" in bot.process_query("show me tech news")
