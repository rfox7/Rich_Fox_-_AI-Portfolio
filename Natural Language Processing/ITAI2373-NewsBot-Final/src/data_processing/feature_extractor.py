"""
Feature extraction - TF-IDF from the midterm, plus the sentiment and length
features Sergio added to the classifier.

New for the final: sentence embeddings live in src/language_models/embeddings.py.
"""

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import MinMaxScaler

from config import settings


class FeatureExtractor:
    """Builds the combined feature matrix: TF-IDF + scaled sentiment + scaled length."""

    SENTIMENT_KEYS = ["compound", "pos", "neu", "neg"]
    EXTRA_FEATURE_NAMES = ["feat_compound", "feat_pos", "feat_neu", "feat_neg",
                           "feat_char_len", "feat_word_count", "feat_title_len"]

    def __init__(self):
        self.vectorizer = TfidfVectorizer(
            max_features=settings.TFIDF_MAX_FEATURES,
            ngram_range=settings.TFIDF_NGRAM_RANGE,
            min_df=settings.TFIDF_MIN_DF,
            max_df=settings.TFIDF_MAX_DF,
        )
        self.scaler_sent = MinMaxScaler()
        self.scaler_len = MinMaxScaler()
        self.is_fitted = False

    @staticmethod
    def _sentiment_array(sentiments):
        return np.array([[s[k] for k in FeatureExtractor.SENTIMENT_KEYS] for s in sentiments])

    @staticmethod
    def _length_array(full_texts, titles):
        return np.array([[len(t), len(t.split()), len(h)] for t, h in zip(full_texts, titles)])

    def fit_transform(self, processed_texts, full_texts, titles, sentiments):
        """Fit TF-IDF and scalers on training data and return the feature matrix.

        Args:
            processed_texts: Output of TextPreprocessor.preprocess for each article.
            full_texts: Raw "title + content" strings.
            titles: Raw titles.
            sentiments: VADER score dicts (keys compound/pos/neu/neg) for each article.
        """
        tfidf = self.vectorizer.fit_transform(processed_texts).toarray()
        sent = self.scaler_sent.fit_transform(self._sentiment_array(sentiments))
        length = self.scaler_len.fit_transform(self._length_array(full_texts, titles))
        self.is_fitted = True
        return np.hstack([tfidf, sent, length])

    def transform(self, processed_texts, full_texts, titles, sentiments):
        """Transform new articles using the already-fitted TF-IDF and scalers."""
        if not self.is_fitted:
            raise RuntimeError("FeatureExtractor must be fitted before transform().")
        tfidf = self.vectorizer.transform(processed_texts).toarray()
        sent = self.scaler_sent.transform(self._sentiment_array(sentiments))
        length = self.scaler_len.transform(self._length_array(full_texts, titles))
        return np.hstack([tfidf, sent, length])

    def feature_names(self):
        """TF-IDF vocabulary followed by the 7 extra feature names."""
        return list(self.vectorizer.get_feature_names_out()) + self.EXTRA_FEATURE_NAMES

    def top_terms_by_category(self, processed_texts, categories, n_terms=10):
        """Mean TF-IDF score per term for each category (midterm get_top_tfidf_terms)."""
        import pandas as pd
        matrix = self.vectorizer.transform(processed_texts).toarray()
        tfidf_df = pd.DataFrame(matrix, columns=self.vectorizer.get_feature_names_out())
        tfidf_df["category"] = list(categories)
        return {
            cat: group.drop(columns="category").mean().sort_values(ascending=False).head(n_terms)
            for cat, group in tfidf_df.groupby("category")
        }
