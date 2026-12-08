"""
Timing the main NewsBot steps (for the technical documentation).

    from src.utils.benchmark import time_steps, compare_devices
    gpu = time_steps(bot, articles, n=100)              # on the system's device
    table = compare_devices(bot, articles, n=100)       # GPU vs CPU side by side

Each step uses the batched method a real run would use. Model loading is timed
separately (it happens once per session). If a step would take longer than
``max_seconds_per_step`` (BART on a CPU, for example), it's timed on fewer articles
and scaled up to ``n`` - the ``scaled_from`` column says how many were really run.
"""

import time

import pandas as pd

from src.utils.logger import get_logger

logger = get_logger(__name__)

STEPS = ("classification", "ner", "summary", "translation", "search")
CPU_ONLY = {"classification": "scikit-learn", "ner": "spaCy"}


def _device_name(device):
    if device:
        return device
    try:
        import torch
        return "cuda" if torch.cuda.is_available() else "cpu"
    except ImportError:
        return "cpu"


def _timed(func):
    start = time.perf_counter()
    func()
    return time.perf_counter() - start


def _scaled(run, items, n, max_seconds, pilot=5):
    """Time run(items[:k]); scale to n items if the full run would be too slow.
    Returns (seconds for n items, how many were actually run)."""
    k = min(pilot, len(items))
    t_pilot = _timed(lambda: run(items[:k]))
    per_item = t_pilot / max(k, 1)
    if per_item * len(items) <= max_seconds or len(items) <= k:
        m = len(items)
    else:
        m = max(k, min(len(items), int(max_seconds / max(per_item, 1e-9))))
    t = _timed(lambda: run(items[:m]))
    return t / m * n, m


def time_steps(bot, df, n: int = 100, steps=STEPS, device: str = None,
               translation_language: str = None, max_seconds_per_step: float = 600) -> pd.DataFrame:
    """Seconds for each step on ``n`` articles.

    Args:
        bot: a NewsBot2System with a trained classifier.
        df: articles with title/content (and a language column for translation).
        device: "cpu" or "cuda" for the neural steps (summary, translation, search). If it
            differs from the bot's own models, temporary copies are loaded on that device.
    """
    from src.language_models.embeddings import SemanticSearchEngine
    from src.language_models.summarizer import IntelligentSummarizer
    from src.multilingual.translator import Translator

    device = _device_name(device or bot.device)
    english = df[df["language"].fillna("en") == "en"] if "language" in df.columns else df
    sample = english.head(n)
    titles = sample["title"].fillna("").astype(str).tolist()
    contents = sample["content"].fillna("").astype(str).tolist()
    texts = [f"{t}. {c}" for t, c in zip(titles, contents)]
    rows = []

    def add(step, seconds, ran, load=None, note="", dev=None):
        rows.append({"step": step, "device": dev or device, "articles": n,
                     "seconds": round(seconds, 2), "ms_per_article": round(1000 * seconds / n, 1),
                     "load_seconds": None if load is None else round(load, 1),
                     "scaled_from": None if ran >= n else ran, "note": note})

    if "classification" in steps:
        t = _timed(lambda: bot.classifier.predict_batch(titles, contents))
        add("classification", t, len(titles), note="ensemble (NB + LR + SVM), batch", dev="cpu")
    if "ner" in steps and bot.entity_mapper is not None:
        t = _timed(lambda: bot.entity_mapper.extract_entities_batch(texts))
        add("ner", t, len(texts), note="spaCy en_core_web_sm, batch", dev="cpu")
    if "summary" in steps and bot.summarizer is not None and bot.summarizer.use_transformer:
        summ = bot.summarizer
        if _device_name(summ._device) != device:
            summ = IntelligentSummarizer(device=device)
        load = _timed(summ._load) if summ.model is None else 0.0
        if summ.model is None:
            add("summary", 0, 0, note="BART didn't load")
        else:
            secs, ran = _scaled(lambda items: summ.summarize_many(items, "balanced"),
                                contents, n, max_seconds_per_step)
            add("summary", secs, ran, load, "BART-large-CNN, balanced length")
    if "translation" in steps and bot.translator is not None and "language" in df.columns:
        lang = translation_language or next((l for l in df["language"].dropna().unique()
                                             if l not in ("en", "unknown")), None)
        if lang:
            tr = bot.translator
            if _device_name(tr.device) != device:
                tr = Translator(device=device)
            foreign = df[df["language"] == lang]["content"].fillna("").astype(str).tolist()[:n]
            load = _timed(lambda: tr._get_pipeline(lang, "en"))
            secs, ran = _scaled(lambda items: tr.translate_batch(items, lang), foreign, n,
                                max_seconds_per_step)
            add(f"translation ({lang}->en)", secs, ran, load,
                f"MarianMT, first {tr.max_chars:,} characters per article")
    if "search" in steps:
        base = bot.search_engine
        if base is not None and _device_name(base.device) == device:
            load = _timed(base._load_model)               # reuse the bot's model (0 s if loaded)
            engine = SemanticSearchEngine(model=base.model, device=device)
        else:
            engine = SemanticSearchEngine(device=device)
            load = _timed(engine._load_model)
        t_index = _timed(lambda: engine.encode_documents(texts))
        t_query = _timed(lambda: [engine.semantic_search(q, top_k=5) for q in titles])
        add("search: encode articles", t_index, len(texts), load, "MiniLM-L6 embeddings")
        add("search: answer queries", t_query, len(titles), None, f"{len(titles)} searches (one per headline)")
    return pd.DataFrame(rows)


def compare_devices(bot, df, n: int = 100, steps=STEPS, translation_language: str = None,
                    max_seconds_per_step: float = 300) -> pd.DataFrame:
    """GPU vs CPU for each step, side by side (CPU only if there's no GPU).

    Classification and NER run on the CPU either way, so they're timed once.
    """
    gpu_available = _device_name(None) == "cuda"
    first = time_steps(bot, df, n, steps, device="cuda" if gpu_available else "cpu",
                       translation_language=translation_language,
                       max_seconds_per_step=max_seconds_per_step)
    if not gpu_available:
        return first.rename(columns={"seconds": "cpu_seconds"})
    neural = [s for s in steps if s not in CPU_ONLY]
    cpu = time_steps(bot, df, n, neural, device="cpu", translation_language=translation_language,
                     max_seconds_per_step=max_seconds_per_step)
    table = first[["step", "articles", "seconds", "load_seconds", "note"]].rename(
        columns={"seconds": "gpu_seconds", "load_seconds": "gpu_load_seconds"})
    cpu = cpu[["step", "seconds", "scaled_from", "load_seconds"]].rename(
        columns={"seconds": "cpu_seconds", "scaled_from": "cpu_scaled_from",
                 "load_seconds": "cpu_load_seconds"})
    table = table.merge(cpu, on="step", how="left")
    cpu_only = table["step"].isin(list(CPU_ONLY))
    table.loc[cpu_only, "cpu_seconds"] = table.loc[cpu_only, "gpu_seconds"]
    table.loc[cpu_only, "gpu_seconds"] = None
    table.loc[cpu_only, "note"] = table.loc[cpu_only, "note"] + " - CPU only"
    table["speed_up"] = (table["cpu_seconds"] / table["gpu_seconds"]).round(1)
    return table[["step", "articles", "gpu_seconds", "cpu_seconds", "speed_up", "cpu_scaled_from",
                  "gpu_load_seconds", "cpu_load_seconds", "note"]]
