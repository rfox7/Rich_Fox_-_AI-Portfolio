"""Tests for topic modeling (Module A): LDA/NMF, topic names, coherence, trends, clusters, chart."""

import numpy as np
import pandas as pd
import pytest

from src.analysis.topic_modeler import TopicModeler, suggest_topic_name
from src.utils.evaluation import topic_coherence, topic_diversity


def test_invalid_method_rejected():
    with pytest.raises(ValueError):
        TopicModeler(method="kmeans")


def test_topic_diversity():
    assert topic_diversity([["a", "b"], ["c", "d"]]) == 1.0
    assert topic_diversity([["a", "b"], ["a", "b"]]) == 0.5


def test_fit_transform_shape(sample_df):
    model = TopicModeler(n_topics=2)
    matrix = model.fit_transform(sample_df["content"])
    assert matrix.shape == (len(sample_df), 2)


def test_topic_words(sample_df):
    model = TopicModeler(n_topics=2)
    model.fit_transform(sample_df["content"])
    assert len(model.get_topic_words(0, n_words=5)) == 5


# ---------------------------------------------------------------------------
# A corpus with three clear themes, so topics are predictable
# ---------------------------------------------------------------------------
THEMES = {
    "Sport": "team match win player goal football league club season coach",
    "Business": "market share profit company bank economy growth price stock investor",
    "Politics": "election party vote minister government campaign labour policy parliament tory",
}


@pytest.fixture
def themed():
    rng = np.random.default_rng(0)
    rows = []
    for i in range(90):
        cat = list(THEMES)[i % 3]
        words = rng.choice(THEMES[cat].split(), size=25).tolist() + ["said", "year"] * 3
        rows.append({"content": " ".join(words), "category": cat,
                     "date": pd.Timestamp("2016-01-01", tz="UTC") + pd.Timedelta(days=int(i))})
    return pd.DataFrame(rows)


@pytest.mark.parametrize("method", ["lda", "nmf"])
def test_themes_found_and_named(themed, method):
    model = TopicModeler(n_topics=3, method=method)
    model.fit_transform(themed["content"])
    words = model.all_topic_words(5)
    assert all("said" not in w and "year" not in w for w in words)      # news filler removed
    names = set(model.get_topic_names().values())
    assert {n.split(":")[0] for n in names} == {"Sport", "Economy & business", "Politics"}
    table = model.topics_table()
    assert list(table.columns) == ["name", "top_words", "articles", "share"]
    assert table["articles"].sum() == len(themed)


def test_suggest_and_set_names(themed):
    assert suggest_topic_name(["film", "award", "oscar"]) == "Film & TV: film, award"
    assert suggest_topic_name(["kenteris", "greek", "xyz"]) == "kenteris, greek, xyz"
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    model.set_topic_names({0: "My topic"})
    assert model.get_topic_names()[0] == "My topic"


def test_article_topics_sum_to_one(themed):
    model = TopicModeler(n_topics=3, method="lda")
    model.fit_transform(themed["content"])
    dist = model.get_article_topics("election vote party minister")
    assert sum(dist.values()) == pytest.approx(1, abs=1e-3)
    best = next(iter(dist))
    assert model.get_topic_names()[best].startswith("Politics")


def test_topic_coherence_function():
    texts = [["bank", "market", "profit"], ["bank", "market", "stock"], ["goal", "team", "match"],
             ["goal", "team", "league"]] * 5
    good = topic_coherence([["bank", "market"], ["goal", "team"]], texts)
    mixed = topic_coherence([["bank", "goal"], ["market", "team"]], texts)
    assert good > mixed
    with pytest.raises(ValueError):
        topic_coherence([["zzz", "yyy"]], texts)


def test_find_optimal_topics(themed):
    model = TopicModeler(method="nmf")
    result = model.find_optimal_topics(themed["content"], topic_range=range(2, 6))
    assert set(result["scores"]) == {2, 3, 4, 5}
    assert result["best_n_topics"] in result["scores"]
    assert all(0 <= v <= 1 for v in result["scores"].values())
    assert model.coherence_scores == result["scores"]
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    assert 0 < model.coherence(themed["content"]) <= 1


def test_track_topic_trends(themed):
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    trends = model.track_topic_trends(themed, freq="M")
    assert list(trends.index.strftime("%Y-%m")) == ["2016-01", "2016-02", "2016-03"]
    assert trends.sum(axis=1).round(6).eq(1).all()                    # shares per month add to 1
    assert set(trends.columns) == set(model.get_topic_names().values())
    weekly = model.track_topic_trends(themed, freq="W", min_articles=7, named=False)
    assert list(weekly.columns) == ["topic_0", "topic_1", "topic_2"]
    assert all(n >= 7 for n in weekly.attrs["n_articles"].values())
    with pytest.raises(ValueError):
        model.track_topic_trends(themed.head(10))                     # not the fitted rows


def test_trends_work_with_the_chart(themed, tmp_path, monkeypatch):
    pytest.importorskip("plotly")
    from config import settings
    from src.utils.visualization import plot_topic_trends
    monkeypatch.setattr(settings, "RESULTS_DIR", tmp_path)
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    raw = model.track_topic_trends(themed, freq="M", named=False)
    fig = plot_topic_trends(raw, topic_labels=model.get_topic_names(), interactive=True)
    assert {t.name for t in fig.data} == set(model.get_topic_names().values())
    assert list(fig.data[0].x) == ["2016-01", "2016-02", "2016-03"]          # months shown as months


def test_cluster_articles_match_categories(themed):
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    clusters = model.cluster_articles()
    assert len(clusters) == len(themed) and set(clusters) == {0, 1, 2}
    km = model.cluster_articles(use_kmeans=True)
    assert len(set(km)) == 3
    scores = model.compare_clusters(themed["category"])
    assert scores["purity"] == 1.0 and scores["adjusted_rand"] == 1.0
    assert scores["crosstab"].to_numpy().sum() == len(themed)


def test_visualize_topics_small_html(themed, tmp_path):
    pytest.importorskip("plotly")
    model = TopicModeler(n_topics=3, method="nmf")
    model.fit_transform(themed["content"])
    path = model.visualize_topics(tmp_path / "topics.html")
    text = open(path, encoding="utf-8").read()
    assert "Politics" in text and "cdn.plot.ly" in text
    assert len(text) < 100_000                                       # plotly.js not embedded


def test_not_fitted_errors():
    model = TopicModeler(n_topics=2)
    with pytest.raises(RuntimeError):
        model.get_topic_words(0)
    with pytest.raises(RuntimeError):
        model.track_topic_trends(pd.DataFrame({"date": []}))
