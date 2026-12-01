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

    def track_sentiment_over_time(self, df: pd.DataFrame, date_col: str = "date",
                                  freq: str = "W", group_col: str = None) -> pd.DataFrame:
        """TODO: Average sentiment per day/week/month (optionally per category or topic).

        Hint: add a 'compound' column with analyze_many, convert date_col with
        pd.to_datetime, then df.groupby([pd.Grouper(key=date_col, freq=freq), group_col]).
        Needs a dataset WITH dates - BBC does not have them.
        """
        raise NotImplementedError("TODO: sentiment over time")

    def detect_sentiment_anomalies(self, timeline: pd.DataFrame, z_threshold: float = 2.0):
        """TODO: Flag periods where sentiment jumps far from normal (z-score > threshold)."""
        raise NotImplementedError("TODO: sentiment anomaly detection")
