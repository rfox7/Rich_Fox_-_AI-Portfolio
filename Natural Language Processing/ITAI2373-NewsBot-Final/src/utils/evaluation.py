"""
Evaluation helpers for every component.

Guidance notebook class: NewsBot2Evaluator.
"""

from sklearn.metrics import accuracy_score, classification_report, f1_score


def classification_metrics(y_true, y_pred) -> dict:
    """Accuracy, macro F1 and the full per-class report."""
    return {
        "accuracy": accuracy_score(y_true, y_pred),
        "macro_f1": f1_score(y_true, y_pred, average="macro"),
        "report": classification_report(y_true, y_pred, output_dict=True),
    }


def topic_coherence(topic_words, tokenized_texts, coherence: str = "c_v") -> float:
    """How well each topic's top words really appear together in the articles (gensim).

    c_v scores run from 0 to 1; higher means more understandable topics. Around 0.5+
    is typical for news.

    Args:
        topic_words: list of word lists, one per topic (e.g. the top 10 words).
        tokenized_texts: the articles as lists of words (the same words the model saw).
        coherence: gensim measure - "c_v" (default), "u_mass", "c_npmi"...

    Returns:
        the average coherence over all topics.
    """
    from gensim.corpora import Dictionary
    from gensim.models.coherencemodel import CoherenceModel

    texts = [list(doc) for doc in tokenized_texts if len(doc)]
    if not texts:
        raise ValueError("tokenized_texts has no words")
    dictionary = Dictionary(texts)
    known = set(dictionary.token2id)
    topics = [[w for w in words if w in known] for words in topic_words]
    topics = [t for t in topics if len(t) >= 2]
    if not topics:
        raise ValueError("No topic has two or more words that appear in the texts")
    model = CoherenceModel(topics=topics, texts=texts, dictionary=dictionary,
                           coherence=coherence, processes=1)
    return float(model.get_coherence())


def topic_diversity(topic_words) -> float:
    """Share of unique words across all topics' top words (1.0 = no overlap)."""
    all_words = [w for words in topic_words for w in words]
    return len(set(all_words)) / len(all_words) if all_words else 0.0


ROUGE_TYPES = ("rouge1", "rouge2", "rougeL")
_rouge_scorer = None


def _scorer():
    global _rouge_scorer
    if _rouge_scorer is None:
        from rouge_score import rouge_scorer
        _rouge_scorer = rouge_scorer.RougeScorer(list(ROUGE_TYPES), use_stemmer=True)
    return _rouge_scorer


def rouge_scores(reference: str, summary: str, detail: bool = False) -> dict:
    """ROUGE-1, ROUGE-2 and ROUGE-L between a reference summary and a generated one.

    ROUGE counts overlapping words: ROUGE-1 single words, ROUGE-2 word pairs,
    ROUGE-L the longest shared word sequence. Words are stemmed first, so
    "rises" matches "rising". Scores run from 0 to 1 (higher = closer).

    Returns:
        {"rouge1": f1, "rouge2": f1, "rougeL": f1}; with detail=True each value is
        {"precision", "recall", "f1"} instead.
    """
    scores = _scorer().score(str(reference or ""), str(summary or ""))
    if detail:
        return {k: {"precision": round(v.precision, 4), "recall": round(v.recall, 4),
                    "f1": round(v.fmeasure, 4)} for k, v in scores.items()}
    return {k: round(v.fmeasure, 4) for k, v in scores.items()}


def rouge_table(references, systems: dict):
    """Average ROUGE F1 for several summary methods scored against the same references.

    Args:
        references: list of reference summaries.
        systems: {"method name": [summary per reference], ...}

    Returns:
        DataFrame with one row per method and columns rouge1, rouge2, rougeL,
        avg_words (average summary length).
    """
    import pandas as pd

    references = list(references)
    rows = []
    for name, summaries in systems.items():
        summaries = list(summaries)
        if len(summaries) != len(references):
            raise ValueError(f"{name}: {len(summaries)} summaries for {len(references)} references")
        scores = pd.DataFrame([rouge_scores(r, s) for r, s in zip(references, summaries)])
        row = scores.mean().round(4).to_dict()
        row["avg_words"] = round(sum(len(str(s).split()) for s in summaries) / max(len(summaries), 1), 1)
        rows.append({"method": name, **row})
    return pd.DataFrame(rows).set_index("method")


def intent_accuracy(examples, intent_classifier, return_details: bool = False):
    """Share of labelled example questions whose intent is predicted correctly.

    Args:
        examples: [("show me tech news", "search"), ...] - use questions the
            classifier was NOT trained on (see intent_examples.TEST_EXAMPLES).
        intent_classifier: an IntentClassifier (anything with classify_intent()).
        return_details: also return a DataFrame with one row per question
            (question, expected, predicted, confidence, method, correct).

    Returns:
        accuracy (0..1), or (accuracy, details) with return_details=True.
    """
    import pandas as pd

    rows = []
    for question, expected in examples:
        result = intent_classifier.classify_intent(question)
        rows.append({"question": question, "expected": expected, "predicted": result["intent"],
                     "confidence": round(float(result.get("confidence", 0)), 3),
                     "method": result.get("method", ""), "correct": result["intent"] == expected})
    details = pd.DataFrame(rows)
    accuracy = float(details["correct"].mean()) if len(details) else 0.0
    return (accuracy, details) if return_details else accuracy
