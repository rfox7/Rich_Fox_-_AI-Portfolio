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


def topic_coherence(topic_words, tokenized_texts) -> float:
    """TODO: c_v coherence with gensim.models.CoherenceModel (higher is better)."""
    raise NotImplementedError("TODO: topic coherence")


def topic_diversity(topic_words) -> float:
    """Share of unique words across all topics' top words (1.0 = no overlap)."""
    all_words = [w for words in topic_words for w in words]
    return len(set(all_words)) / len(all_words) if all_words else 0.0


def rouge_scores(reference: str, summary: str) -> dict:
    """TODO: rouge_score.rouge_scorer.RougeScorer(['rouge1','rouge2','rougeL'])."""
    raise NotImplementedError("TODO: ROUGE")


def intent_accuracy(examples, intent_classifier) -> float:
    """TODO: Share of labelled example queries whose intent is predicted correctly.
    examples = [("show me tech news", "search"), ...]"""
    raise NotImplementedError("TODO: intent accuracy")
