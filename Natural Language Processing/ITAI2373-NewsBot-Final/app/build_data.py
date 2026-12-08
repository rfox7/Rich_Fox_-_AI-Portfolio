"""
Build the data the local web app needs - run once (or again to refresh).

    python -m app.build_data                       # English CC-News, 2,000 articles (~10-15 min)
    python -m app.build_data --collection bbc      # BBC only: no download, ~3-5 min, no dates
    python -m app.build_data --articles 1000       # smaller and faster

What it does:
    1. trains the classifier and topic model on BBC News (data/raw/BBC News Train.csv),
    2. loads the news collection the chat answers from,
    3. predicts categories, scores tone, encodes the articles for search, builds the
       knowledge graph,
    4. saves it all to data/models/newsbot_app/ (git ignores this folder).

Runs on a CPU. In Colab you can run it with a GPU instead and download the folder:
    !python -m app.build_data
    !cd data/models && zip -r /content/newsbot_app.zip newsbot_app
"""

import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from config import settings  # noqa: E402


def build(collection: str = "ccnews", n_articles: int = 2000, reference_date: str = None,
          folder=None, bbc_path=None) -> Path:
    from src.data_processing.data_validator import (DataValidator, load_bbc_dataset,
                                                    load_ccnews_dataset)
    from src.newsbot_system import NewsBot2System

    bbc_path = Path(bbc_path or settings.BBC_DATASET_PATH)
    if not bbc_path.exists():
        sys.exit(f"BBC training data not found: {bbc_path}\n"
                 "Download 'BBC News Train.csv' from Kaggle (learn-ai-bbc) into data/raw/.")

    start = time.time()
    print("1/4 Training the classifier and topic model on BBC News...")
    bbc, _ = DataValidator().remove_duplicates(load_bbc_dataset(bbc_path))
    bot = NewsBot2System(n_topics=10, use_transformers=False)   # no BART needed to build
    bot.train_classifier(bbc)      # with cross-validation, as in notebooks 02 and 07
    print(f"    done ({time.time() - start:.0f}s)")

    print(f"2/4 Loading the news collection ({collection})...")
    if collection == "bbc":
        news = bbc.copy()
        reference_date = None
    else:
        news = load_ccnews_dataset(languages=["en"], n_per_language=n_articles,
                                   start_date="2015-06-01", end_date="2017-03-31")
        reference_date = reference_date or "2016-12-31"
    print(f"    {len(news):,} articles ({time.time() - start:.0f}s)")

    print("3/4 Categories, tone, search vectors and knowledge graph (a few minutes on a CPU)...")
    bot.index_articles(news, reference_date=reference_date)
    print(f"    done ({time.time() - start:.0f}s)")

    print("4/4 Saving...")
    out = bot.save(folder)
    print(f"Saved to {out} in {time.time() - start:.0f}s. Start the app with:  python -m app.web")
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description="Build the NewsBot web app data")
    parser.add_argument("--collection", choices=["ccnews", "bbc"], default="ccnews",
                        help="news the chat answers from (default: English CC-News, 2015-2017)")
    parser.add_argument("--articles", type=int, default=2000, help="CC-News articles (default 2000)")
    parser.add_argument("--reference-date", default=None,
                        help='"today" for questions like "this week" (default 2016-12-31 for CC-News)')
    parser.add_argument("--folder", default=None, help="where to save (default data/models/newsbot_app)")
    args = parser.parse_args(argv)
    build(args.collection, args.articles, args.reference_date, args.folder)


if __name__ == "__main__":
    main()
