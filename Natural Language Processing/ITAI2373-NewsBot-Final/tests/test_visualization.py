"""Tests for the charts in src/utils/visualization.py (matplotlib and plotly versions)."""

import matplotlib
matplotlib.use("Agg")  # no screen needed

import matplotlib.pyplot as plt  # noqa: E402
import networkx as nx  # noqa: E402
import pandas as pd  # noqa: E402
import pytest  # noqa: E402

from config import settings  # noqa: E402
from src.utils.visualization import (plot_knowledge_graph, plot_sentiment_timeline,  # noqa: E402
                                     plot_topic_coherence, plot_topic_trends, save_figure)

plotly = pytest.importorskip("plotly")


@pytest.fixture(autouse=True)
def results_dir(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "RESULTS_DIR", tmp_path)
    yield tmp_path
    plt.close("all")


@pytest.fixture
def timeline():
    return pd.DataFrame({
        "period": [f"2016-{m:02d}" for m in range(1, 7)],
        "n_articles": [40, 38, 41, 39, 42, 40],
        "avg_compound": [0.1, 0.12, -0.3, 0.11, 0.09, 0.1],
        "anomaly": [False, False, True, False, False, False],
        "z_score": [0.3, 0.5, -2.1, 0.4, 0.2, 0.3],
    })


@pytest.fixture
def wide_topics():
    return pd.DataFrame({0: [0.2, 0.3, 0.5], 1: [0.6, 0.5, 0.3], 2: [0.2, 0.2, 0.2]},
                        index=["2016-01", "2016-02", "2016-03"])


@pytest.fixture
def graph():
    g = nx.Graph()
    for name, label, n in [("Donald Trump", "PERSON", 20), ("Hillary Clinton", "PERSON", 12),
                           ("United States", "GPE", 30), ("FBI", "ORG", 6), ("Lonely Co", "ORG", 3)]:
        g.add_node(name, label=label, articles=n)
    g.add_edge("Donald Trump", "Hillary Clinton", weight=8, relations=["attack"])
    g.add_edge("Donald Trump", "United States", weight=10, relations=[])
    g.add_edge("Hillary Clinton", "FBI", weight=3, relations=["investigate"])
    g.add_edge("FBI", "United States", weight=2, relations=[])
    g.add_edge("Lonely Co", "FBI", weight=1, relations=[])          # too weak - dropped
    return g


def test_save_figure_png_and_html(results_dir):
    _, ax = plt.subplots()
    assert save_figure(ax, "chart").name == "chart.png"
    import plotly.graph_objects as go
    path = save_figure(go.Figure(), "chart.html")
    assert path == results_dir / "chart.html" and path.exists()
    assert path.stat().st_size < 50_000          # plotly.js loaded from the internet, not embedded


def test_sentiment_timeline_both_versions(timeline, results_dir):
    ax = plot_sentiment_timeline(timeline, save_as="tone")
    assert (results_dir / "tone.png").exists()
    assert any("unusual" in t.get_text() for t in ax.get_legend().get_texts())
    fig = plot_sentiment_timeline(timeline, interactive=True, save_as="tone")
    assert (results_dir / "tone.html").exists()
    names = [t.name for t in fig.data]
    assert "avg_compound" in names and any("unusual" in n for n in names)


def test_sentiment_timeline_groups(timeline):
    df = pd.concat([timeline.assign(cat="Tech"), timeline.assign(cat="Sport")])
    fig = plot_sentiment_timeline(df.drop(columns="anomaly"), group_col="cat", interactive=True)
    assert {t.name for t in fig.data} == {"Tech", "Sport"}


def test_topic_trends_wide_with_labels(wide_topics, results_dir):
    ax = plot_topic_trends(wide_topics, topic_labels=["elections", "football", "markets"],
                           save_as="topics")
    assert (results_dir / "topics.png").exists()
    assert [t.get_text() for t in ax.get_legend().get_texts()] == ["elections", "football", "markets"]
    fig = plot_topic_trends(wide_topics, topic_labels={0: "elections"}, interactive=True)
    assert [t.name for t in fig.data] == ["elections", "1", "2"]
    assert all(t.stackgroup == "one" for t in fig.data)
    # shares add up to 100% in every period
    totals = [sum(t.y[i] for t in fig.data) for i in range(3)]
    assert totals == pytest.approx([1, 1, 1])


def test_topic_trends_long_format_line_and_top_n():
    long = pd.DataFrame({"period": ["W1", "W1", "W2", "W2"], "topic": ["a", "b", "a", "b"],
                         "weight": [0.1, 0.4, 0.3, 0.5]})
    fig = plot_topic_trends(long, kind="line", top_n=1, interactive=True)
    assert [t.name for t in fig.data] == ["b"] and list(fig.data[0].y) == [0.4, 0.5]
    wide = pd.DataFrame({"period": ["W2", "W1"], "x": [2.0, 1.0]})      # period column, unsorted
    fig = plot_topic_trends(wide, kind="line", interactive=True)
    assert list(fig.data[0].x) == ["W1", "W2"]
    with pytest.raises(ValueError):
        plot_topic_trends(long, kind="pie")
    with pytest.raises(ValueError):
        plot_topic_trends(pd.DataFrame())


def test_knowledge_graph_both_versions(graph, results_dir):
    ax = plot_knowledge_graph(graph, max_nodes=5, min_weight=2, save_as="graph")
    assert (results_dir / "graph.png").exists()
    assert any("Lonely Co" in t.get_text() for t in ax.texts)          # listed as not shown
    fig = plot_knowledge_graph(graph, max_nodes=5, min_weight=2, interactive=True, save_as="graph")
    assert (results_dir / "graph.html").exists()
    shown = {n for t in fig.data if t.mode == "markers+text" for n in t.text}
    assert shown == {"Donald Trump", "Hillary Clinton", "United States", "FBI"}
    hover = " ".join(h for t in fig.data if t.hovertext is not None for h in t.hovertext)
    assert "relationships: attack" in hover and "articles: 20" in hover


def test_knowledge_graph_center(graph):
    fig = plot_knowledge_graph(graph, center="FBI", max_nodes=3, min_weight=1, interactive=True)
    shown = {n for t in fig.data if t.mode == "markers+text" for n in t.text}
    assert "FBI" in shown and len(shown) == 3
    assert fig.layout.title.text == "Knowledge graph around FBI"


def test_topic_coherence_chart(results_dir):
    scores = {"NMF": {5: 0.80, 6: 0.82, 7: 0.79}, "LDA": {5: 0.71, 6: 0.68, 7: 0.67}}
    ax = plot_topic_coherence(scores, save_as="coherence")
    assert (results_dir / "coherence.png").exists()
    assert any("best: 6" in t.get_text() for t in ax.texts) and any("best: 5" in t.get_text() for t in ax.texts)
    fig = plot_topic_coherence({5: 0.5, 6: 0.6}, best=6, interactive=True)
    assert any("best" in (t.name or "") and list(t.x) == [6] for t in fig.data)
