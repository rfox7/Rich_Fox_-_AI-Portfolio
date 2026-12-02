"""Tests for sentiment and the category classifier."""

import pytest

from src.analysis.classifier import AdvancedNewsClassifier
from src.analysis.sentiment_analyzer import SentimentEvolutionTracker


def test_sentiment_labels():
    tracker = SentimentEvolutionTracker()
    assert tracker.analyze_sentiment("A wonderful, joyful victory!")["sentiment_label"] == "positive"
    assert tracker.analyze_sentiment("A terrible, tragic disaster.")["sentiment_label"] == "negative"
    assert tracker.analyze_sentiment("")["sentiment_label"] == "neutral"


@pytest.fixture
def trained_classifier(sample_df, monkeypatch):
    # small sample: relax TF-IDF limits so the vocabulary isn't empty
    monkeypatch.setattr("config.settings.TFIDF_MIN_DF", 1)
    monkeypatch.setattr("config.settings.TFIDF_MAX_DF", 1.0)
    clf = AdvancedNewsClassifier()
    clf.train(sample_df["title"], sample_df["content"], sample_df["category"], run_cv=False)
    return clf


def test_predict_with_confidence_structure(trained_classifier):
    result = trained_classifier.predict_with_confidence(
        "Team wins cup", "The club won the championship final with a late goal.")
    assert result["category"] in ("Sport", "Business")
    assert 0.0 <= result["confidence"] <= 1.0
    assert abs(sum(result["probabilities"].values()) - 1.0) < 0.01
    assert isinstance(result["needs_review"], bool)


def test_explain_prediction_returns_words(trained_classifier):
    words = trained_classifier.explain_prediction(
        "Profits rise", "The company reported record profits and shares rose.")
    assert all(isinstance(w, str) and isinstance(s, float) for w, s in words)


def test_predict_before_training_raises():
    with pytest.raises(RuntimeError):
        AdvancedNewsClassifier().predict_with_confidence("t", "c")


def test_ensemble_is_trained_with_the_other_models(trained_classifier):
    assert "Ensemble (soft voting)" in trained_classifier.results
    assert trained_classifier.best_model_name in trained_classifier.results


def test_multi_label_cutoff(trained_classifier):
    title, content = "Club shares rise", "The football club's shares rose after record profits."
    # cutoff 0 -> every category; cutoff above 1 -> falls back to the single best category
    assert len(trained_classifier.predict_multi_label(title, content, cutoff=0.0)) == 2
    best = trained_classifier.predict_with_confidence(title, content)["category"]
    assert trained_classifier.predict_multi_label(title, content, cutoff=1.01) == [best]


def test_predict_batch_matches_single_predictions(trained_classifier, sample_df):
    rows = sample_df.head(4)
    batch = trained_classifier.predict_batch(rows["title"], rows["content"])
    assert len(batch) == 4
    assert {"predicted_category", "confidence", "needs_review"} <= set(batch.columns)
    for (_, r), (_, b) in zip(rows.iterrows(), batch.iterrows()):
        single = trained_classifier.predict_with_confidence(r["title"], r["content"])
        assert b["predicted_category"] == single["category"]
