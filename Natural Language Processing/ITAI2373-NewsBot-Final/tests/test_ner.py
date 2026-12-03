"""Tests for relationship extraction and the knowledge graph (need spaCy's en_core_web_sm)."""

import pytest

spacy = pytest.importorskip("spacy")
pytest.importorskip("networkx")

from src.analysis.ner_extractor import EntityRelationshipMapper  # noqa: E402

ARTICLES = [
    "Apple CEO Tim Cook met with Donald Trump at the White House. Trump praised Apple.",
    "Donald Trump criticized China over trade. Trump spoke with Xi Jinping.",
    "Microsoft acquired LinkedIn. Satya Nadella said Microsoft will keep LinkedIn independent.",
    "Satya Nadella met Tim Cook in California. Apple and Microsoft discussed China.",
    "Vladimir Putin met Xi Jinping in Beijing. Russia and China signed a deal.",
    "Arsene Wenger praised Arsenal after the win over Chelsea.",
]


@pytest.fixture(scope="module")
def mapper():
    try:
        return EntityRelationshipMapper()
    except OSError:
        pytest.skip("spaCy model en_core_web_sm not installed")


def _triples(results):
    return {(r["source"], r["relation"], r["target"]) for r in results}


def test_active_and_passive_give_the_same_relationship(mapper):
    assert ("Microsoft", "acquire", "LinkedIn") in _triples(
        mapper.extract_relationships("Microsoft acquired LinkedIn for $26 billion."))
    assert ("Microsoft", "acquire", "LinkedIn") in _triples(
        mapper.extract_relationships("LinkedIn was acquired by Microsoft in 2016."))


def test_job_titles(mapper):
    assert ("Tim Cook", "chief executive of", "Apple") in _triples(
        mapper.extract_relationships("Tim Cook, chief executive of Apple, announced the iPhone."))
    assert ("Tim Cook", "ceo of", "Apple") in _triples(
        mapper.extract_relationships("Apple CEO Tim Cook met with Donald Trump."))


def test_lists_and_prepositions(mapper):
    triples = _triples(mapper.extract_relationships("Angela Merkel visited Paris and Brussels."))
    assert {("Angela Merkel", "visit", "Paris"), ("Angela Merkel", "visit", "Brussels")} <= triples
    assert mapper.extract_relationships("") == []


def test_knowledge_graph_nodes_edges_and_name_merging(mapper):
    graph = mapper.build_knowledge_graph(ARTICLES, min_mentions=1)
    assert "Trump" not in graph and "Donald Trump" in graph          # surname merged
    assert graph.nodes["Donald Trump"]["articles"] == 2
    # article 1 says both "Donald Trump" and "Trump" next to Apple: still one article
    assert graph["Donald Trump"]["Apple"]["weight"] == 1
    assert "meet with" in graph["Tim Cook"]["Donald Trump"]["relations"]
    assert len(mapper.relationships) > 0


def test_find_entity_connections(mapper):
    graph = mapper.build_knowledge_graph(ARTICLES, min_mentions=1)
    direct = mapper.find_entity_connections(graph, "tim cook", "Trump")
    assert direct["hops"] == 1 and "meet with" in direct["steps"][0]["relations"]
    chain = mapper.find_entity_connections(graph, "LinkedIn", "Vladimir Putin")
    assert chain["path"][0] == "LinkedIn" and chain["path"][-1] == "Vladimir Putin"
    assert mapper.find_entity_connections(graph, "Tim Cook", "Arsenal") is None   # not linked
    with pytest.raises(ValueError, match="Tim Cook"):
        mapper.find_entity_connections(graph, "Tim Cok", "Apple")             # suggests a fix
