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
    # ------------------------------------------------------------------
    # Emotions (Hugging Face model, English only)
    # ------------------------------------------------------------------
    def _emotion_model(self):
        """Load the emotion model once (first use downloads ~330 MB)."""
        if getattr(self, "_emotion_pipe", None) is None:
            import torch
            from transformers import pipeline

            wanted = getattr(self, "device", None)   # "cpu" / "cuda"; None = GPU if there is one
            device = (0 if torch.cuda.is_available() else -1) if wanted is None else (-1 if wanted == "cpu" else 0)
            logger.info("Loading emotion model %s on %s", settings.EMOTION_MODEL,
                        "GPU" if device == 0 else "CPU")
            self._emotion_pipe = pipeline("text-classification", model=settings.EMOTION_MODEL,
                                          top_k=None, truncation=True, device=device)
        return self._emotion_pipe

    @staticmethod
    def _article_sentences(text, max_sentences):
        """The first ``max_sentences`` sentences (3+ words) of an article."""
        from nltk.tokenize import sent_tokenize

        if text is None or (isinstance(text, float) and text != text) or not str(text).strip():
            return []
        sentences = [s for s in sent_tokenize(str(text)) if len(s.split()) >= 3]
        return (sentences or [str(text)])[:max_sentences]

    def _score_sentences(self, sentences, batch_size=32):
        """Run the model on a list of sentences -> list of {emotion: score} dicts."""
        if not sentences:
            return []
        results = self._emotion_model()(sentences, batch_size=batch_size)
        return [{r["label"]: r["score"] for r in res} for res in results]

    def analyze_emotions(self, text, max_sentences: int = settings.EMOTION_MAX_SENTENCES) -> dict:
        """Emotion mix of one article: anger, disgust, fear, joy, neutral, sadness, surprise.

        The model was trained on short texts, so it scores the first ``max_sentences``
        sentences one by one and averages them. English text only.

        Returns:
            dict with one score (0..1, they add up to 1) per emotion, plus
            ``dominant_emotion`` (the highest) and ``dominant_non_neutral``
            (the highest apart from neutral, since news is mostly neutral).
        """
        scores = self._score_sentences(self._article_sentences(text, max_sentences))
        if not scores:
            return {"dominant_emotion": "neutral", "dominant_non_neutral": None}
        avg = pd.DataFrame(scores).mean().round(4).to_dict()
        return {**avg, **self._dominant(avg)}

    @staticmethod
    def _dominant(avg: dict) -> dict:
        non_neutral = {k: v for k, v in avg.items() if k != "neutral"}
        return {"dominant_emotion": max(avg, key=avg.get),
                "dominant_non_neutral": max(non_neutral, key=non_neutral.get) if non_neutral else None}

    def score_emotions(self, df: pd.DataFrame, title_col: str = "title", content_col: str = "content",
                       max_sentences: int = settings.EMOTION_MAX_SENTENCES,
                       batch_size: int = 32) -> pd.DataFrame:
        """Copy of ``df`` with one column per emotion plus dominant_emotion and
        dominant_non_neutral. Scores every article's sentences in one batched run
        (fast on a GPU; on a CPU expect a few minutes for 2,000 articles).
        """
        if "language" in df.columns and (df["language"] != "en").any():
            logger.warning("The emotion model is English-only; non-English rows (%s) will get "
                           "unreliable scores. Translate them first.",
                           ", ".join(sorted(set(df["language"]) - {"en"})))
        texts = (df[title_col].fillna("").astype(str) + ". "
                 + df[content_col].fillna("").astype(str))
        owners, sentences = [], []
        for idx, text in zip(df.index, texts):
            for s in self._article_sentences(text, max_sentences):
                owners.append(idx)
                sentences.append(s)
        logger.info("Scoring emotions for %d sentences from %d articles...", len(sentences), len(df))
        per_sentence = pd.DataFrame(self._score_sentences(sentences, batch_size=batch_size))
        per_sentence["_article"] = owners
        emotions = per_sentence.groupby("_article").mean().round(4)
        dominant = pd.DataFrame([self._dominant(row.to_dict()) for _, row in emotions.iterrows()],
                                index=emotions.index)
        return df.join(emotions).join(dominant)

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

    def detect_sentiment_anomalies(self, timeline: pd.DataFrame, z_threshold: float = 2.0,
                                   value_col: str = "avg_compound",
                                   group_col: str = None) -> pd.DataFrame:
        """Flag periods whose average tone is unusually far from normal.

        The z-score says how many standard deviations a period is from the
        average of all periods (worked out within each group if ``group_col``
        is given). A z-score of 2 or more happens by chance only about 1 time
        in 20, so with many weeks expect a few false alarms - always check the
        headlines (:meth:`anomaly_headlines`) before calling something an event.

        Args:
            timeline: Output of :meth:`track_sentiment_over_time`.
            z_threshold: How far from normal counts as unusual (default 2).
            value_col: Column to check, usually "avg_compound".
            group_col: The same group_col used for the timeline, if any.

        Returns:
            Copy of ``timeline`` with ``z_score``, ``anomaly`` (True/False) and
            ``direction`` ("more negative" / "more positive" / "").
        """
        import numpy as np

        out = timeline.copy()
        values = out.groupby(group_col)[value_col] if group_col else out[value_col]
        if group_col:
            mean, std = values.transform("mean"), values.transform("std")
        else:
            mean, std = values.mean(), values.std()
        out["z_score"] = ((out[value_col] - mean) / std).round(2)
        out["anomaly"] = out["z_score"].abs() >= z_threshold
        out["direction"] = np.where(~out["anomaly"], "",
                                    np.where(out["z_score"] > 0, "more positive", "more negative"))
        return out

    def anomaly_headlines(self, df: pd.DataFrame, period_start, freq: str = "W",
                          date_col: str = "date", n: int = 5) -> pd.DataFrame:
        """The most negative (or positive) articles in one period, to see what happened.

        Args:
            df: Scored articles (from :meth:`score_articles`, with a ``compound`` column).
            period_start: The ``period`` value of a flagged row.
            freq: The same freq used for the timeline ("D", "W" or "M").
            n: How many articles to show from each end.

        Returns:
            The ``n`` most negative and ``n`` most positive articles of that period.
        """
        dates = pd.to_datetime(df[date_col], errors="coerce")
        in_period = dates.dt.to_period(freq).dt.start_time == pd.Timestamp(period_start)
        part = df[in_period]
        cols = [c for c in ["compound", "date", "source", "predicted_category", "title"]
                if c in part.columns]
        return pd.concat([part.nsmallest(n, "compound"), part.nlargest(n, "compound")])[cols] \
                 .drop_duplicates()
