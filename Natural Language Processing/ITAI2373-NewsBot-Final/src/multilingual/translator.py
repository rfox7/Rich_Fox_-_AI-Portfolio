"""
Translation - NEW for the final project.

Course module: 11. Requirement: "Translation Integration: Seamless
cross-language content access" with quality assessment.

Free, no API key: Helsinki-NLP MarianMT models (opus-mt-es-en, opus-mt-de-en,
opus-mt-it-en and the reverse ones for checking quality). Loaded with
AutoModelForSeq2SeqLM + generate(), because Transformers v5 removed
pipeline("translation").

MarianMT reads about 512 tokens at a time, so long articles are split into chunks of
whole sentences first and the translated chunks are joined back together.
"""

import re

import numpy as np
import pandas as pd

from config import settings
from src.language_models.summarizer import split_sentences
from src.utils.logger import get_logger

logger = get_logger(__name__)

# A run of characters that is really UTF-8 read as Windows-1252: a lead byte (Â-ô)
# followed by continuation bytes (shown as \x80-\xbf or cp1252 symbols like € ™ œ)
_CP1252_EXTRA = "\u20ac\u201a\u0192\u201e\u2026\u2020\u2021\u02c6\u2030\u0160\u2039\u0152\u017d" \
                "\u2018\u2019\u201c\u201d\u2022\u2013\u2014\u02dc\u2122\u0161\u203a\u0153\u017e\u0178"
_MOJIBAKE = re.compile("[\u00c2-\u00f4][\u0080-\u00bf" + _CP1252_EXTRA + "]+")


def _repair_run(match) -> str:
    run = match.group(0)
    try:
        raw = run.encode("cp1252", errors="strict")
    except UnicodeEncodeError:
        raw = run.encode("latin-1", errors="ignore")
    fixed = raw.decode("utf-8", errors="ignore")   # a cut-off character is dropped
    return fixed if fixed or len(run) <= 3 else run


def fix_mojibake(text: str) -> str:
    """Repair accents garbled by a wrong text encoding ("LÃ³pez" -> "López").

    Some CC-News pages were saved as UTF-8 but read as Windows-1252. Each garbled
    stretch is re-encoded on its own; text without such stretches is unchanged.
    """
    if not text or not _MOJIBAKE.search(text):
        return text
    return _MOJIBAKE.sub(_repair_run, text)


def looks_broken(source: str, translation: str) -> bool:
    """True when a translation ran away: much longer than its source, or the same
    4-word phrase repeated over and over ("of the district office of the district
    office...")."""
    src_words, out_words = len(source.split()), translation.split()
    if len(out_words) > 2.5 * src_words + 10:
        return True
    grams = [" ".join(out_words[i:i + 4]).lower() for i in range(len(out_words) - 3)]
    return bool(grams) and max(grams.count(g) for g in set(grams)) >= 4


class Translator:
    """Translates articles into a target language (English by default).

    Example:
        >>> tr = Translator()
        >>> tr.translate_text("El banco central subió las tasas.", "es")["translation"]
        'The central bank raised rates.'
    """

    def __init__(self, target_language: str = settings.DEFAULT_TARGET_LANGUAGE,
                 max_chars: int = settings.TRANSLATION_MAX_CHARS, embedder=None, device: str = None):
        self.target_language = target_language
        self.max_chars = max_chars
        self._models = {}      # cache: (src, tgt) -> (tokenizer, model)
        self._missing = set()  # language pairs with no MarianMT model
        self.embedder = embedder  # multilingual SentenceTransformer, loaded on first use
        self.device = device   # "cpu" / "cuda"; None = GPU if there is one
        self.repaired_chunks = 0  # chunks re-translated because the first try ran away

    # ------------------------------------------------------------------
    # Models
    # ------------------------------------------------------------------
    @staticmethod
    def model_name(source_language: str, target_language: str) -> str:
        return settings.TRANSLATION_MODEL_PATTERN.format(src=source_language, tgt=target_language)

    def _get_pipeline(self, source_language: str, target_language: str):
        """Load (once) and return (tokenizer, model) for a language pair.

        Raises ValueError if Helsinki-NLP has no model for the pair.
        """
        key = (source_language, target_language)
        if key in self._models:
            return self._models[key]
        if key in self._missing:
            raise ValueError(f"No MarianMT model for {source_language} -> {target_language}")
        import torch
        from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

        self.device = self.device or ("cuda" if torch.cuda.is_available() else "cpu")
        name = self.model_name(*key)
        try:
            logger.info("Loading %s on %s...", name, self.device)
            tokenizer = AutoTokenizer.from_pretrained(name)
            model = AutoModelForSeq2SeqLM.from_pretrained(name).to(self.device).eval()
            # MarianMT ships with max_length=512. We set the length with max_new_tokens,
            # so reset max_length to the library default - otherwise Transformers prints
            # a warning for every batch.
            from transformers import GenerationConfig
            model.generation_config.max_length = GenerationConfig().max_length
        except OSError as err:
            self._missing.add(key)
            raise ValueError(f"No MarianMT model for {source_language} -> {target_language} "
                             f"({name})") from err
        self._models[key] = (tokenizer, model)
        return self._models[key]

    # ------------------------------------------------------------------
    # Chunking
    # ------------------------------------------------------------------
    def prepare(self, text: str) -> str:
        """Repair garbled accents, clean spacing and, if max_chars is set, cut long text
        at the last full sentence before the limit."""
        text = fix_mojibake(" ".join(str(text or "").split()))
        if self.max_chars and len(text) > self.max_chars:
            cut = text[: self.max_chars]
            end = max(cut.rfind(". "), cut.rfind("? "), cut.rfind("! "))
            text = cut[: end + 1] if end > self.max_chars // 2 else cut
        return text

    @staticmethod
    def _count_tokens(tokenizer, text: str) -> int:
        return len(tokenizer(text, add_special_tokens=False)["input_ids"])

    def split_into_chunks(self, text: str, tokenizer=None, max_tokens: int = None) -> list:
        """Whole sentences grouped into chunks of at most ``max_tokens`` tokens
        (a very long sentence is split by words). Without a tokenizer, words count
        as tokens."""
        max_tokens = max_tokens or settings.TRANSLATION_MAX_TOKENS_PER_CHUNK
        count = (lambda s: self._count_tokens(tokenizer, s)) if tokenizer is not None \
            else (lambda s: len(s.split()))
        chunks, current, size = [], [], 0
        for sentence in split_sentences(text):
            n = count(sentence)
            if n > max_tokens:                              # one huge sentence
                words, piece = sentence.split(), []
                for w in words:
                    piece.append(w)
                    if count(" ".join(piece)) >= max_tokens:
                        if current:
                            chunks.append(" ".join(current))
                            current, size = [], 0
                        chunks.append(" ".join(piece))
                        piece = []
                sentence, n = " ".join(piece), count(" ".join(piece)) if piece else 0
                if not sentence:
                    continue
            if size + n > max_tokens and current:
                chunks.append(" ".join(current))
                current, size = [], 0
            current.append(sentence)
            size += n
        if current:
            chunks.append(" ".join(current))
        return chunks

    def _generate(self, texts, source_language, target_language, batch_size):
        import torch

        tokenizer, model = self._get_pipeline(source_language, target_language)
        out = []
        for start in range(0, len(texts), batch_size):
            batch = texts[start:start + batch_size]
            enc = tokenizer(batch, return_tensors="pt", padding=True, truncation=True,
                            max_length=512).to(self.device)
            with torch.no_grad():
                # no_repeat_ngram_size stops the model looping on one phrase
                ids = model.generate(**enc, num_beams=4, max_new_tokens=512, no_repeat_ngram_size=4)
            out.extend(s.strip() for s in tokenizer.batch_decode(ids, skip_special_tokens=True))
        return out

    def _translate_chunks(self, chunks, source_language, target_language,
                          batch_size: int = settings.TRANSLATION_BATCH_SIZE) -> list:
        """Translate a list of short texts in GPU batches. A chunk whose translation
        still runs away (looks_broken) is translated again one sentence at a time."""
        out = self._generate(chunks, source_language, target_language, batch_size)
        for i, (src, trans) in enumerate(zip(chunks, out)):
            if looks_broken(src, trans):
                sentences = split_sentences(src)
                if len(sentences) > 1:
                    parts = self._generate(sentences, source_language, target_language, batch_size)
                    out[i] = " ".join(p for s, p in zip(sentences, parts) if not looks_broken(s, p))
                else:
                    out[i] = ""
                self.repaired_chunks += 1
                logger.info("Re-translated a runaway chunk sentence by sentence")
        return out

    # ------------------------------------------------------------------
    # Translation
    # ------------------------------------------------------------------
    def _route(self, source_language, target_language):
        """[(src, tgt), ...] - direct if a model exists, otherwise through English."""
        try:
            self._get_pipeline(source_language, target_language)
            return [(source_language, target_language)]
        except ValueError:
            if "en" in (source_language, target_language):
                raise
            return [(source_language, "en"), ("en", target_language)]

    def translate_batch(self, texts, source_language: str, target_language: str = None) -> list:
        """Translate many articles from one language; all their chunks share GPU batches.

        Returns:
            list of translations, in the same order (empty text stays empty).
        """
        target_language = target_language or self.target_language
        texts = [self.prepare(t) for t in texts]
        if source_language == target_language:
            return texts
        for src, tgt in self._route(source_language, target_language):
            tokenizer, _ = self._get_pipeline(src, tgt)
            pieces, owner = [], []
            for i, text in enumerate(texts):
                for chunk in self.split_into_chunks(text, tokenizer):
                    pieces.append(chunk)
                    owner.append(i)
            translated = self._translate_chunks(pieces, src, tgt) if pieces else []
            joined = [[] for _ in texts]
            for i, piece in zip(owner, translated):
                joined[i].append(piece)
            texts = [" ".join(parts) for parts in joined]
        return texts

    def translate_text(self, text: str, source_language: str, target_language: str = None) -> dict:
        """Translate one article.

        Returns:
            {"translation", "source_language", "target_language", "model" (or the two
             models when going through English), "chunks", "truncated"}
        """
        target_language = target_language or self.target_language
        prepared = self.prepare(text)
        result = {"source_language": source_language, "target_language": target_language,
                  "truncated": len(prepared) < len(" ".join(str(text or "").split()))}
        if source_language == target_language or not prepared:
            return {**result, "translation": prepared, "model": None, "chunks": 0}
        route = self._route(source_language, target_language)
        tokenizer, _ = self._get_pipeline(*route[0])
        result["chunks"] = len(self.split_into_chunks(prepared, tokenizer))
        result["model"] = " + ".join(self.model_name(s, t) for s, t in route)
        result["translation"] = self.translate_batch([prepared], source_language, target_language)[0]
        return result

    # ------------------------------------------------------------------
    # Quality
    # ------------------------------------------------------------------
    def _embed(self, texts) -> np.ndarray:
        if self.embedder is None:
            from sentence_transformers import SentenceTransformer
            self.embedder = SentenceTransformer(settings.MULTILINGUAL_EMBEDDING_MODEL)
        return np.asarray(self.embedder.encode(list(texts), normalize_embeddings=True,
                                               convert_to_numpy=True))

    @staticmethod
    def _bleu_chrf(hypothesis: str, reference: str):
        import sacrebleu
        return (round(sacrebleu.sentence_bleu(hypothesis, [reference]).score, 2),
                round(sacrebleu.sentence_chrf(hypothesis, [reference]).score, 2))

    def assess_quality_batch(self, originals, translations, source_language: str,
                             use_embeddings: bool = True) -> pd.DataFrame:
        """Back-translation check for many articles from one language.

        Each translation is translated back to the source language and compared with
        the original:
            - bleu (0-100): shared word sequences - strict, low even for good translations
            - chrf (0-100): shared character sequences - kinder to different word endings
            - back_similarity (-1..1): meaning similarity of original vs back-translation
            - cross_similarity (-1..1): original vs English translation, compared directly
              by a multilingual embedding model (no back-translation needed)
        """
        originals = [self.prepare(t) for t in originals]
        translations = [str(t or "") for t in translations]
        target = self.target_language
        backs = self.translate_batch(translations, target, source_language)
        rows = []
        for orig, trans, back in zip(originals, translations, backs):
            bleu, chrf = self._bleu_chrf(back, orig)
            rows.append({"source_language": source_language, "original": orig, "translation": trans,
                         "back_translation": back, "bleu": bleu, "chrf": chrf})
        df = pd.DataFrame(rows)
        if use_embeddings and len(df):
            o = self._embed(df["original"])
            b = self._embed(df["back_translation"])
            t = self._embed(df["translation"])
            df["back_similarity"] = np.round((o * b).sum(axis=1), 4)
            df["cross_similarity"] = np.round((o * t).sum(axis=1), 4)
        return df

    def assess_translation_quality(self, original: str, translated: str, source_language: str,
                                   use_embeddings: bool = True) -> dict:
        """Back-translation check for one article: translate ``translated`` back to the
        source language and compare with the original (BLEU, chrF, embedding similarity)."""
        row = self.assess_quality_batch([original], [translated], source_language,
                                        use_embeddings).iloc[0]
        return row.to_dict()

    @staticmethod
    def quality_report(scores: pd.DataFrame) -> pd.DataFrame:
        """Average quality scores per language (from assess_quality_batch results)."""
        cols = [c for c in ("bleu", "chrf", "back_similarity", "cross_similarity") if c in scores]
        report = scores.groupby("source_language")[cols].mean().round(3)
        report.insert(0, "articles", scores.groupby("source_language").size())
        return report
