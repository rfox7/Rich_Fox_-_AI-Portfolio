"""
Data loading and quality checks - from the midterm loading and EDA cells.

The midterm found 50 duplicate articles; removing them keeps the same story
from landing in both the train and test sets.
"""

from pathlib import Path

import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

STANDARD_COLUMNS = ["article_id", "title", "content", "category", "date", "source", "language"]


def load_bbc_dataset(path: Path = settings.BBC_DATASET_PATH) -> pd.DataFrame:
    """Load the Kaggle BBC News CSV into NewsBot's standard columns.

    BBC has no headlines or dates, so the first 8 words stand in for the title
    and ``date`` is set to NaT.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Can't find {path}. Download 'BBC News Train.csv' from "
            "https://www.kaggle.com/competitions/learn-ai-bbc/data and put it in data/raw/."
        )
    df = pd.read_csv(path)
    df = df.rename(columns={"ArticleId": "article_id", "Text": "content", "Category": "category"})
    df["category"] = df["category"].str.capitalize()
    df["title"] = df["content"].str.split().str[:8].str.join(" ")
    df["date"] = pd.NaT
    df["source"] = "BBC"
    df["language"] = "en"
    logger.info("Loaded %d BBC articles from %s", len(df), path)
    return df[STANDARD_COLUMNS]


class DataValidator:
    """Checks a NewsBot DataFrame for common data quality problems."""

    def __init__(self, required_columns=("title", "content")):
        self.required_columns = list(required_columns)

    def check_columns(self, df: pd.DataFrame) -> list:
        """Return the names of any required columns that are missing."""
        return [c for c in self.required_columns if c not in df.columns]

    def remove_duplicates(self, df: pd.DataFrame, column: str = "content"):
        """Drop rows with duplicate text. Returns (clean_df, number_removed)."""
        before = len(df)
        clean = df.drop_duplicates(subset=column).reset_index(drop=True)
        removed = before - len(clean)
        logger.info("Removed %d duplicate articles (%d -> %d)", removed, before, len(clean))
        return clean, removed

    def report(self, df: pd.DataFrame) -> dict:
        """Summary of missing values, empty texts, duplicates and lengths."""
        word_counts = df["content"].fillna("").astype(str).str.split().str.len()
        return {
            "rows": len(df),
            "missing_columns": self.check_columns(df),
            "missing_values": df.isnull().sum().to_dict(),
            "empty_articles": int((word_counts == 0).sum()),
            "duplicate_articles": int(df["content"].duplicated().sum()),
            "avg_word_count": float(word_counts.mean()) if len(df) else 0.0,
            "has_dates": "date" in df.columns and df["date"].notna().any(),
        }
