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


def plot_sentiment_timeline(timeline_df, group_col=None, value_col="avg_compound",
                            title="Average article tone over time", ax=None):
    """Line chart of a SentimentEvolutionTracker.track_sentiment_over_time() result.

    Args:
        timeline_df: Output of track_sentiment_over_time(). If it also has an
            ``anomaly`` column (from detect_sentiment_anomalies()), flagged
            periods are circled in red.
        group_col: The same group_col used there, to draw one line per group.
        value_col: Column to plot, e.g. "avg_compound" or "pct_negative".
    """
    if ax is None:
        _, ax = plt.subplots(figsize=(11, 4))
    if group_col:
        for name, part in timeline_df.groupby(group_col):
            ax.plot(part["period"], part[value_col], marker="o", label=str(name))
        ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
    else:
        ax.plot(timeline_df["period"], timeline_df[value_col], marker="o")
    if "anomaly" in timeline_df.columns and timeline_df["anomaly"].any():
        flagged = timeline_df[timeline_df["anomaly"]]
        ax.scatter(flagged["period"], flagged[value_col], s=180, facecolors="none",
                   edgecolors="red", linewidths=2, zorder=5, label="unusual (|z| ≥ 2)")
        ax.legend(bbox_to_anchor=(1.01, 1), loc="upper left")
    if value_col == "avg_compound":
        ax.axhline(0, color="gray", linewidth=0.8, linestyle="--")
        ax.set_ylabel("Average tone (-1 negative ... +1 positive)")
    else:
        ax.set_ylabel(value_col)
    ax.set_title(title)
    ax.set_xlabel("Period")
    return ax


def plot_topic_trends(topic_trends_df):
    """TODO: plotly area/line chart of topic weight over time."""
    raise NotImplementedError("TODO: topic trend chart")


def plot_knowledge_graph(graph, max_nodes=50):
    """TODO: networkx + plotly (or pyvis) interactive entity network."""
    raise NotImplementedError("TODO: knowledge graph chart")
