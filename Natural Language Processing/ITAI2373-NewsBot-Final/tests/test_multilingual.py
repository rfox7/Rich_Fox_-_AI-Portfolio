"""Tests for Module C - language detection, translation, quality checks, cross-language
comparison and cultural context.

MarianMT models (~300 MB each) aren't downloaded: a small word-for-word "translator"
stands in for them, so these tests check the chunking, batching, routing through
English and the scoring around the models.
"""

import numpy as np
import pandas as pd
import pytest

from src.multilingual.cross_lingual_analyzer import CrossLingualAnalyzer
from src.multilingual.language_detector import LanguageDetector
from src.multilingual.translator import Translator

langdetect = pytest.importorskip("langdetect")

# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------
LONG = {
    "en": "The central bank raised interest rates on Tuesday because inflation kept rising across the country.",
    "es": "El banco central subió las tasas de interés el martes porque la inflación siguió aumentando en el país.",
    "de": "Die Zentralbank hat am Dienstag die Zinsen erhöht, weil die Inflation im ganzen Land weiter gestiegen ist.",
    "it": "La banca centrale ha alzato i tassi di interesse martedì perché l'inflazione ha continuato a salire nel paese.",
}


def test_detect_language_long_texts():
    det = LanguageDetector()
    for lang, text in LONG.items():
        r = det.detect_language(text)
        assert r["language"] == lang and r["reliable"] and 0.8 <= r["confidence"] <= 1


def test_short_and_empty_text():
    det = LanguageDetector()
    short = det.detect_language("Hola amigos")
    assert short["reliable"] is False                     # too short to trust
    assert det.detect_language("") == {"language": "unknown", "confidence": 0.0, "reliable": False}
    assert det.detect_language("12345 !!!")["language"] == "unknown"


def test_detection_repeats_and_batch():
    det = LanguageDetector()
    text = "Ciao a tutti"
    assert det.detect_language(text) == det.detect_language(text)   # seed = 0
    results = det.detect_batch(list(LONG.values()) + [None])
    assert [r["language"] for r in results] == ["en", "es", "de", "it", "unknown"]


def test_detection_report():
    det = LanguageDetector()
    report = det.detection_report(list(LONG.values()) + ["Hola amigos"], ["en", "es", "de", "it", "es"])
    assert report["accuracy_reliable"] == 1.0 and report["reliable_share"] == 0.8
    assert set(report["per_language"].index) == {"en", "es", "de", "it"}


# ---------------------------------------------------------------------------
# Translation with a stand-in model
# ---------------------------------------------------------------------------
WORDS = {("es", "en"): {"el": "the", "banco": "bank", "subió": "raised", "las": "the", "tasas": "rates",
                        "hoy": "today", "equipo": "team", "ganó": "won"},
         ("en", "es"): {"the": "el", "bank": "banco", "raised": "subió", "rates": "tasas",
                        "today": "hoy", "team": "equipo", "won": "ganó"},
         ("de", "en"): {"die": "the", "bank": "bank", "hat": "has"},
         ("en", "de"): {"the": "die", "bank": "bank", "has": "hat"}}


class WordTokenizer:
    def __call__(self, text, add_special_tokens=False):
        return {"input_ids": str(text).split()}


@pytest.fixture
def translator(monkeypatch):
    tr = Translator(max_chars=None)
    calls = []

    def get_pipeline(src, tgt):
        if (src, tgt) not in WORDS:
            raise ValueError(f"No MarianMT model for {src} -> {tgt}")
        return WordTokenizer(), None

    def translate_chunks(chunks, src, tgt, batch_size=16):
        calls.append((src, tgt, len(chunks)))
        table = WORDS[(src, tgt)]
        return [" ".join(table.get(w.strip(".").lower(), w.strip(".")) for w in c.split()) + "."
                for c in chunks]

    monkeypatch.setattr(tr, "_get_pipeline", get_pipeline)
    monkeypatch.setattr(tr, "_translate_chunks", translate_chunks)
    tr.calls = calls
    return tr


def test_translate_text(translator):
    r = translator.translate_text("El banco subió las tasas hoy.", "es")
    assert r["translation"] == "the bank raised the rates today."
    assert r["model"] == "Helsinki-NLP/opus-mt-es-en" and r["chunks"] == 1
    same = translator.translate_text("Already English.", "en")
    assert same["translation"] == "Already English." and same["model"] is None


def test_long_text_is_chunked(translator):
    text = " ".join(["El banco subió las tasas hoy."] * 200)          # ~1,200 words
    chunks = translator.split_into_chunks(text, WordTokenizer(), max_tokens=100)
    assert len(chunks) == 13 and all(len(c.split()) <= 100 for c in chunks)   # 16 sentences per chunk
    out = translator.translate_text(text, "es")["translation"]
    assert out.count("the bank raised") == 200                        # nothing lost


def test_one_huge_sentence_is_split(translator):
    text = " ".join(["banco"] * 250) + "."
    chunks = translator.split_into_chunks(text, WordTokenizer(), max_tokens=100)
    assert len(chunks) == 3 and all(len(c.split()) <= 100 for c in chunks)


def test_batch_keeps_order_and_shares_batches(translator):
    texts = ["El equipo ganó.", "", "El banco subió las tasas."]
    assert translator.translate_batch(texts, "es") == ["the team won.", "", "the bank raised the rates."]
    assert translator.calls == [("es", "en", 2)]                       # one call for all chunks


def test_routes_through_english_when_no_direct_model(translator):
    assert translator.translate_batch(["El banco."], "es", "de") == ["die bank."]
    assert [c[:2] for c in translator.calls] == [("es", "en"), ("en", "de")]


def test_prepare_cuts_at_a_sentence():
    tr = Translator(max_chars=60)
    text = "First sentence is here. Second sentence is here too. Third one is cut off entirely."
    assert tr.prepare(text) == "First sentence is here. Second sentence is here too."


class FakeEmbedder:
    def encode(self, texts, normalize_embeddings=True, convert_to_numpy=True):
        vecs = []
        for t in texts:
            v = np.array([len(t) % 7 + 1.0, t.count("a") + 1.0, t.count("e") + 1.0])
            vecs.append(v / np.linalg.norm(v))
        return np.array(vecs)


def test_quality_scores(translator):
    translator.embedder = FakeEmbedder()
    original = "El banco subió las tasas hoy."
    translated = translator.translate_text(original, "es")["translation"]
    q = translator.assess_translation_quality(original, translated, "es")
    assert q["back_translation"] == "el banco subió el tasas hoy."     # word-for-word: "the" -> "el"
    assert 0 < q["bleu"] < 100 and 0 < q["chrf"] <= 100
    assert -1 <= q["back_similarity"] <= 1 and -1 <= q["cross_similarity"] <= 1
    perfect = translator.assess_quality_batch(["el equipo ganó."], ["the team won."], "es")
    assert perfect.loc[0, "bleu"] == 100
    report = Translator.quality_report(pd.concat([perfect, perfect.assign(source_language="de")]))
    assert list(report.index) == ["de", "es"] and report.loc["es", "articles"] == 1


# ---------------------------------------------------------------------------
# Cross-language comparison and cultural context
# ---------------------------------------------------------------------------
class FakeMapper:
    NAMES = {"Madrid": "GPE", "Real Madrid": "ORG", "Andalusians": "NORP", "Pedro Sanchez": "PERSON",
             "London": "GPE", "Bank of England": "ORG", "United States": "GPE"}

    def extract_entities_batch(self, texts, batch_size=50):
        return [[{"text": n, "label": l} for n, l in self.NAMES.items() if n in str(t)] for t in texts]

    @staticmethod
    def canonical_name(text):
        return text


@pytest.fixture
def articles():
    rows = []
    en_texts = ["Shares rose in London as the Bank of England held rates and growth improved strongly.",
                "Football fans celebrated a great win and the team scored late in the match.",
                "The United States economy added jobs and markets were happy with growth."]
    es_texts = ["Real Madrid won in Madrid with a wonderful goal and the fans celebrated the great victory.",
                "Pedro Sanchez said Andalusians face a terrible crisis as unemployment rose sharply and prices hurt.",
                "Madrid markets fell as the bank warned of weak growth and a bad crisis."]
    for i in range(12):
        rows.append({"language": "en", "text": en_texts[i % 3], "text_en": en_texts[i % 3]})
        rows.append({"language": "es", "text": "(spanish original)", "text_en": es_texts[i % 3]})
    return pd.DataFrame(rows)


def test_analyze_cross_lingual(articles):
    an = CrossLingualAnalyzer(entity_mapper=FakeMapper())
    result = an.analyze_cross_lingual(articles, n_topics=3)
    summary = result["summary"]
    assert list(summary.index) == ["en", "es"] and summary["articles"].tolist() == [12, 12]
    assert summary.loc["en", "avg_tone"] > summary.loc["es", "avg_tone"]
    assert "Madrid (8)" in summary.loc["es", "top_entities"]
    assert "London (4)" in summary.loc["en", "top_entities"]
    shares = result["topic_shares"]
    assert shares.shape == (2, 3) and np.allclose(shares.sum(axis=1), 1, atol=0.01)
    assert summary.loc["es", "top_topics"].count("%") == 3


def test_missing_english_is_translated(articles, translator):
    df = articles.copy()
    df.loc[df.language == "es", "text_en"] = None
    df.loc[df.language == "es", "text"] = "El banco subió las tasas hoy."
    an = CrossLingualAnalyzer(translator=translator, entity_mapper=FakeMapper())
    english = an.english_texts(df)
    assert english[df.language == "es"].eq("the bank raised the rates today.").all()
    with pytest.raises(ValueError):
        CrossLingualAnalyzer().english_texts(df)


def test_cultural_context(articles):
    an = CrossLingualAnalyzer(entity_mapper=FakeMapper())
    an.build_reference(articles.loc[articles.language == "en", "text_en"])
    assert an.reference["London"] == 4 and an.reference_size == 12
    ctx = an.extract_cultural_context("(original)", "es",
                                      translation="Pedro Sanchez met Andalusians in Madrid and London.")
    assert ctx["places"] == ["London", "Madrid"] and ctx["groups"] == ["Andalusians"]
    assert ctx["people"] == ["Pedro Sanchez"]
    needs = {n["name"] for n in ctx["needs_context"]}
    assert needs == {"Andalusians", "Madrid", "Pedro Sanchez"}       # London is familiar
    no_ref = CrossLingualAnalyzer(entity_mapper=FakeMapper()).extract_cultural_context(
        "x", "es", translation="Andalusians in Madrid with Pedro Sanchez")
    assert {n["name"] for n in no_ref["needs_context"]} == {"Andalusians", "Madrid"}


def test_wikipedia_explanations_need_to_match(articles, translator, monkeypatch):
    import src.language_models.generator as gen
    monkeypatch.setattr(gen.ContentEnhancer, "wikipedia_summary",
                        staticmethod(lambda name, **k: "aaaa" if name == "Madrid" else "zzzz"))
    monkeypatch.setattr(translator, "_embed", lambda texts: np.array(
        [[1.0, 0.0] if "a" in t else [0.0, 1.0] for t in texts]))
    an = CrossLingualAnalyzer(translator=translator, entity_mapper=FakeMapper())
    ctx = an.extract_cultural_context("x", "es", translation="Andalusians visit Madrid", explain=True)
    assert list(ctx["explanations"]) == ["Madrid"]          # "zzzz" pages don't match the article


# ---------------------------------------------------------------------------
# Fixes after the first notebook 05 run
# ---------------------------------------------------------------------------
def test_fix_mojibake():
    from src.multilingual.translator import fix_mojibake
    assert fix_mojibake("Margarita LÃ³pez: VacÃ­o, segÃºn la naciÃ³n") == "Margarita López: Vacío, según la nación"
    assert fix_mojibake("â€œyo soy el primeroâ€ dijo") == "“yo soy el primero dijo"   # cut-off quote dropped
    clean = "Correct López, Straße, città, ¿Qué?"
    assert fix_mojibake(clean) == clean
    assert Translator(max_chars=None).prepare("Ãœber  die   StraÃŸe") == "Über die Straße"


def test_looks_broken():
    from src.multilingual.translator import looks_broken
    loop = "The surveying of the district office of the district office of the district office of the district office"
    assert looks_broken("Oktokopter-Drohnen: Auferstehung überm Friedhof.", loop)
    assert looks_broken("Kurz.", " ".join(["word"] * 30))
    assert not looks_broken("El banco subió las tasas.", "The bank raised the rates.")


def test_runaway_chunk_is_retranslated(monkeypatch):
    tr = Translator(max_chars=None)
    loop = " ".join(["of the district office"] * 8)                     # like the real German loop

    def fake_generate(texts, src, tgt, batch_size):
        return [loop if len(t.split()) > 6 else f"[{t}]" for t in texts]

    monkeypatch.setattr(tr, "_generate", fake_generate)
    out = tr._translate_chunks(["Erster Satz hier. Zweiter Satz da. Dritter Satz dort."], "de", "en")
    assert out == ["[Erster Satz hier.] [Zweiter Satz da.] [Dritter Satz dort.]"]
    assert tr.repaired_chunks == 1


def test_tidy_names():
    tidy = CrossLingualAnalyzer.tidy_name
    assert tidy("F Fest Fest Fest Fest Fier") == ""
    assert tidy("Bastionstraße 6, 40213 Düsseldorf") == ""
    assert tidy("CONGRESS") == "Congress" and tidy("CDU") == "CDU"
    assert tidy("North Rhine-Westphalia") == "North Rhine-Westphalia"


# ---------------------------------------------------------------------------
# The same story in different languages
# ---------------------------------------------------------------------------
TOPIC_WORDS = {"papa": 0, "papst": 0, "pope": 0, "fútbol": 1, "fußball": 1, "football": 1,
               "banco": 2, "bank": 2}


def topic_embed(texts):
    """Stand-in multilingual model: a text points at the topic of its keyword."""
    out = []
    for t in texts:
        v = np.full(4, 0.05)
        for word, k in TOPIC_WORDS.items():
            if word in t.lower():
                v[k] = 1.0
        if v.max() < 1:
            v[3] = 1.0                      # no known topic
        out.append(v / np.linalg.norm(v))
    return np.array(out)


@pytest.fixture
def stories():
    rows = [
        ("en", "Pope visits Cuba", "The Pope met leaders in Havana and London.", "the pope met leaders in Havana and London.", "2016-01-01"),
        ("es", "El Papa visita Cuba", "El Papa llegó a La Habana.", "The Pope arrived in Havana with Pedro Sanchez, a terrible crisis.", "2016-01-02"),
        ("de", "Papst besucht Kuba", "Der Papst ist in Havanna.", "The Pope is in Havana and Madrid.", "2016-01-01"),
        ("en", "Football final tonight", "Fans wait for the football final.", "Fans wait for the great football final.", "2016-03-01"),
        ("es", "Final de fútbol", "La final de fútbol es hoy.", "The football final is today, wonderful.", "2016-03-01"),
        ("en", "Bank raises rates", "The bank raised rates.", "The bank raised rates.", "2016-05-01"),
        ("es", "El banco sube tasas", "El banco subió las tasas.", "The bank raised the rates.", "2016-05-20"),  # too late
    ]
    return pd.DataFrame(rows, columns=["language", "title", "text", "text_en", "date"]).assign(source="site")


def test_story_coverage_finds_shared_stories(stories, monkeypatch):
    an = CrossLingualAnalyzer(entity_mapper=FakeMapper())
    monkeypatch.setattr(an, "_embed", topic_embed)
    result = an.compare_story_coverage(stories, max_days=3)
    table = result["table"]
    assert table["story"].tolist() == ["Pope visits Cuba", "Football final tonight"]   # bank: 19 days apart
    assert table.loc[0, "languages"] == "en, de, es"
    pope = result["stories"][0]
    assert list(pope["coverage"].index) == ["en", "de", "es"]
    assert pope["coverage"].loc["es", "tone"] < pope["coverage"].loc["en", "tone"]
    assert pope["only_in"]["es"] == ["Pedro Sanchez"] and pope["only_in"]["de"] == ["Madrid"]
    assert pope["tone_range"] > 0
    # without the date window the bank story counts too
    assert len(an.compare_story_coverage(stories, max_days=None)["stories"]) == 3


def test_story_coverage_with_a_query(stories, monkeypatch):
    an = CrossLingualAnalyzer(entity_mapper=FakeMapper())
    monkeypatch.setattr(an, "_embed", topic_embed)
    result = an.compare_story_coverage(stories, query="football")
    cov = result["stories"][0]["coverage"]
    assert result["stories"][0]["story"] == "football"
    assert set(cov.index) == {"en", "es"}                  # no German football article
    assert cov["headline_en"].tolist() == ["Football final tonight", "Final de fútbol"]
    assert an.compare_story_coverage(stories, query="weather report")["stories"] == []
