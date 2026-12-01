"""Tests for text cleaning, preprocessing and data validation."""

import pandas as pd

from src.data_processing.data_validator import DataValidator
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
