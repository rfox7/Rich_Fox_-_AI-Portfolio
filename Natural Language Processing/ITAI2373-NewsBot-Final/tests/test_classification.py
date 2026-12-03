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


def test_article_sentiment_uses_sentence_average():
    tracker = SentimentEvolutionTracker()
    text = "The team won a wonderful victory. Fans were thrilled. The weather was cloudy."
    result = tracker.analyze_article_sentiment(text)
    assert result["n_sentences"] == 3
    assert -1 < result["compound"] < 1 and result["sentiment_label"] == "positive"
    assert tracker.analyze_article_sentiment("")["sentiment_label"] == "neutral"


def test_track_sentiment_over_time_groups_by_month_and_category():
    import pandas as pd
    good, bad = "A wonderful, joyful win for everyone.", "A terrible, tragic loss for everyone."
    df = pd.DataFrame({
        "title": ["t"] * 8,
        "content": [good] * 3 + [bad] * 3 + [good, bad],
        "date": ["2016-01-05"] * 3 + ["2016-02-10"] * 3 + ["2016-01-20", "2016-02-20"],
        "category": ["A"] * 8,
    })
    tracker = SentimentEvolutionTracker()
    monthly = tracker.track_sentiment_over_time(df, freq="M", min_articles=1)
    assert len(monthly) == 2
    jan, feb = monthly["avg_compound"]
    assert jan > 0 > feb                       # January positive, February negative
    assert monthly["n_articles"].tolist() == [4, 4]
    by_cat = tracker.track_sentiment_over_time(df, freq="M", group_col="category", min_articles=1)
    assert "category" in by_cat.columns
    # periods with too few articles are dropped
    assert tracker.track_sentiment_over_time(df, freq="M", min_articles=5).empty


class _FakeEmotionModel:
    """Stands in for the Hugging Face pipeline so tests don't download the model."""
    LABELS = ["anger", "disgust", "fear", "joy", "neutral", "sadness", "surprise"]

    def __call__(self, sentences, batch_size=32):
        out = []
        for s in sentences:
            top = "joy" if "win" in s else "fear" if "attack" in s else "neutral"
            out.append([{"label": lab, "score": 0.7 if lab == top else 0.05}
                        for lab in self.LABELS])
        return out


def test_analyze_emotions_averages_sentences():
    tracker = SentimentEvolutionTracker()
    tracker._emotion_pipe = _FakeEmotionModel()
    result = tracker.analyze_emotions("A big win today. Fans cheer the win. The match ended.")
    assert set(_FakeEmotionModel.LABELS) <= set(result)
    assert result["dominant_emotion"] == "joy"          # 2 of 3 sentences are joy
    assert result["dominant_non_neutral"] == "joy"
    assert tracker.analyze_emotions("")["dominant_emotion"] == "neutral"


def test_score_emotions_adds_columns_per_article():
    import pandas as pd
    tracker = SentimentEvolutionTracker()
    tracker._emotion_pipe = _FakeEmotionModel()
    df = pd.DataFrame({"title": ["Team win", "Night attack"],
                       "content": ["They win again. Fans win too.", "An attack happened. Police said little."]},
                      index=[10, 20])
    out = tracker.score_emotions(df)
    assert list(out.index) == [10, 20]                   # original rows kept, in order
    assert out.loc[10, "dominant_emotion"] == "joy"
    assert out.loc[20, "dominant_non_neutral"] == "fear"
    assert out[_FakeEmotionModel.LABELS].notna().all().all()


def test_detect_sentiment_anomalies_flags_the_outlier():
    import pandas as pd
    tracker = SentimentEvolutionTracker()
    timeline = pd.DataFrame({
        "period": pd.date_range("2016-01-04", periods=10, freq="W-MON"),
        "avg_compound": [0.10, 0.11, 0.09, 0.10, 0.12, 0.10, -0.40, 0.11, 0.09, 0.10],
        "n_articles": [30] * 10,
    })
    out = tracker.detect_sentiment_anomalies(timeline)
    assert out["anomaly"].sum() == 1
    flagged = out[out["anomaly"]].iloc[0]
    assert flagged["avg_compound"] == -0.40 and flagged["direction"] == "more negative"
    assert out.loc[0, "direction"] == ""


def test_anomaly_headlines_returns_that_periods_articles():
    import pandas as pd
    tracker = SentimentEvolutionTracker()
    df = pd.DataFrame({
        "title": ["calm", "awful", "great", "other week"],
        "compound": [0.0, -0.8, 0.7, -0.9],
        "date": ["2016-01-05", "2016-01-06", "2016-01-07", "2016-01-20"],
    })
    week = pd.Timestamp("2016-01-04")                    # Monday of that week
    heads = tracker.anomaly_headlines(df, week, freq="W", n=1)
    assert list(heads["title"]) == ["awful", "great"]    # other week's article left out
