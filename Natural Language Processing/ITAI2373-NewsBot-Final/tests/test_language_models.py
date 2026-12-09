"""Tests for Module B - summaries, ROUGE, semantic search, query expansion, enhancement.

The real models (BART ~1.6 GB, MiniLM ~90 MB) aren't downloaded here: small
stand-ins with the same methods are used instead, so these run fast and offline.
"""

import zipfile

import numpy as np
import pandas as pd
import pytest

from config import settings
from src.language_models.embeddings import SemanticSearchEngine
from src.language_models.generator import ContentEnhancer
from src.language_models.summarizer import IntelligentSummarizer, split_sentences
from src.utils.evaluation import rouge_scores, rouge_table

ARTICLE = (
    "The central bank raised interest rates on Tuesday to fight rising inflation. "
    "It was the third rate rise this year. "
    "The weather in London was mild. "
    "Economists said higher rates could slow economic growth and hurt house prices. "
    "Shares in banks rose after the inflation announcement. "
    "A local cat show was cancelled."
)


# ---------------------------------------------------------------------------
# Stand-in embedding model: words in the same group get similar vectors
# ---------------------------------------------------------------------------
GROUPS = {
    "econ": ["economy", "economic", "economies", "inflation", "growth", "gdp", "recession",
             "bank", "rates", "prices"],
    "sport": ["football", "match", "goal", "league", "club", "striker"],
    "tech": ["phone", "software", "internet", "computer", "broadband"],
}
WORD_GROUP = {w: g for g, words in GROUPS.items() for w in words}
GROUP_DIM = {g: i for i, g in enumerate(GROUPS)}
DIM = 32


class FakeEncoder:
    """Mimics SentenceTransformer.encode with a bag-of-words model."""

    def __init__(self):
        self.calls = 0

    @staticmethod
    def _word_vec(word):
        v = np.zeros(DIM, dtype=np.float32)
        rng = np.random.default_rng(abs(hash(word)) % (2 ** 32))
        v[len(GROUPS):] = rng.normal(0, 0.15, DIM - len(GROUPS))
        if word in WORD_GROUP:
            v[GROUP_DIM[WORD_GROUP[word]]] = 1.0
        return v

    def encode(self, texts, batch_size=32, normalize_embeddings=True, convert_to_numpy=True,
               show_progress_bar=False):
        self.calls += 1
        out = []
        for t in texts:
            words = [w.strip(".,").lower() for w in str(t).split()] or ["empty"]
            v = sum(self._word_vec(w) for w in words)
            out.append(v / (np.linalg.norm(v) or 1))
        return np.array(out)


CORPUS = pd.DataFrame({
    "title": ["Inflation hits high", "Growth slows", "Economy report", "Cup final",
              "League win", "New phone", "Broadband boom", "Economy report copy"],
    "category": ["Business", "Business", "Business", "Sport", "Sport", "Tech", "Tech", "Business"],
    "content": [
        "inflation rose as prices climbed and the bank raised rates",
        "growth slowed and gdp fell close to recession",
        "the economy and economic outlook worried the bank",
        "the striker scored a goal as the club won the match",
        "the football club won the league after a late goal",
        "a new phone with faster software went on sale",
        "broadband and internet use grew as computer sales rose",
        "the economy and economic outlook worried the bank",  # duplicate of row 2
    ],
})


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "PROCESSED_DATA_DIR", tmp_path)
    eng = SemanticSearchEngine(model=FakeEncoder())
    eng.encode_documents(CORPUS["content"], documents=CORPUS, cache_name="test",
                         show_progress_bar=False)
    return eng


# ---------------------------------------------------------------------------
# Summaries
# ---------------------------------------------------------------------------
def test_split_sentences():
    assert len(split_sentences(ARTICLE)) == 6
    assert split_sentences("") == []


def test_extractive_keeps_top_sentences_in_order():
    summ = IntelligentSummarizer(use_transformer=False)
    summary = summ.summarize_extractive(ARTICLE, n_sentences=3)
    picked = split_sentences(summary)
    assert len(picked) == 3
    sentences = split_sentences(ARTICLE)
    positions = [sentences.index(s) for s in picked]
    assert positions == sorted(positions)          # original order kept
    assert "cat show" not in summary                # filler left out
    assert summ.last_method == "extractive"


def test_extractive_short_text_returned_whole():
    summ = IntelligentSummarizer(use_transformer=False)
    assert summ.summarize_extractive("Only one sentence here.", 3) == "Only one sentence here."


def test_bart_falls_back_to_extractive_sizes():
    summ = IntelligentSummarizer(use_transformer=False)
    assert len(split_sentences(summ.summarize_article(ARTICLE, "brief"))) == 1
    assert len(split_sentences(summ.summarize_article(ARTICLE, "detailed"))) == 5
    with pytest.raises(ValueError):
        summ.summarize_article(ARTICLE, "tiny")


def test_failed_model_load_falls_back(monkeypatch):
    summ = IntelligentSummarizer(model_name="no-such/model-anywhere")
    import builtins
    real_import = builtins.__import__

    def no_transformers(name, *args, **kwargs):
        if name == "transformers":
            raise ImportError("not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_transformers)
    assert summ.summarize_article(ARTICLE, "balanced")
    assert summ.last_method == "extractive" and summ.use_transformer is False


def test_bart_path_and_multi_article(monkeypatch):
    summ = IntelligentSummarizer()
    summ.model = object()  # pretend BART is loaded
    calls = []

    def fake_generate(texts, min_new, max_new, batch_size):
        calls.append((len(texts), min_new, max_new))
        return [f"Summary {i}. Extra sentence." for i in range(len(texts))]

    monkeypatch.setattr(summ, "_generate", fake_generate)
    assert summ.summarize_article(ARTICLE, "brief") == "Summary 0. Extra sentence."
    assert summ.last_method == "bart"
    assert summ.generate_headline(ARTICLE) == "Summary 0"

    multi = summ.summarize_multiple_articles([ARTICLE, "Football news. The club won.", ARTICLE])
    assert multi.startswith("Summary")
    assert calls[-2][0] == 3 and calls[-1][0] == 1   # 3 briefs, then 1 combined summary
    assert "None of the" in summ.summarize_multiple_articles([ARTICLE], focus_topic="volcano")


def test_headline_fallback_is_short():
    summ = IntelligentSummarizer(use_transformer=False)
    assert 0 < len(summ.generate_headline(ARTICLE).split()) <= 12


# ---------------------------------------------------------------------------
# ROUGE
# ---------------------------------------------------------------------------
def test_rouge_scores():
    same = rouge_scores("the bank raised rates", "the bank raised rates")
    assert same == {"rouge1": 1.0, "rouge2": 1.0, "rougeL": 1.0}
    none = rouge_scores("the bank raised rates", "football club won")
    assert none["rouge1"] == 0.0
    detail = rouge_scores("the bank raised rates", "the bank cut rates", detail=True)
    assert set(detail["rouge1"]) == {"precision", "recall", "f1"}
    assert rouge_scores("rates rising", "rate rises")["rouge1"] == 1.0  # stemming


def test_rouge_table():
    refs = ["the bank raised rates", "the club won the cup"]
    table = rouge_table(refs, {"good": refs, "bad": ["cats and dogs", "sunny weather"]})
    assert table.loc["good", "rouge1"] == 1.0
    assert table.loc["bad", "rouge1"] < table.loc["good", "rouge1"]
    assert "avg_words" in table.columns
    with pytest.raises(ValueError):
        rouge_table(refs, {"short": ["one"]})


# ---------------------------------------------------------------------------
# Reference-summary loader
# ---------------------------------------------------------------------------
def test_load_bbc_summary_dataset_zip(tmp_path):
    from src.data_processing.data_validator import load_bbc_summary_dataset

    zpath = tmp_path / "bbc.zip"
    with zipfile.ZipFile(zpath, "w") as zf:
        for root in ("BBC News Summary", "bbc news summary/BBC News Summary"):  # two copies
            zf.writestr(f"{root}/News Articles/business/001.txt",
                        "Bank raises rates\n\nThe bank raised rates. Prices rose.\n\nShares fell.")
            zf.writestr(f"{root}/Summaries/business/001.txt", "The bank raised rates.Shares fell.")
            zf.writestr(f"{root}/News Articles/sport/002.txt", "Club wins\n\nThe club won the cup.")
    df = load_bbc_summary_dataset(zpath)
    assert len(df) == 1                       # duplicates merged; sport has no summary
    row = df.iloc[0]
    assert row["title"] == "Bank raises rates" and row["category"] == "Business"
    assert row["content"] == "The bank raised rates. Prices rose. Shares fell."
    assert row["reference"] == "The bank raised rates. Shares fell."   # glued sentences fixed


def test_load_bbc_summary_missing_file(tmp_path):
    from src.data_processing.data_validator import load_bbc_summary_dataset
    with pytest.raises(FileNotFoundError):
        load_bbc_summary_dataset(tmp_path / "missing.zip")


# ---------------------------------------------------------------------------
# Semantic search
# ---------------------------------------------------------------------------
def test_encode_documents_caches(engine, tmp_path):
    assert engine.doc_embeddings.shape == (len(CORPUS), DIM)
    assert (tmp_path / "embeddings_test.npz").exists()
    again = SemanticSearchEngine(model=FakeEncoder())
    again.encode_documents(CORPUS["content"], documents=CORPUS, cache_name="test",
                           show_progress_bar=False)
    assert again.model.calls == 0                                   # loaded, not re-encoded
    assert np.allclose(again.doc_embeddings, engine.doc_embeddings)
    changed = SemanticSearchEngine(model=FakeEncoder())
    changed.encode_documents(list(CORPUS["content"][:3]), cache_name="test", show_progress_bar=False)
    assert changed.model.calls == 1                                 # different texts -> re-encoded


def test_semantic_search_finds_meaning_and_skips_duplicates(engine):
    results = engine.semantic_search("recession worries", top_k=4)
    assert results[0]["category"] == "Business"
    assert {r["rank"] for r in results} == {1, 2, 3, 4}
    indexes = [r["index"] for r in results]
    assert not (2 in indexes and 7 in indexes)                      # copy skipped
    assert "snippet" in results[0] and "title" in results[0]


def test_find_similar_articles_excludes_itself_and_copies(engine):
    similar = engine.find_similar_articles(2, top_k=3)
    indexes = [r["index"] for r in similar]
    assert 2 not in indexes and 7 not in indexes
    assert similar[0]["category"] == "Business"
    with pytest.raises(IndexError):
        engine.find_similar_articles(99)


def test_search_needs_encoding_first():
    with pytest.raises(RuntimeError):
        SemanticSearchEngine(model=FakeEncoder()).semantic_search("anything")


# ---------------------------------------------------------------------------
# Query expansion
# ---------------------------------------------------------------------------
def test_expand_query_embedding_adds_related_not_variants(engine):
    expanded = engine.expand_query("economy", n_terms=3, method="embedding")
    added = engine.last_expansion["embedding"]
    assert expanded.startswith("economy ") and len(added) == 3
    assert "economic" not in added and "economies" not in added    # spelling variants skipped
    assert all(WORD_GROUP.get(w) == "econ" for w in added)


def test_expand_query_wordnet_only_uses_corpus_words(engine):
    engine.expand_query("economy", method="embedding")              # builds the vocabulary
    engine.expand_query("rise", n_terms=5, method="wordnet")
    assert all(w in set(engine.vocab) for w in engine.last_expansion["wordnet"])
    with pytest.raises(ValueError):
        engine.expand_query("economy", method="magic")


def test_expansion_skips_variants_of_added_words(engine):
    engine.expand_query("economy", n_terms=5, method="embedding")
    added = engine.last_expansion["embedding"]
    assert not ("rates" in added and "rate" in added)
    for i, w in enumerate(added):
        assert not engine._same_root(w, added[:i])


def test_expanded_search_keeps_query_words_heavier(engine):
    from config import settings as s
    plain = engine.keyword_search("economy", top_k=3)
    expanded = engine.keyword_search("economy", top_k=8, expand=True)
    assert expanded[0]["index"] in {r["index"] for r in plain}     # exact matches still on top
    assert len(expanded) > len(plain)                               # but more articles found
    assert s.ORIGINAL_QUERY_WEIGHT > 1
    sem = engine.semantic_search("economy", top_k=3, expand=True)
    assert sem[0]["category"] == "Business"


def test_keyword_search_vs_expansion(engine):
    plain = engine.keyword_search("economy", top_k=5)
    assert {r["index"] for r in plain} <= {2, 7}                    # only exact-word matches
    expanded = engine.keyword_search(engine.expand_query("economy", method="embedding"), top_k=5)
    assert len({r["index"] for r in expanded} - {2, 7}) >= 1        # finds inflation/growth articles


# ---------------------------------------------------------------------------
# Enhancement and insights
# ---------------------------------------------------------------------------
class FakeEntityMapper:
    def extract_entities(self, text):
        return [{"text": "the bank", "label": "ORG"}, {"text": "Bank", "label": "ORG"},
                {"text": "London", "label": "GPE"}, {"text": "Tuesday", "label": "DATE"}]

    @staticmethod
    def canonical_name(text):
        return text.replace("the ", "").capitalize()


def test_enhance_article(engine):
    from src.analysis.sentiment_analyzer import SentimentEvolutionTracker

    enh = ContentEnhancer(entity_mapper=FakeEntityMapper(), search_engine=engine,
                          sentiment=SentimentEvolutionTracker(),
                          summarizer=IntelligentSummarizer(use_transformer=False))
    out = enh.enhance_article(CORPUS["content"][0], title="Inflation hits high", article_index=0)
    assert out["category"] == "Business"                           # taken from the corpus row
    assert len(out["related_articles"]) == 3
    assert 0 not in [r["index"] for r in out["related_articles"]]
    assert "category_average" in out["tone"] and 0 <= out["tone"]["more_positive_than"] <= 1
    names = [e["name"] for e in out["entities"]]
    assert names[0] == "Bank" and "Tuesday" not in names           # DATE isn't a key entity
    assert out["entities"][0]["mentions"] == 2
    assert out["entities"][0]["corpus_articles"] >= 2
    assert out["headline"] and out["summary"]
    assert any("Related coverage" in n for n in out["notes"])


class PeopleMapper:
    """Stand-in for spaCy on a story about the Howards and Liam Fox."""
    ENTS = [("Sandra Howard", "PERSON"), ("Mrs Howard", "PERSON"), ("Sandra", "PERSON"),
            ("Michael Howard", "PERSON"), ("Mr Howard", "PERSON"), ("Liam Fox", "PERSON"),
            ("Fox", "PERSON"), ("Fox", "PERSON"), ("Lord of the Rings", "WORK_OF_ART"),
            ("Lord Falconer", "PERSON")]

    def extract_entities(self, text):
        return [{"text": t, "label": l} for t, l in self.ENTS]

    @staticmethod
    def canonical_name(text):
        return text


def test_key_entities_titles_and_short_names():
    enh = ContentEnhancer(entity_mapper=PeopleMapper())
    found = {name: k for name, _, k in enh._key_entities("story", n=10)}
    assert found["Liam Fox"] == 3                  # "Fox" x2 merged into the only full match
    assert found["Sandra Howard"] == 2             # "Sandra" merged
    assert found["Howard"] == 2                    # Mr/Mrs Howard: two full names match -> kept apart
    assert "Falconer" in found and "Mrs Howard" not in found
    assert "Fox" not in found and "Sandra" not in found


def test_wikipedia_skips_one_word_people(monkeypatch):
    enh = ContentEnhancer()
    monkeypatch.setattr(ContentEnhancer, "wikipedia_summary",
                        staticmethod(lambda name, **kw: "Foxes are small mammals."))
    summary, note = enh._wikipedia_background("Fox", "PERSON", "Liam Fox said...")
    assert summary is None and "one-word" in note
    summary, note = enh._wikipedia_background("Liam Fox", "PERSON", "Liam Fox said...")
    assert summary == "Foxes are small mammals." and note == "ok"   # no engine -> not checked


def test_wikipedia_rejects_unrelated_page(monkeypatch, engine):
    enh = ContentEnhancer(search_engine=engine)
    monkeypatch.setattr(ContentEnhancer, "wikipedia_summary",
                        staticmethod(lambda name, **kw: "football club league goal striker match"))
    summary, note = enh._wikipedia_background("Bank Group", "ORG",
                                              "inflation rose as the bank raised rates and prices")
    assert summary is None and "unrelated" in note


def test_enhance_article_without_helpers():
    out = ContentEnhancer().enhance_article("Some text.", category="Tech")
    assert out["category"] == "Tech" and out["notes"] == []


def test_generate_insights():
    df = pd.DataFrame({
        "title": [f"t{i}" for i in range(12)],
        "category": ["Politics"] * 6 + ["Sport"] * 6,
        "compound": [-0.3, -0.2, -0.1, 0.0, -0.4, 0.1, 0.3, 0.2, 0.4, 0.1, 0.0, 0.2],
        "date": pd.date_range("2016-01-01", periods=12, freq="15D"),
        "source": ["a.com"] * 8 + ["b.com"] * 4,
    })
    insights = ContentEnhancer().generate_insights(df, min_month_articles=2)
    text = " ".join(insights)
    assert "12 articles across 2 categories" in text
    assert "Politics coverage was the most negative" in text
    assert "Sport coverage was the most positive" in text
    assert "Most negative article: \"t4\"" in text
    assert "busiest month" in text and "2 sources" in text
    assert "Most negative month" in text
    assert ContentEnhancer().generate_insights(pd.DataFrame()) == ["No articles to analyze."]


# ---------------------------------------------------------------------------
# Clustering and information gaps
# ---------------------------------------------------------------------------
def test_cluster_similar_content_groups_by_meaning(engine):
    table = engine.cluster_similar_content(3, n_words=3, n_examples=2)
    assert table["articles"].sum() == len(CORPUS) and len(table) == 3
    labels = engine.cluster_labels
    groups = {cat: set(labels[CORPUS["category"] == cat]) for cat in ("Business", "Sport", "Tech")}
    assert all(len(g) == 1 for g in groups.values())                  # each category in one cluster
    assert len(set().union(*groups.values())) == 3                     # three different clusters
    biggest = table.iloc[0]
    assert biggest["main_category"] == "Business" and biggest["category_share"] == 1.0
    assert len(biggest["examples"]) == 2 and biggest["words"]


def test_cluster_count_picked_by_silhouette(engine):
    engine.cluster_similar_content(range(2, 6))
    scores = engine.last_cluster_scores
    assert set(scores) == {2, 3, 4, 5} and max(scores, key=scores.get) == 3
    with pytest.raises(ValueError):
        engine.cluster_similar_content(50)
    with pytest.raises(RuntimeError):
        SemanticSearchEngine(model=FakeEncoder()).cluster_similar_content(3)


def _gap_corpus():
    rows = []
    for i in range(12):        # football: every month but May, one website, all positive
        if i == 4:
            continue
        rows.append({"title": "Club wins", "content": "the football club won a great match, wonderful goal",
                     "source": "sport.com", "language": "en", "date": f"2016-{i + 1:02d}-10"})
    for i in range(12):        # economy: everywhere, mixed tone
        rows.append({"title": "Economy", "content": ("bad recession hurts jobs" if i % 2 else
                                                     "good growth helps jobs") + " in the economy",
                     "source": ["news.com", "daily.com", "sport.com"][i % 3],
                     "language": "en" if i % 4 else "es", "date": f"2016-{i + 1:02d}-15"})
    return pd.DataFrame(rows)


def test_information_gaps_by_keywords():
    from src.analysis.sentiment_analyzer import SentimentEvolutionTracker
    enh = ContentEnhancer(sentiment=SentimentEvolutionTracker())
    gaps = enh.detect_information_gaps(_gap_corpus(), "football club")
    text = " ".join(gaps)
    assert "news.com" in text and "daily.com" in text            # big websites that never cover it
    assert "es" in text                                          # no Spanish coverage
    assert "2016-05" in text                                     # the silent month
    assert "one-sided" in text and "positive" in text
    assert "one website" in text and "sport.com" in text
    assert enh.last_gaps["found_by"] == "keywords" and enh.last_gaps["articles"] == 11
    none = enh.detect_information_gaps(_gap_corpus(), "quantum physics")
    assert "No articles" in none[0]


def test_information_gaps_by_meaning_and_graph(engine):
    import networkx as nx
    graph = nx.Graph()
    graph.add_edge("the striker", "Arsenal", weight=5)
    graph.add_edge("the striker", "World Cup", weight=3)
    enh = ContentEnhancer(search_engine=engine, graph=graph)
    gaps = enh.detect_information_gaps(None, "football league")
    assert enh.last_gaps["found_by"] == "meaning"
    assert enh.last_gaps["articles"] == 2                          # the two sport articles
    assert any("Arsenal" in g and "World Cup" in g for g in gaps)  # linked names never mentioned
