"""
Sentiment analysis - VADER from the midterm, plus new tracking over time.

Course module: 6 (sentiment). Guidance notebook class: SentimentEvolutionTracker.
"""

import pandas as pd
from nltk.sentiment import SentimentIntensityAnalyzer

from config import settings
from src.data_processing.text_preprocessor import download_nltk_data
from src.utils.logger import get_logger

logger = get_logger(__name__)


class SentimentEvolutionTracker:
    """Scores the tone of articles and tracks how tone changes over time."""

    def __init__(self):
        download_nltk_data()
        self.sia = SentimentIntensityAnalyzer()

    # ------------------------------------------------------------------
    # Midterm: analyze_sentiment
    # ------------------------------------------------------------------
    def analyze_sentiment(self, text) -> dict:
        """VADER scores plus a positive/negative/neutral label.

        Returns:
            dict with compound (-1..1), pos, neu, neg and sentiment_label.
        """
        if text is None or (isinstance(text, float) and text != text) or not str(text).strip():
            return {"compound": 0.0, "pos": 0.0, "neu": 1.0, "neg": 0.0,
                    "sentiment_label": "neutral"}
        scores = self.sia.polarity_scores(str(text))
        if scores["compound"] >= settings.SENTIMENT_POSITIVE_THRESHOLD:
            scores["sentiment_label"] = "positive"
        elif scores["compound"] <= settings.SENTIMENT_NEGATIVE_THRESHOLD:
            scores["sentiment_label"] = "negative"
        else:
            scores["sentiment_label"] = "neutral"
        return scores

    def analyze_many(self, texts) -> pd.DataFrame:
        """Score a list of texts; one row per text."""
        return pd.DataFrame([self.analyze_sentiment(t) for t in texts])

    # ------------------------------------------------------------------
    # NEW for the final project
    # ------------------------------------------------------------------
    def analyze_emotions(self, text) -> dict:
        """TODO: Emotion categories (joy, anger, fear, sadness, surprise).

        Options: a Hugging Face emotion model such as
        'j-hartmann/emotion-english-distilroberta-base', or the NRC emotion lexicon.
        """
        raise NotImplementedError("TODO: emotion analysis")

    def analyze_article_sentiment(self, text) -> dict:
        """Tone of a whole article: the average VADER score of its sentences.

        Scoring a long article as one block makes VADER pile up toward -1 or +1
        (on BBC, 73% of articles score beyond +/-0.9), which hides real
        differences. Averaging sentence scores gives a realistic spread.

        Returns:
            dict with compound (average sentence score, -1..1), n_sentences and
            sentiment_label (positive / negative / neutral, same cutoffs as above).
        """
        from nltk.tokenize import sent_tokenize

        if text is None or (isinstance(text, float) and text != text) or not str(text).strip():
            return {"compound": 0.0, "n_sentences": 0, "sentiment_label": "neutral"}
        sentences = [s for s in sent_tokenize(str(text)) if len(s.split()) >= 3]
        if not sentences:
            sentences = [str(text)]
        compound = sum(self.sia.polarity_scores(s)["compound"] for s in sentences) / len(sentences)
        if compound >= settings.SENTIMENT_POSITIVE_THRESHOLD:
            label = "positive"
        elif compound <= settings.SENTIMENT_NEGATIVE_THRESHOLD:
            label = "negative"
        else:
            label = "neutral"
        return {"compound": round(compound, 4), "n_sentences": len(sentences),
                "sentiment_label": label}

    def score_articles(self, df: pd.DataFrame, title_col: str = "title",
                       content_col: str = "content") -> pd.DataFrame:
        """Copy of ``df`` with compound and sentiment_label columns added (title + content)."""
        texts = (df[title_col].fillna("").astype(str) + ". "
                 + df[content_col].fillna("").astype(str))
        scores = pd.DataFrame([self.analyze_article_sentiment(t) for t in texts], index=df.index)
        return df.assign(compound=scores["compound"], sentiment_label=scores["sentiment_label"])

    def track_sentiment_over_time(self, df: pd.DataFrame, date_col: str = "date",
                                  freq: str = "M", group_col: str = None,
                                  min_articles: int = 5) -> pd.DataFrame:
        """Average tone per day, week or month, optionally split by a column.

        Articles are scored with :meth:`analyze_article_sentiment` unless ``df``
        already has a ``compound`` column (e.g. from :meth:`score_articles`).

        VADER only understands English, so only score English text. Rows in other
        languages are scored anyway but a warning is logged; translate them first
        (src/multilingual/translator.py) for meaningful results.

        Args:
            df: Articles with a date column (CC-News has one; BBC does not).
            date_col: Name of the date column.
            freq: "D" (day), "W" (week) or "M" (month).
            group_col: Optional column to split by, e.g. "predicted_category" or "language".
            min_articles: Drop periods/groups with fewer articles than this (too noisy).

        Returns:
            DataFrame with period, [group_col], n_articles, avg_compound,
            pct_positive and pct_negative (percent of articles), sorted by period.
        """
        if freq not in ("D", "W", "M"):
            raise ValueError("freq must be 'D', 'W' or 'M'")
        if date_col not in df.columns:
            raise ValueError(f"No '{date_col}' column - sentiment over time needs dated articles.")
        if "language" in df.columns and (df["language"] != "en").any():
            logger.warning("Some rows are not English (%s); VADER scores for them are not "
                           "reliable. Translate them first.",
                           ", ".join(sorted(set(df["language"]) - {"en"})))

        data = df.copy()
        data[date_col] = pd.to_datetime(data[date_col], errors="coerce")
        data = data.dropna(subset=[date_col])
        if "compound" not in data.columns:
            data = self.score_articles(data)
        elif "sentiment_label" not in data.columns:
            data["sentiment_label"] = pd.cut(
                data["compound"], [-1.01, settings.SENTIMENT_NEGATIVE_THRESHOLD,
                                   settings.SENTIMENT_POSITIVE_THRESHOLD - 1e-9, 1.01],
                labels=["negative", "neutral", "positive"]).astype(str)

        data["period"] = data[date_col].dt.to_period(freq).dt.start_time
        keys = ["period"] + ([group_col] if group_col else [])
        timeline = data.groupby(keys).agg(
            n_articles=("compound", "size"),
            avg_compound=("compound", "mean"),
            pct_positive=("sentiment_label", lambda s: (s == "positive").mean() * 100),
            pct_negative=("sentiment_label", lambda s: (s == "negative").mean() * 100),
        ).reset_index()
        timeline = timeline[timeline["n_articles"] >= min_articles]
        return timeline.round({"avg_compound": 4, "pct_positive": 1, "pct_negative": 1}) \
                       .sort_values(keys).reset_index(drop=True)

    def detect_sentiment_anomalies(self, timeline: pd.DataFrame, z_threshold: float = 2.0):
        """TODO: Flag periods where sentiment jumps far from normal (z-score > threshold)."""
        raise NotImplementedError("TODO: sentiment anomaly detection")
