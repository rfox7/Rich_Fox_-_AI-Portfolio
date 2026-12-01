"""
Charts used in the notebooks and reports.

The midterm confusion matrix is included; the rest are TODOs for the new modules.
"""

import matplotlib.pyplot as plt
import seaborn as sns


def plot_confusion_matrix(cm, labels, title="Confusion Matrix", ax=None):
    """Heatmap of a confusion matrix (from the midterm Module 7 cell)."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(cm, annot=True, fmt="d", cmap="Blues",
                xticklabels=labels, yticklabels=labels, ax=ax)
    ax.set_title(title)
    ax.set_xlabel("Predicted category")
    ax.set_ylabel("Actual category")
    return ax


def plot_category_distribution(df, column="category", ax=None):
    """Bar chart of article counts per category (midterm Module 1)."""
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 4))
    order = df[column].value_counts().index
    sns.countplot(data=df, x=column, order=order, ax=ax)
    ax.set_title("Articles per category")
    return ax


def plot_sentiment_timeline(timeline_df):
    """TODO: plotly line chart of average sentiment per period (one line per category)."""
    raise NotImplementedError("TODO: sentiment timeline chart")


def plot_topic_trends(topic_trends_df):
    """TODO: plotly area/line chart of topic weight over time."""
    raise NotImplementedError("TODO: topic trend chart")


def plot_knowledge_graph(graph, max_nodes=50):
    """TODO: networkx + plotly (or pyvis) interactive entity network."""
    raise NotImplementedError("TODO: knowledge graph chart")
