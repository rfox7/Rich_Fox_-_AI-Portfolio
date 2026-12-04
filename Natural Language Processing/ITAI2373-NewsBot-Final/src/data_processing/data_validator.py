"""
Data loading and quality checks - from the midterm loading and EDA cells.

The midterm found 50 duplicate articles; removing them keeps the same story
from landing in both the train and test sets.
"""

import re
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


def _ccnews_files(fs, language):
    """Paths of the parquet files for one language (empty list if there is no copy)."""
    root = f"datasets/{CCNEWS_REPO}@{CCNEWS_REVISION.replace('/', '%2F')}/{language}"
    return sorted(fs.glob(f"{root}/**/*.parquet"))


def ccnews_month_coverage(language: str, use_cache: bool = True) -> pd.DataFrame:
    """Which months a language's full CC-News data covers, and where to find them.

    Reads only the date column of every file (small and quick) and returns one
    row per (file, row group, month) with the number of articles. Saved to
    data/processed/ so it is only worked out once.
    """
    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem

    cache = settings.PROCESSED_DATA_DIR / f"ccnews_coverage_{language}.parquet"
    if use_cache and cache.exists():
        return pd.read_parquet(cache)

    fs = HfFileSystem()
    files = _ccnews_files(fs, language)
    if not files:
        raise FileNotFoundError(
            f"No CC-News parquet copy for language '{language}' (French, for example, has none).")

    rows = []
    for path in files:
        with fs.open(path, "rb") as fh:
            pf = pq.ParquetFile(fh)
            dates = pd.to_datetime(pf.read(columns=["date_publish"]).column(0).to_pandas(),
                                   errors="coerce")
            start = 0
            for group in range(pf.num_row_groups):
                n = pf.metadata.row_group(group).num_rows
                months = dates.iloc[start:start + n].dt.to_period("M").value_counts()
                rows += [(path, group, str(m), int(c)) for m, c in months.items()]
                start += n
        logger.info("  %s: scanned dates in %s", language, path.split("/")[-1])

    coverage = pd.DataFrame(rows, columns=["file", "row_group", "month", "articles"])
    if use_cache:
        settings.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
        coverage.to_parquet(cache, index=False)
    return coverage


def shared_months(languages, min_articles_per_month: int = 500,
                  start_date: str = None, end_date: str = None) -> list:
    """Months where EVERY language has at least ``min_articles_per_month`` articles.

    This drops impossible dates (1945, 2053...) and months that only one or two
    languages cover, so comparisons over time line up across languages.
    """
    per_lang = {}
    for lang in languages:
        totals = ccnews_month_coverage(lang).groupby("month")["articles"].sum()
        per_lang[lang] = set(totals[totals >= min_articles_per_month].index)
    months = set.intersection(*per_lang.values()) if per_lang else set()
    if start_date:
        months = {m for m in months if m >= str(pd.Period(start_date, "M"))}
    if end_date:
        months = {m for m in months if m <= str(pd.Period(end_date, "M"))}
    return sorted(months)


def _sample_ccnews_language(language, months, n_articles, seed, min_words):
    """Take the same number of articles from each month for one language.

    For each month, reads random row groups that contain that month and keeps
    only that month's articles, until the month's share is filled. Reading many
    row groups also mixes in more news sites.
    """
    import random

    import pyarrow.parquet as pq
    from huggingface_hub import HfFileSystem

    fs = HfFileSystem()
    rng = random.Random(seed)
    coverage = ccnews_month_coverage(language)
    per_month = -(-n_articles // len(months))  # ceiling division
    # take at most ~1/4 of a month's share from any one row group, for variety
    per_group = max(10, per_month // 4)

    parts = []
    for month in months:
        groups = coverage[(coverage["month"] == month) & (coverage["articles"] >= 10)]
        groups = list(groups[["file", "row_group"]].itertuples(index=False, name=None))
        rng.shuffle(groups)
        got, pool = [], []
        for path, group in groups:
            with fs.open(path, "rb") as fh:
                table = pq.ParquetFile(fh).read_row_group(group, columns=CCNEWS_COLUMNS)
            part = clean_ccnews(table.to_pandas(), language, min_words)
            part = part[part["date"].dt.to_period("M").astype(str) == month]
            pool.append(part)
            got.append(part.sample(n=min(per_group, len(part)), random_state=seed))
            if sum(len(g) for g in got) >= per_month:
                break
        month_df = pd.concat(got, ignore_index=True) if got else pd.DataFrame()
        # Still short (the month sits in only a few row groups)? Top up from the
        # rest of the articles already read for this month.
        if 0 < len(month_df) < per_month:
            spare = pd.concat(pool, ignore_index=True)
            spare = spare[~spare["content"].isin(month_df["content"])]
            extra = spare.sample(n=min(per_month - len(month_df), len(spare)), random_state=seed)
            month_df = pd.concat([month_df, extra], ignore_index=True)
        if len(month_df) < per_month:
            logger.warning("  %s %s: only %d usable articles (wanted %d)",
                           language, month, len(month_df), per_month)
        if len(month_df):
            parts.append(month_df.sample(n=min(per_month, len(month_df)), random_state=seed))
        logger.info("  %s %s: %d articles from %d row groups", language, month,
                    len(parts[-1]) if len(month_df) else 0, len(got))

    df = pd.concat(parts, ignore_index=True).drop_duplicates(subset="content")
    return df.sample(n=min(n_articles, len(df)), random_state=seed).reset_index(drop=True)


def load_ccnews_dataset(languages=None, n_per_language: int = 2000,
                        start_date: str = None, end_date: str = None,
                        min_articles_per_month: int = 500, min_words: int = 80,
                        seed: int = settings.RANDOM_STATE, use_cache: bool = True) -> pd.DataFrame:
    """Load a dated CC-News sample that lines up across languages month by month.

    Steps:
        1. For each language, scan the dates of the full data (once; saved to data/processed/).
        2. Keep only months that every language covers well (``shared_months``).
        3. Take the same number of articles from each of those months, per language.

    The first run takes a few minutes; later runs load the saved copies instantly.
    A language Hugging Face has no parquet copy for (French, for example) is
    skipped with a warning.

    Args:
        languages: Language codes, default settings.SUPPORTED_LANGUAGES (en, es, de, it).
        n_per_language: Articles to keep per language (split evenly across months).
        start_date, end_date: Optional limits, e.g. "2016-09-01", "2017-03-31".
        min_articles_per_month: A month counts as covered when each language has
            at least this many articles in it in the full data.
        min_words: Skip very short articles.
        seed: Random seed so the sample is the same every time.
        use_cache: Load/save the copies in data/processed/.

    Returns:
        DataFrame with article_id, title, content, category, date, source, language.
    """
    languages = list(languages or settings.SUPPORTED_LANGUAGES)

    available, skipped = [], []
    for lang in languages:
        try:
            ccnews_month_coverage(lang, use_cache=use_cache)
            available.append(lang)
        except FileNotFoundError as err:
            logger.warning("Skipping '%s': %s", lang, err)
            skipped.append(lang)
    if not available:
        raise FileNotFoundError(f"No CC-News data could be loaded for {languages}.")

    months = shared_months(available, min_articles_per_month, start_date, end_date)
    if not months:
        raise ValueError(
            f"No month where all of {available} have {min_articles_per_month}+ articles. "
            "Try a lower min_articles_per_month or fewer languages.")
    logger.info("Shared months for %s: %s to %s (%d months)",
                ", ".join(available), months[0], months[-1], len(months))

    frames = []
    for lang in available:
        key = f"{months[0]}_{months[-1]}_{len(months)}m"
        cache = settings.PROCESSED_DATA_DIR / f"ccnews_{lang}_{n_per_language}_{key}_seed{seed}.parquet"
        if use_cache and cache.exists():
            logger.info("Loading cached %s sample from %s", lang, cache.name)
            frames.append(pd.read_parquet(cache))
            continue
        logger.info("Sampling %d %s articles across %d months...", n_per_language, lang, len(months))
        part = _sample_ccnews_language(lang, months, n_per_language, seed, min_words)
        part["article_id"] = [f"ccnews_{lang}_{i:05d}" for i in range(len(part))]
        part = part[STANDARD_COLUMNS]
        if use_cache:
            settings.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)
            part.to_parquet(cache, index=False)
        frames.append(part)

    if skipped:
        logger.warning("Loaded without: %s", ", ".join(skipped))
    return pd.concat(frames, ignore_index=True)


def load_all_datasets(**ccnews_kwargs) -> pd.DataFrame:
    """BBC (labelled categories) + CC-News (dates, languages) in one DataFrame."""
    bbc = load_bbc_dataset()
    ccnews = load_ccnews_dataset(**ccnews_kwargs)
    return pd.concat([bbc, ccnews], ignore_index=True)


# ---------------------------------------------------------------------------
# Reference summaries for ROUGE scoring (notebook 04)
# ---------------------------------------------------------------------------
_GLUED_SENTENCE = re.compile(r'(?<=[a-z0-9%)])([.!?]["\']?)(?=[A-Z"])')


def _read_text(raw: bytes) -> str:
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def _fix_glued_sentences(text: str) -> str:
    """The Kaggle summaries join sentences with no space ("profits.The firm");
    put the space back so sentence splitting and ROUGE work."""
    return _GLUED_SENTENCE.sub(r"\1 ", text).strip()


def _summary_file_key(path: str):
    """('business', '001.txt', 'articles'|'summaries') for a file in the Kaggle layout, else None."""
    parts = path.replace("\\", "/").split("/")
    if len(parts) < 3 or not parts[-1].endswith(".txt"):
        return None
    kind = parts[-3].lower()
    if kind == "news articles":
        return parts[-2].lower(), parts[-1], "articles"
    if kind == "summaries":
        return parts[-2].lower(), parts[-1], "summaries"
    return None


def load_bbc_summary_dataset(path: Path = settings.BBC_SUMMARY_PATH) -> pd.DataFrame:
    """BBC News Summary (Kaggle): 2,225 BBC articles, each with a reference summary.

    Accepts the zip as downloaded from Kaggle or the unzipped folder. The download
    has the files twice (two nested copies), so matches are de-duplicated.

    Returns:
        DataFrame with article_id, category, title, content (the article without
        its title line) and reference (the summary). The reference summaries are
        extractive - sentences copied from the article.
    """
    import zipfile

    path = Path(path)
    files = {}
    if path.is_file() and path.suffix == ".zip":
        with zipfile.ZipFile(path) as zf:
            for name in zf.namelist():
                key = _summary_file_key(name)
                if key and key not in files:
                    files[key] = _read_text(zf.read(name))
    elif path.is_dir():
        for file in path.rglob("*.txt"):
            key = _summary_file_key(str(file))
            if key and key not in files:
                files[key] = _read_text(file.read_bytes())
    else:
        raise FileNotFoundError(
            f"Can't find {path}. Download the zip from "
            "https://www.kaggle.com/datasets/pariza/bbc-news-summary and save it as "
            "data/raw/bbc-news-summary.zip (or unzip it there and pass the folder)."
        )

    rows = []
    for (category, name, kind), text in files.items():
        if kind != "articles" or (category, name, "summaries") not in files:
            continue
        lines = [ln.strip() for ln in text.strip().splitlines()]
        body = " ".join(ln for ln in lines[1:] if ln)
        rows.append({
            "article_id": f"{category}_{name[:-4]}",
            "category": category.capitalize(),
            "title": lines[0] if lines else "",
            "content": body,
            "reference": _fix_glued_sentences(" ".join(files[(category, name, "summaries")].split())),
        })
    if not rows:
        raise ValueError(f"No 'News Articles' / 'Summaries' file pairs found in {path}")
    df = pd.DataFrame(rows).sort_values("article_id").reset_index(drop=True)
    logger.info("Loaded %d BBC articles with reference summaries", len(df))
    return df


def load_cnn_dailymail(n_articles: int = 200, seed: int = settings.RANDOM_STATE,
                       max_words: int = None) -> pd.DataFrame:
    """A random sample of the CNN/DailyMail **test** split from Hugging Face.

    The reference summaries are the human-written bullet-point highlights.
    BART-large-CNN was fine-tuned on this dataset's *training* split, so it has a
    home-field advantage here even though it never saw these test articles.

    Args:
        max_words: optionally drop articles longer than this (keeps BART fast).

    Returns:
        DataFrame with article_id, content and reference.
    """
    from huggingface_hub import hf_hub_download

    file = hf_hub_download(settings.CNN_DM_REPO, settings.CNN_DM_TEST_FILE, repo_type="dataset",
                           token=settings.HF_TOKEN or None)
    df = pd.read_parquet(file).rename(columns={"id": "article_id", "article": "content",
                                               "highlights": "reference"})
    if max_words:
        df = df[df["content"].str.split().str.len() <= max_words]
    df = df.sample(n=min(n_articles, len(df)), random_state=seed).reset_index(drop=True)
    df["reference"] = df["reference"].str.replace(r"\s*\n\s*", " ", regex=True).str.strip()
    logger.info("Loaded %d CNN/DailyMail test articles", len(df))
    return df[["article_id", "content", "reference"]]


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
