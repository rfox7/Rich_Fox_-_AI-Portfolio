"""Shared test setup: puts the project root on the import path and provides sample data."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

SAMPLE_ARTICLES = {
    "Sport": [
        "The striker scored twice as the club won the league match at home.",
        "The tennis champion won the final in straight sets after a long rally.",
        "The coach praised the team after a dramatic cup victory in extra time.",
        "Fans celebrated as the rugby side beat their rivals in the championship.",
        "The athlete broke the world record in the sprint final at the games.",
        "The goalkeeper made three saves to secure the win for the football club.",
    ],
    "Business": [
        "Shares rose after the company reported record quarterly profits and revenue.",
        "The bank raised interest rates as inflation and economic growth slowed.",
        "Investors sold stock after the firm warned of lower annual earnings.",
        "The retailer announced a merger deal worth billions with a rival company.",
        "Oil prices climbed and the market rallied on strong economic data.",
        "The airline cut jobs after profits fell and fuel costs increased sharply.",
    ],
}


@pytest.fixture
def sample_df():
    rows = [{"title": " ".join(text.split()[:5]), "content": text, "category": cat}
            for cat, texts in SAMPLE_ARTICLES.items() for text in texts]
    return pd.DataFrame(rows * 2)  # repeat so TF-IDF min_df and CV folds have enough rows
