"""
Data loading and quality checks - from the midterm loading and EDA cells.

The midterm found 50 duplicate articles; removing them keeps the same story
from landing in both the train and test sets.
"""

from pathlib import Path

import pandas as pd

from config import settings
from src.utils.logger import get_logger

logger = get_logger(__name__)

STANDARD_COLUMNS = ["article_id", "title", "content", "category", "date", "source", "language"]


def load_bbc_dataset(path: Path = settings.BBC_DATASET_PATH) -> pd.DataFrame:
    """Load the Kaggle BBC News CSV into NewsBot's standard columns.

    BBC has no headlines or dates, so the first 8 words stand in for the title
    and ``date`` is set to NaT.
    """
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(
            f"Can't find {path}. Download 'BBC News Train.csv' from "
            "https://www.kaggle.com/competitions/learn-ai-bbc/data and put it in data/raw/."
        )
    df = pd.read_csv(path)
    df = df.rename(columns={"ArticleId": "article_id", "Text": "content", "Category": "category"})
    df["category"] = df["category"].str.capitalize()
    df["title"] = df["content"].str.split().str[:8].str.join(" ")
    df["date"] = pd.NaT
    df["source"] = "BBC"
    df["language"] = "en"
    logger.info("Loaded %d BBC articles from %s", len(df), path)
    return df[STANDARD_COLUMNS]


# ---------------------------------------------------------------------------
# Second dataset: Multilingual CC-News (dates, normal capitalization, several languages)
# https://huggingface.co/datasets/intfloat/multilingual_cc_news
# ---------------------------------------------------------------------------
CCNEWS_REPO = "intfloat/multilingual_cc_news"
CCNEWS_REVISION = "refs/convert/parquet"  # Hugging Face's parquet copy (avoids the old loading script)
CCNEWS_COLUMNS = ["title", "maintext", "url", "date_publish"]


def clean_ccnews(raw: pd.DataFrame, language: str, min_words: int = 80) -> pd.DataFrame:
    """Turn raw CC-News rows into NewsBot's standard columns and drop bad rows.

    Drops rows with no title, no date, or fewer than ``min_words`` words, and
    duplicate articles. ``source`` is the website's domain, e.g. "elpais.com".
    """
    from urllib.parse import urlparse

    df = raw.rename(columns={"maintext": "content", "date_publish": "date"}).copy()
    df["title"] = df["title"].fillna("").astype(str).str.strip()
    df["content"] = df["content"].fillna("").astype(str).str.strip()
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df["source"] = df["url"].fillna("").map(
        lambda u: urlparse(str(u)).netloc.lower().removeprefix("www."))
    df["language"] = language
    df["category"] = None  # CC-News has no categories; topic modeling finds themes instead

    word_counts = df["content"].str.split().str.len()
    keep = (df["title"] != "") & df["date"].notna() & (word_counts >= min_words)
    df = df[keep].drop_duplicates(subset="content").drop_duplicates(subset="title")
    return df.reset_index(drop=True)


def _sample_ccnews_language(language, n_articles, n_chunks, seed, min_words):
    """Read random chunks (row groups) from several parquet files for one language.

    The files are grouped by website and date, so reading only the top of one
    file gives a narrow sample. Spreading the reads across files and row groups
    gives a mix of sources and dates.
    """
    import random

    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem

    fs = HfFileSystem()
    root = f"datasets/{CCNEWS_REPO}@{CCNEWS_REVISION.replace('/', '%2F')}/{language}"
    files = sorted(fs.glob(f"{root}/**/*.parquet"))
    if not files:
        raise FileNotFoundError(
            f"No CC-News parquet copy for language '{language}' (French, for example, has none).")

    rng = random.Random(seed)
    # every (file, row group) pair, then pick n_chunks of them at random
    chunks = []
    for path in files:
        with fs.open(path, "rb") as fh:
            chunks += [(path, g) for g in range(pq.ParquetFile(fh).num_row_groups)]
    rng.shuffle(chunks)

    # Take an even share from each chunk; keep reading more chunks (in random
    # order) until there are enough articles, since some row groups are small.
    per_chunk = -(-n_articles // min(n_chunks, len(chunks)))  # ceiling division
    parts, total = [], 0
    for path, group in chunks:
        with fs.open(path, "rb") as fh:
            table = pq.ParquetFile(fh).read_row_group(group, columns=CCNEWS_COLUMNS)
        part = clean_ccnews(table.to_pandas(), language, min_words)
        part = part.sample(n=min(per_chunk, len(part)), random_state=seed)
        parts.append(part)
        total += len(part)
        logger.info("  %s: %s row group %d -> %d articles", language, path.split("/")[-1],
                    group, len(part))
        if total >= n_articles:
            break
    if total < n_articles:
        logger.warning("Only found %d usable %s articles (asked for %d)",
                       total, language, n_articles)

    df = pd.concat(parts, ignore_index=True)
    df = df.drop_duplicates(subset="content")
    return df.sample(n=min(n_articles, len(df)), random_state=seed).reset_index(drop=True)


def load_ccnews_dataset(languages=None, n_per_language: int = 2000, n_chunks: int = 12,
                        min_words: int = 80, seed: int = settings.RANDOM_STATE,
                        use_cache: bool = True) -> pd.DataFrame:
    """Load a random, dated sample of Multilingual CC-News articles.

    The first run downloads from Hugging Face (about 15 seconds per language) and
    saves one file per language in data/processed/; later runs load those copies
    instantly. A language that Hugging Face has no parquet copy for (French, for
    example) is skipped with a warning instead of stopping the whole load.

    Args:
        languages: Language codes, default settings.SUPPORTED_LANGUAGES (en, es, de, it).
        n_per_language: Articles to keep per language.
        n_chunks: How many random row groups to spread the sample over (more = more variety).
        min_words: Skip very short articles.
        seed: Random seed so the sample is the same every time.
        use_cache: Load/save the per-language copies in data/processed/.

    Returns:
        DataFrame with article_id, title, content, category, date, source, language.
    """
    languages = list(languages or settings.SUPPORTED_LANGUAGES)
    frames, skipped = [], []
    for lang in languages:
        cache = settings.PROCESSED_DATA_DIR / f"ccnews_{lang}_{n_per_language}_seed{seed}.parquet"
        if use_cache and cache.exists():
            logger.info("Loading cached %s sample from %s", lang, cache.name)
            frames.append(pd.read_parquet(cache))
            continue

        logger.info("Sampling %d %s articles from CC-News...", n_per_language, lang)
        try:
            part = _sample_ccnews_language(lang, n_per_language, n_chunks, seed, min_words)
        except FileNotFoundError as err:
            logger.warning("Skipping '%s': %s", lang, err)
            skipped.append(lang)
            continue
        part["article_id"] = [f"ccnews_{lang}_{i:05d}" for i in range(len(part))]
        part = part[STANDARD_COLUMNS]
        if use_cache:
            settings.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
            part.to_parquet(cache, index=False)
        frames.append(part)

    if not frames:
        raise FileNotFoundError(f"No CC-News data could be loaded for {languages}.")
    if skipped:
        logger.warning("Loaded without: %s", ", ".join(skipped))
    return pd.concat(frames, ignore_index=True)


def load_all_datasets(**ccnews_kwargs) -> pd.DataFrame:
    """BBC (labelled categories) + CC-News (dates, languages) in one DataFrame."""
    bbc = load_bbc_dataset()
    ccnews = load_ccnews_dataset(**ccnews_kwargs)
    return pd.concat([bbc, ccnews], ignore_index=True)


class DataValidator:
    """Checks a NewsBot DataFrame for common data quality problems."""

    def __init__(self, required_columns=("title", "content")):
        self.required_columns = list(required_columns)

    def check_columns(self, df: pd.DataFrame) -> list:
        """Return the names of any required columns that are missing."""
        return [c for c in self.required_columns if c not in df.columns]

    def remove_duplicates(self, df: pd.DataFrame, column: str = "content"):
        """Drop rows with duplicate text. Returns (clean_df, number_removed)."""
        before = len(df)
        clean = df.drop_duplicates(subset=column).reset_index(drop=True)
        removed = before - len(clean)
        logger.info("Removed %d duplicate articles (%d -> %d)", removed, before, len(clean))
        return clean, removed

    def report(self, df: pd.DataFrame) -> dict:
        """Summary of missing values, empty texts, duplicates and lengths."""
        word_counts = df["content"].fillna("").astype(str).str.split().str.len()
        return {
            "rows": len(df),
            "missing_columns": self.check_columns(df),
            "missing_values": df.isnull().sum().to_dict(),
            "empty_articles": int((word_counts == 0).sum()),
            "duplicate_articles": int(df["content"].duplicated().sum()),
            "avg_word_count": float(word_counts.mean()) if len(df) else 0.0,
            "has_dates": "date" in df.columns and df["date"].notna().any(),
        }
