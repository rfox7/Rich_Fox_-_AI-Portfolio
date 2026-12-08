"""
Charts used in the notebooks, docs and slides.

Each chart has two versions:
    - matplotlib (default) - a still image; ``save_as="name"`` writes
      data/results/name.png for the docs and slides.
    - plotly (``interactive=True``) - zoom, hover for details; ``save_as`` writes
      data/results/name.html, which opens in any browser.
Plotly can only save PNGs with the extra kaleido package (which needs Chrome), so
the PNGs always come from matplotlib.
"""

from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

from config import settings

ANOMALY_LABEL = "unusual (|z| ≥ 2)"


def save_figure(fig, name: str, folder=None, dpi: int = 150) -> Path:
    """Save a chart to data/results/ (or ``folder``) and return the file path.

    matplotlib figures/axes -> <name>.png; plotly figures -> <name>.html (the
    plotly library is loaded from the internet when the page opens, so the file
    stays small).
    """
    folder = Path(folder or settings.RESULTS_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    stem = Path(name).stem
    if hasattr(fig, "write_html"):          # plotly
        path = folder / f"{stem}.html"
        fig.write_html(path, include_plotlyjs="cdn")
    else:                                   # matplotlib Figure or Axes
        fig = getattr(fig, "figure", fig)
        path = folder / f"{stem}.png"
        fig.savefig(path, dpi=dpi, bbox_inches="tight")
    return path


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
                            title="Average article tone over time", ax=None,
                            interactive=False, save_as=None):
    """Line chart of a SentimentEvolutionTracker.track_sentiment_over_time() result.

    Args:
        timeline_df: Output of track_sentiment_over_time(). If it also has an
            ``anomaly`` column (from detect_sentiment_anomalies()), flagged
            periods are circled in red.
        group_col: The same group_col used there, to draw one line per group.
        value_col: Column to plot, e.g. "avg_compound" or "pct_negative".
        interactive: return a plotly figure instead (hover shows the number of
            articles and, for flagged periods, the z-score).
        save_as: file name (no extension) to save in data/results/.
    """
    if interactive:
        fig = _sentiment_timeline_plotly(timeline_df, group_col, value_col, title)
        if save_as:
            save_figure(fig, save_as)
        return fig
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
    if save_as:
        save_figure(ax, save_as)
    return ax


def _sentiment_timeline_plotly(df, group_col, value_col, title):
    import plotly.graph_objects as go

    fig = go.Figure()
    groups = df.groupby(group_col) if group_col else [(None, df)]
    for name, part in groups:
        hover = ["n_articles"] if "n_articles" in part.columns else []
        fig.add_trace(go.Scatter(
            x=part["period"], y=part[value_col], mode="lines+markers",
            name=str(name) if name is not None else value_col,
            customdata=part[hover].to_numpy() if hover else None,
            hovertemplate="%{x}<br>" + value_col + ": %{y:.3f}"
                          + ("<br>articles: %{customdata[0]}" if hover else "") + "<extra></extra>"))
    if "anomaly" in df.columns and df["anomaly"].any():
        flagged = df[df["anomaly"]]
        z = flagged["z_score"].round(2).astype(str) if "z_score" in flagged.columns else ""
        fig.add_trace(go.Scatter(
            x=flagged["period"], y=flagged[value_col], mode="markers", name=ANOMALY_LABEL,
            marker=dict(size=18, color="rgba(0,0,0,0)", line=dict(color="red", width=2)),
            text=("z = " + z) if len(z) else None, hovertemplate="%{x}<br>%{text}<extra></extra>"))
    if value_col == "avg_compound":
        fig.add_hline(y=0, line_dash="dash", line_color="gray")
    fig.update_layout(title=title, xaxis_title="Period", template="plotly_white",
                      yaxis_title="Average tone (-1 ... +1)" if value_col == "avg_compound" else value_col)
    return fig


def _wide_topic_table(topic_trends_df, period_col, topic_col, value_col, topic_labels):
    """Accept wide (one column per topic) or long (period, topic, weight) tables."""
    df = topic_trends_df.copy()
    if topic_col in df.columns and value_col in df.columns:          # long format
        df = df.pivot_table(index=period_col, columns=topic_col, values=value_col, aggfunc="mean")
    elif period_col in df.columns:
        df = df.set_index(period_col)
    df = df.select_dtypes("number").sort_index().fillna(0)
    if topic_labels is not None:
        names = topic_labels if isinstance(topic_labels, dict) else dict(enumerate(topic_labels))

        def rename(c):
            if c in names or str(c) in names:
                return names.get(c, names.get(str(c)))
            if str(c).startswith("topic_") and str(c)[6:].isdigit():   # topic_0 -> names[0]
                return names.get(int(str(c)[6:]), c)
            return c
        df = df.rename(columns=rename)
    df.columns = [str(c) for c in df.columns]
    if isinstance(df.index, pd.DatetimeIndex):          # 2016-01-01 00:00:00 -> 2016-01-01
        monthly = len(df) > 1 and (df.index.day == 1).all() and df.index.to_series().diff().dropna().dt.days.min() >= 28
        df.index = df.index.strftime("%Y-%m" if monthly else "%Y-%m-%d")
    df.index = [str(i) for i in df.index]
    return df


def plot_topic_trends(topic_trends_df, topic_labels=None, kind="area", share=True, top_n=None,
                      period_col="period", topic_col="topic", value_col="weight",
                      title="How much each topic is covered over time", ax=None,
                      interactive=False, save_as=None):
    """Topic weight over time - which topics rise and fall.

    Args:
        topic_trends_df: TopicModeler.track_topic_trends() output, either wide
            (one row per period, one column per topic; the period in the index or a
            ``period`` column) or long (``period``, ``topic``, ``weight`` columns).
        topic_labels: names for the topics, e.g. {0: "elections", 1: "football"}
            or a list (topic number = position), so the legend isn't just numbers.
        kind: "area" (stacked - each topic's share of the coverage) or "line".
        share: scale each period to 100% so periods with more articles don't look
            bigger (area charts only).
        top_n: show only the n topics with the highest average weight.
        interactive: return a plotly figure instead.
        save_as: file name (no extension) to save in data/results/.
    """
    if kind not in ("area", "line"):
        raise ValueError("kind must be 'area' or 'line'")
    wide = _wide_topic_table(topic_trends_df, period_col, topic_col, value_col, topic_labels)
    if wide.empty:
        raise ValueError("No topic weights to plot")
    if top_n:
        wide = wide[wide.mean().sort_values(ascending=False).index[:top_n]]
    if kind == "area" and share:
        totals = wide.sum(axis=1).replace(0, 1)
        wide = wide.div(totals, axis=0)
    y_title = "Share of coverage" if kind == "area" and share else "Average topic weight"

    if interactive:
        import plotly.graph_objects as go

        fig = go.Figure()
        for topic in wide.columns:
            fig.add_trace(go.Scatter(
                x=wide.index, y=wide[topic], name=topic, mode="lines" if kind == "area" else "lines+markers",
                stackgroup="one" if kind == "area" else None,
                hovertemplate=f"{topic}<br>%{{x}}: %{{y:.1%}}<extra></extra>" if kind == "area" and share
                else f"{topic}<br>%{{x}}: %{{y:.3f}}<extra></extra>"))
        fig.update_layout(title=title, xaxis_title="Period", yaxis_title=y_title,
                          template="plotly_white", legend_title="Topic")
        if kind == "area" and share:
            fig.update_yaxes(tickformat=".0%", range=[0, 1])
        if save_as:
            save_figure(fig, save_as)
        return fig

    if ax is None:
        _, ax = plt.subplots(figsize=(11, 5))
    x = range(len(wide))
    if kind == "area":
        ax.stackplot(x, wide.T.values, labels=wide.columns, alpha=0.85)
        if share:
            ax.set_ylim(0, 1)
            ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f"{v:.0%}"))
    else:
        for topic in wide.columns:
            ax.plot(x, wide[topic], marker="o", label=topic)
    step = max(1, len(wide) // 12)
    ax.set_xticks(list(x)[::step])
    ax.set_xticklabels(wide.index[::step], rotation=45, ha="right")
    ax.set_xlim(0, max(len(wide) - 1, 1))
    ax.set_ylabel(y_title)
    ax.set_xlabel("Period")
    ax.set_title(title)
    ax.legend(title="Topic", bbox_to_anchor=(1.01, 1), loc="upper left")
    if save_as:
        save_figure(ax, save_as)
    return ax


def plot_topic_coherence(scores, best=None, title="Topic coherence (c_v) by number of topics",
                         ax=None, interactive=False, save_as=None):
    """Coherence score vs number of topics, with the best count marked.

    Args:
        scores: {n_topics: score} from TopicModeler.find_optimal_topics()["scores"],
            or {"LDA": {...}, "NMF": {...}} to compare methods on one chart.
        best: optional {label: best_n} or a single number to mark.
    """
    series = scores if scores and isinstance(next(iter(scores.values())), dict) else {"": scores}
    if best is not None and not isinstance(best, dict):
        best = {label: best for label in series}
    if not best:
        best = {label: max(vals, key=vals.get) for label, vals in series.items() if vals}
    if interactive:
        import plotly.graph_objects as go

        fig = go.Figure()
        for label, vals in series.items():
            ks = sorted(vals)
            fig.add_trace(go.Scatter(x=ks, y=[vals[k] for k in ks], mode="lines+markers",
                                     name=label or "coherence"))
            if label in best:
                fig.add_trace(go.Scatter(x=[best[label]], y=[vals[best[label]]], mode="markers",
                                         marker=dict(size=16, color="rgba(0,0,0,0)",
                                                     line=dict(color="red", width=2)),
                                         name=f"best{' ' + label if label else ''}: {best[label]}"))
        fig.update_layout(title=title, xaxis_title="Number of topics", yaxis_title="Coherence (c_v)",
                          template="plotly_white")
        if save_as:
            save_figure(fig, save_as)
        return fig
    if ax is None:
        _, ax = plt.subplots(figsize=(8, 4))
    for label, vals in series.items():
        ks = sorted(vals)
        ax.plot(ks, [vals[k] for k in ks], marker="o", label=label or None)
        if label in best:
            k = best[label]
            ax.scatter([k], [vals[k]], s=200, facecolors="none", edgecolors="red", linewidths=2,
                       zorder=5)
            ax.annotate(f"best: {k}", (k, vals[k]), textcoords="offset points", xytext=(6, 8),
                        fontsize=9, color="red")
    ax.set_xlabel("Number of topics")
    ax.set_ylabel("Coherence (c_v, higher is better)")
    ax.set_title(title)
    if len(series) > 1:
        ax.legend()
    ax.set_xticks(sorted({k for vals in series.values() for k in vals}))
    if save_as:
        save_figure(ax, save_as)
    return ax


ENTITY_COLORS = {"PERSON": "#1f77b4", "ORG": "#ff7f0e", "GPE": "#2ca02c", "LOC": "#17becf",
                 "FAC": "#8c564b", "EVENT": "#d62728", "PRODUCT": "#9467bd"}


def _knowledge_subgraph(graph, max_nodes, center, min_weight):
    """The part of the graph to draw, plus the entities left out for having no links."""
    import networkx as nx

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
    # use article counts only for drawing; spread nodes out more on bigger charts
    pos = nx.spring_layout(sub, k=2.5 / max(len(sub), 1) ** 0.5, seed=42, weight=None,
                           iterations=200) if len(sub) else {}
    return sub, pos, dropped


def plot_knowledge_graph(graph, max_nodes=40, center=None, min_weight=2, ax=None, title=None,
                         interactive=False, save_as=None):
    """Draw the most-mentioned part of a knowledge graph.

    Node size = number of articles, color = entity type, line thickness = number
    of articles the two share. Relationship edges (with a found relation) are drawn dark.

    Args:
        graph: Output of EntityRelationshipMapper.build_knowledge_graph().
        max_nodes: How many entities to show (the most-mentioned ones).
        center: Optional entity name: show it and its closest neighbours instead.
        min_weight: Hide co-occurrence lines shared by fewer articles than this
            (relationship lines are always shown).
        interactive: return a plotly figure instead - hover over an entity to see
            its type, article count and the relationships found for it.
        save_as: file name (no extension) to save in data/results/.
    """
    import networkx as nx
    from matplotlib.lines import Line2D

    sub, pos, dropped = _knowledge_subgraph(graph, max_nodes, center, min_weight)
    title = title or (f"Knowledge graph around {center}" if center
                      else f"Knowledge graph: {len(sub)} most-mentioned entities")
    if interactive:
        fig = _knowledge_graph_plotly(sub, pos, title, dropped, min_weight)
        if save_as:
            save_figure(fig, save_as)
        return fig

    if ax is None:
        _, ax = plt.subplots(figsize=(13, 9))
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
    ax.set_title(title)
    if dropped:
        ax.text(0.0, -0.02, f"Not shown (no links of {min_weight}+ shared articles): "
                + ", ".join(dropped[:12]) + ("..." if len(dropped) > 12 else ""),
                transform=ax.transAxes, fontsize=8, color="gray", va="top")
    ax.axis("off")
    if save_as:
        save_figure(ax, save_as)
    return ax


def _knowledge_graph_plotly(sub, pos, title, dropped, min_weight):
    import plotly.graph_objects as go

    fig = go.Figure()
    heaviest = max([d["weight"] for _, _, d in sub.edges(data=True)] + [1])
    # Lines: one trace per line so thickness can vary; hover the middle point for details
    mid_x, mid_y, mid_text = [], [], []
    for a, b, d in sub.edges(data=True):
        (x0, y0), (x1, y1) = pos[a], pos[b]
        related = bool(d["relations"])
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines", hoverinfo="skip", showlegend=False,
            line=dict(color="black" if related else "rgba(128,128,128,0.35)",
                      width=1.5 if related else 0.5 + 5 * d["weight"] / heaviest)))
        mid_x.append((x0 + x1) / 2)
        mid_y.append((y0 + y1) / 2)
        rel = f"<br>relationships: {', '.join(list(d['relations'])[:5])}" if related else ""
        mid_text.append(f"{a} - {b}<br>shared articles: {d['weight']}{rel}")
    fig.add_trace(go.Scatter(x=mid_x, y=mid_y, mode="markers", marker=dict(size=6, opacity=0),
                             hovertext=mid_text, hoverinfo="text", showlegend=False))
    # Entities: one trace per type, for the legend
    most = max([sub.nodes[n].get("articles", 1) for n in sub.nodes] + [1])
    for label in sorted({sub.nodes[n].get("label") for n in sub.nodes}, key=str):
        nodes = [n for n in sub.nodes if sub.nodes[n].get("label") == label]
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in nodes], y=[pos[n][1] for n in nodes], mode="markers+text",
            name=str(label), text=nodes, textposition="top center", textfont=dict(size=10),
            marker=dict(size=[12 + 45 * sub.nodes[n].get("articles", 1) / most for n in nodes],
                        color=ENTITY_COLORS.get(label, "#7f7f7f"), opacity=0.85,
                        line=dict(color="white", width=1)),
            hovertext=[f"<b>{n}</b> ({label})<br>articles: {sub.nodes[n].get('articles', 0)}"
                       f"<br>linked to {sub.degree(n)} shown entities" for n in nodes],
            hoverinfo="text"))
    note = (f"Not shown (no links of {min_weight}+ shared articles): " + ", ".join(dropped[:12])
            + ("..." if len(dropped) > 12 else "")) if dropped else ""
    fig.update_layout(title=title, template="plotly_white", hovermode="closest",
                      xaxis=dict(visible=False), yaxis=dict(visible=False),
                      legend_title="Entity type (black line = relationship found)",
                      height=750, margin=dict(b=60))
    if note:
        fig.add_annotation(text=note, xref="paper", yref="paper", x=0, y=-0.05, showarrow=False,
                           font=dict(size=10, color="gray"), xanchor="left")
    return fig
