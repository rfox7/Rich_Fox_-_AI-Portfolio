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


ENTITY_COLORS = {"PERSON": "#1f77b4", "ORG": "#ff7f0e", "GPE": "#2ca02c", "LOC": "#17becf",
                 "FAC": "#8c564b", "EVENT": "#d62728", "PRODUCT": "#9467bd"}


def plot_knowledge_graph(graph, max_nodes=40, center=None, min_weight=2, ax=None, title=None):
    """Draw the most-mentioned part of a knowledge graph.

    Node size = number of articles, color = entity type, line thickness = number
    of articles the two share. Relationship edges (with a found relation) are drawn dark.

    Args:
        graph: Output of EntityRelationshipMapper.build_knowledge_graph().
        max_nodes: How many entities to show (the most-mentioned ones).
        center: Optional entity name: show it and its closest neighbours instead.
        min_weight: Hide co-occurrence lines shared by fewer articles than this
            (relationship lines are always shown).
    """
    import networkx as nx
    from matplotlib.lines import Line2D

    if center:
        nbrs = sorted(graph.neighbors(center), key=lambda n: graph[center][n]["weight"],
                      reverse=True)[: max_nodes - 1]
        nodes = [center] + nbrs
    else:
        nodes = sorted(graph.nodes, key=lambda n: graph.nodes[n].get("articles", 0),
                       reverse=True)[:max_nodes]
    sub = graph.subgraph(nodes).copy()
    sub.remove_edges_from([(a, b) for a, b, d in sub.edges(data=True)
                           if d["weight"] < min_weight and not d["relations"]])
    # Entities left with no links float to the corners and squash the rest of the
    # chart, so draw only the largest connected group (always keeping ``center``)
    dropped = []
    if sub.number_of_nodes() and not nx.is_connected(sub):
        main = max(nx.connected_components(sub), key=len)
        if center and center not in main:
            main = nx.node_connected_component(sub, center)
        dropped = [n for n in sub.nodes if n not in main]
        sub = sub.subgraph(main).copy()

    if ax is None:
        _, ax = plt.subplots(figsize=(13, 9))
    # use article counts only for drawing; spread nodes out more on bigger charts
    pos = nx.spring_layout(sub, k=2.5 / max(len(sub), 1) ** 0.5, seed=42, weight=None,
                           iterations=200)
    # sizes relative to the most-mentioned entity, so big datasets don't overlap
    most = max([sub.nodes[n].get("articles", 1) for n in sub.nodes] + [1])
    sizes = [250 + 2200 * sub.nodes[n].get("articles", 1) / most for n in sub.nodes]
    heaviest = max([d["weight"] for _, _, d in sub.edges(data=True)] + [1])
    colors = [ENTITY_COLORS.get(sub.nodes[n].get("label"), "#7f7f7f") for n in sub.nodes]
    plain = [(a, b) for a, b, d in sub.edges(data=True) if not d["relations"]]
    related = [(a, b) for a, b, d in sub.edges(data=True) if d["relations"]]
    nx.draw_networkx_edges(sub, pos, edgelist=plain, ax=ax, alpha=0.25, edge_color="gray",
                           width=[0.4 + 5 * sub[a][b]["weight"] / heaviest for a, b in plain])
    nx.draw_networkx_edges(sub, pos, edgelist=related, ax=ax, alpha=0.8, edge_color="black",
                           width=1.5)
    nx.draw_networkx_nodes(sub, pos, ax=ax, node_size=sizes, node_color=colors, alpha=0.85)
    nx.draw_networkx_labels(sub, pos, ax=ax, font_size=8)
    used = sorted({sub.nodes[n].get("label") for n in sub.nodes})
    handles = [Line2D([0], [0], marker="o", color="w", markerfacecolor=ENTITY_COLORS.get(l, "#7f7f7f"),
                      markersize=9, label=l) for l in used]
    handles.append(Line2D([0], [0], color="black", lw=1.5, label="relationship found"))
    ax.legend(handles=handles, loc="upper left", bbox_to_anchor=(1.0, 1.0))
    ax.set_title(title or (f"Knowledge graph around {center}" if center
                           else f"Knowledge graph: {len(sub)} most-mentioned entities"))
    if dropped:
        ax.text(0.0, -0.02, f"Not shown (no links of {min_weight}+ shared articles): "
                + ", ".join(dropped[:12]) + ("..." if len(dropped) > 12 else ""),
                transform=ax.transAxes, fontsize=8, color="gray", va="top")
    ax.axis("off")
    return ax
