"""
News classification - the midterm's three-model benchmark and confidence
routing, moved into a reusable class.

Course module: 7. Guidance notebook class: AdvancedNewsClassifier.
Midterm result: linear SVM 95.1% test accuracy on BBC News.
"""

import joblib
import numpy as np
from sklearn.ensemble import VotingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.svm import SVC

from config import settings
from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
from src.data_processing.feature_extractor import FeatureExtractor
from src.data_processing.text_preprocessor import TextPreprocessor
from src.utils.logger import get_logger

logger = get_logger(__name__)


class AdvancedNewsClassifier:
    """Predicts the news category with a confidence score and explanation."""

    def __init__(self, preprocessor: TextPreprocessor = None,
                 sentiment: SentimentEvolutionTracker = None):
        self.preprocessor = preprocessor or TextPreprocessor()
        self.sentiment = sentiment or SentimentEvolutionTracker()
        self.features = FeatureExtractor()
        self.models = {
            "Naive Bayes": MultinomialNB(),
            "Logistic Regression": LogisticRegression(
                random_state=settings.RANDOM_STATE, max_iter=1000, C=1.0),
            "Support Vector Machine": SVC(
                kernel="linear", probability=True, random_state=settings.RANDOM_STATE),
        }
        # Upgrade 1 (final project): soft-voting ensemble - averages the three models'
        # probabilities, so a mistake by one model can be outvoted by the other two
        self.models["Ensemble (soft voting)"] = VotingClassifier(
            estimators=[("nb", MultinomialNB()),
                        ("lr", LogisticRegression(random_state=settings.RANDOM_STATE,
                                                  max_iter=1000, C=1.0)),
                        ("svm", SVC(kernel="linear", probability=True,
                                    random_state=settings.RANDOM_STATE))],
            voting="soft")
        self.best_model_name = None
        self.best_model = None
        self.results = {}
        self.test_set = None  # (X_test, y_test) kept for evaluation

    # ------------------------------------------------------------------
    def _prepare(self, titles, contents, fit: bool):
        full_texts = [f"{t} {c}" for t, c in zip(titles, contents)]
        processed = self.preprocessor.preprocess_series(full_texts)
        sentiments = [self.sentiment.analyze_sentiment(t) for t in full_texts]
        method = self.features.fit_transform if fit else self.features.transform
        return method(processed, full_texts, list(titles), sentiments)

    def train(self, titles, contents, labels, run_cv: bool = True) -> dict:
        """Train all four models (NB, LR, SVM and the soft-voting ensemble) on an 80/20
        split and keep the one with the best cross-validation score.

        Note: features are fitted on all rows before splitting, the same as the
        midterm. TODO: fit on the training split only for a stricter evaluation.

        Returns:
            dict of model name -> accuracy / cv_mean / cv_std
        """
        X = self._prepare(titles, contents, fit=True)
        y = np.asarray(labels)
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=settings.TEST_SIZE,
            random_state=settings.RANDOM_STATE, stratify=y)
        self.test_set = (X_test, y_test)

        for name, model in self.models.items():
            model.fit(X_train, y_train)
            acc = accuracy_score(y_test, model.predict(X_test))
            entry = {"accuracy": acc}
            if run_cv:
                cv = cross_val_score(model, X_train, y_train, cv=settings.CV_FOLDS)
                entry.update(cv_mean=cv.mean(), cv_std=cv.std())
            self.results[name] = entry
            logger.info("%s: test accuracy %.4f", name, acc)

        # Cross-validation (5 splits) is more reliable than one 288-article test split,
        # where a single article is worth 0.35%
        score = "cv_mean" if run_cv else "accuracy"
        self.best_model_name = max(self.results, key=lambda n: self.results[n][score])
        self.best_model = self.models[self.best_model_name]
        logger.info("Best model: %s", self.best_model_name)
        return self.results

    def predict_with_confidence(self, title: str, content: str) -> dict:
        """Category, confidence, all class probabilities, and a review flag."""
        if self.best_model is None:
            raise RuntimeError("Call train() or load() before predicting.")
        X = self._prepare([title], [content], fit=False)
        probs = self.best_model.predict_proba(X)[0]
        class_probs = dict(zip(self.best_model.classes_, probs.round(4).tolist()))
        ranked = sorted(class_probs.items(), key=lambda kv: kv[1], reverse=True)
        top_cat, confidence = ranked[0]
        return {
            "category": top_cat,
            "confidence": confidence,
            "alternatives": ranked[1:3],
            "probabilities": class_probs,
            "needs_review": confidence < settings.LOW_CONFIDENCE_THRESHOLD,
        }

    def predict_batch(self, titles, contents):
        """Classify many articles at once (much faster than one at a time).

        Returns:
            pandas DataFrame with predicted_category, confidence, needs_review and
            one ``prob_<Category>`` column per category, in the same order as the input.
        """
        import pandas as pd

        if self.best_model is None:
            raise RuntimeError("Call train() or load() before predicting.")
        X = self._prepare(list(titles), list(contents), fit=False)
        probs = self.best_model.predict_proba(X)
        classes = list(self.best_model.classes_)
        out = pd.DataFrame(probs.round(4), columns=[f"prob_{c}" for c in classes])
        out.insert(0, "predicted_category", [classes[i] for i in probs.argmax(axis=1)])
        out.insert(1, "confidence", probs.max(axis=1).round(4))
        out.insert(2, "needs_review", out["confidence"] < settings.LOW_CONFIDENCE_THRESHOLD)
        return out

    def predict_multi_label(self, title: str, content: str, cutoff: float = 0.3) -> list:
        """Upgrade 2 (final project): every category whose probability is at least
        ``cutoff``, highest first. Always returns at least one category.

        Some articles belong in two categories, e.g. a business story about a tech company.
        """
        result = self.predict_with_confidence(title, content)
        ranked = sorted(result["probabilities"].items(), key=lambda kv: kv[1], reverse=True)
        labels = [cat for cat, prob in ranked if prob >= cutoff]
        return labels or [result["category"]]

    def explain_prediction(self, title: str, content: str, top_n: int = 8) -> list:
        """Words that pushed the article toward its predicted category.

        Uses Logistic Regression weights (one row per class, unlike the SVM),
        multiplied by this article's TF-IDF values.
        TODO: consider LIME or SHAP for a richer explanation.
        """
        lr = self.models["Logistic Regression"]
        X = self._prepare([title], [content], fit=False)[0]
        pred = self.predict_with_confidence(title, content)["category"]
        class_idx = list(lr.classes_).index(pred)
        contrib = lr.coef_[class_idx] * X
        names = self.features.feature_names()
        top = np.argsort(contrib)[-top_n:][::-1]
        return [(names[i], round(float(contrib[i]), 4)) for i in top if contrib[i] > 0]

    def evaluation_report(self) -> dict:
        """Classification report and confusion matrix for the best model on the test set."""
        X_test, y_test = self.test_set
        y_pred = self.best_model.predict(X_test)
        return {
            "model": self.best_model_name,
            "report": classification_report(y_test, y_pred, output_dict=True),
            "confusion_matrix": confusion_matrix(y_test, y_pred, labels=self.best_model.classes_),
            "labels": list(self.best_model.classes_),
        }

    # ------------------------------------------------------------------
    def save(self, path=settings.MODELS_DIR / "classifier.joblib"):
        """Save the trained models and feature extractor to disk."""
        joblib.dump({"models": self.models, "features": self.features,
                     "best": self.best_model_name, "results": self.results}, path)

    def load(self, path=settings.MODELS_DIR / "classifier.joblib"):
        """Load a classifier saved with save()."""
        data = joblib.load(path)
        self.models, self.features = data["models"], data["features"]
        self.best_model_name, self.results = data["best"], data["results"]
        self.best_model = self.models[self.best_model_name]
        return self

    # ------------------------------------------------------------------
    # TODO ideas for "advanced" points
    # ------------------------------------------------------------------
    # Done: soft-voting ensemble (Upgrade 1) and multi-label output (Upgrade 2)
    # - Fine-tuned DistilBERT (bonus: Advanced Research Extensions)
