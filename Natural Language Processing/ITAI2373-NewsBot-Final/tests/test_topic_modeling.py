"""Tests for topic modeling. Remove the skip marks as each method is built."""

import pytest

from src.analysis.topic_modeler import TopicModeler
from src.utils.evaluation import topic_diversity


def test_invalid_method_rejected():
    with pytest.raises(ValueError):
        TopicModeler(method="kmeans")


def test_topic_diversity():
    assert topic_diversity([["a", "b"], ["c", "d"]]) == 1.0
    assert topic_diversity([["a", "b"], ["a", "b"]]) == 0.5


@pytest.mark.skip(reason="TODO: enable once TopicModeler.fit_transform is implemented")
def test_fit_transform_shape(sample_df):
    model = TopicModeler(n_topics=2)
    matrix = model.fit_transform(sample_df["content"])
    assert matrix.shape == (len(sample_df), 2)


@pytest.mark.skip(reason="TODO: enable once TopicModeler.get_topic_words is implemented")
def test_topic_words(sample_df):
    model = TopicModeler(n_topics=2)
    model.fit_transform(sample_df["content"])
    assert len(model.get_topic_words(0, n_words=5)) == 5
