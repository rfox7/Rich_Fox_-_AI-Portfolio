"""Tests for text cleaning, preprocessing and data validation."""

import pandas as pd

from src.data_processing.data_validator import STANDARD_COLUMNS, DataValidator, clean_ccnews
from src.data_processing.text_preprocessor import TextPreprocessor


def test_clean_text_removes_urls_emails_and_symbols():
    text = "Visit https://apple.com or email me@test.com! Price: $95 #TechNews"
    cleaned = TextPreprocessor.clean_text(text)
    assert "http" not in cleaned
    assert "@" not in cleaned
    assert "$" not in cleaned and "95" not in cleaned
    assert cleaned == cleaned.lower()


def test_clean_text_keep_case():
    assert TextPreprocessor.clean_text("Apple and Google", keep_case=True) == "Apple and Google"


def test_clean_text_handles_missing_values():
    assert TextPreprocessor.clean_text(None) == ""
    assert TextPreprocessor.clean_text(float("nan")) == ""


def test_preprocess_drops_stopwords_and_lemmatizes():
    result = TextPreprocessor().preprocess("The companies are announcing new products")
    assert "the" not in result.split()
    assert "company" in result.split()


def test_validator_removes_duplicates():
    df = pd.DataFrame({"title": ["a", "b", "c"], "content": ["same", "same", "different"]})
    clean, removed = DataValidator().remove_duplicates(df)
    assert removed == 1 and len(clean) == 2


def test_validator_report_flags_missing_dates():
    df = pd.DataFrame({"title": ["a"], "content": ["text here"]})
    report = DataValidator().report(df)
    assert report["has_dates"] is False
    assert report["empty_articles"] == 0


def test_clean_ccnews_maps_columns_and_drops_bad_rows():
    long_text = "Il governo ha annunciato una nuova legge. " * 20
    raw = pd.DataFrame({
        "title": ["Nuova legge", "Senza data", "", "Troppo corto", "Nuova legge copia"],
        "maintext": [long_text, long_text + "x", long_text + "y", "solo tre parole", long_text],
        "url": ["https://www.corriere.it/a", "https://corriere.it/b", "https://x.it/c",
                "https://x.it/d", "https://x.it/e"],
        "date_publish": ["2019-05-31 10:00:00", None, "2019-06-01", "2019-06-02", "2019-06-03"],
    })
    df = clean_ccnews(raw, "it")
    assert len(df) == 1                       # no date, no title, too short, duplicate all dropped
    row = df.iloc[0]
    assert row["source"] == "corriere.it"      # domain without www.
    assert row["language"] == "it"
    assert str(row["date"].date()) == "2019-05-31"
    assert set(STANDARD_COLUMNS) - {"article_id"} <= set(df.columns)

