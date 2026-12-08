"""
NewsBot 2.0 - Configuration settings.

All paths, model names and thresholds live here so nothing is hard-coded
inside the src/ modules. Change a value here and every module picks it up.
"""

import os
from pathlib import Path

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"
MODELS_DIR = DATA_DIR / "models"
RESULTS_DIR = DATA_DIR / "results"

BBC_DATASET_PATH = RAW_DATA_DIR / "BBC News Train.csv"

# ---------------------------------------------------------------------------
# Preprocessing
# ---------------------------------------------------------------------------
MIN_TOKEN_LENGTH = 3  # tokens shorter than this are dropped (midterm used > 2)

# ---------------------------------------------------------------------------
# TF-IDF (same values as the midterm)
# ---------------------------------------------------------------------------
TFIDF_MAX_FEATURES = 3000
TFIDF_NGRAM_RANGE = (1, 2)
TFIDF_MIN_DF = 3
TFIDF_MAX_DF = 0.85

# ---------------------------------------------------------------------------
# Classification
# ---------------------------------------------------------------------------
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5
LOW_CONFIDENCE_THRESHOLD = 0.70  # below this, the article is flagged for human review

# ---------------------------------------------------------------------------
# Sentiment (VADER thresholds)
# ---------------------------------------------------------------------------
SENTIMENT_POSITIVE_THRESHOLD = 0.05
SENTIMENT_NEGATIVE_THRESHOLD = -0.05

# Emotion model (Hugging Face): anger, disgust, fear, joy, neutral, sadness, surprise
EMOTION_MODEL = "j-hartmann/emotion-english-distilroberta-base"
EMOTION_MAX_SENTENCES = 5  # title + first sentences scored per article (model reads short text)

# ---------------------------------------------------------------------------
# NER
# ---------------------------------------------------------------------------
SPACY_MODEL = "en_core_web_sm"
KEY_ENTITY_LABELS = ["PERSON", "ORG", "GPE"]
# Entity types used for relationships and the knowledge graph (no dates, numbers, money...)
GRAPH_ENTITY_LABELS = ["PERSON", "ORG", "GPE", "LOC", "FAC", "EVENT", "PRODUCT"]
GRAPH_MAX_ENTITIES_PER_ARTICLE = 10  # link only an article's most-mentioned entities
GRAPH_MIN_MENTIONS = 2               # drop entities seen in fewer articles than this
# Different spellings of the same entity -> one name (after "the" and dots are removed)
ENTITY_ALIASES = {
    "US": "United States", "U.S": "United States", "U.S.A": "United States",
    "USA": "United States", "America": "United States", "United States of America": "United States",
    "UK": "United Kingdom", "U.K": "United Kingdom", "Britain": "United Kingdom",
    "Great Britain": "United Kingdom",
    "EU": "European Union", "E.U": "European Union",
    "UN": "United Nations", "U.N": "United Nations",
}
# A one-word name that matches several people ("Trump": Donald, Ivanka, Eric...) is merged
# into the most-mentioned one if it is mentioned at least this many times as often as the next
GRAPH_SURNAME_DOMINANCE = 3

# ---------------------------------------------------------------------------
# Topic modeling
# ---------------------------------------------------------------------------
N_TOPICS = 10
TOPIC_METHOD = "lda"  # "lda" or "nmf"
TOPIC_RANGE = range(5, 16)      # topic counts tried by find_optimal_topics (5 to 15)
TOPIC_TOP_WORDS = 10            # words per topic for printing, names and coherence
# Words in almost every news story that would otherwise top every topic ("said" was in all
# five LDA topics in the first run). Removed on top of the standard English stopwords.
TOPIC_EXTRA_STOPWORDS = [
    "said", "say", "says", "saying", "told", "tell", "according", "mr", "mrs", "ms",
    "would", "could", "also", "year", "years", "new", "one", "two", "three", "last", "first",
    "time", "get", "got", "make", "made", "like", "just", "many", "much", "may", "might",
    "well", "way", "week", "day", "month", "going", "take", "think", "know", "want", "use",
    "used", "including", "since", "still", "even", "back", "come", "came", "need", "really",
    "thing", "lot", "good", "great", "people",
]

# ---------------------------------------------------------------------------
# Language models (Hugging Face model names)
# ---------------------------------------------------------------------------
SUMMARIZER_MODEL = "facebook/bart-large-cnn"
SUMMARIZER_MAX_INPUT_TOKENS = 1024  # BART's limit; longer articles are cut to this
SUMMARIZER_BATCH_SIZE = 8           # articles per BART batch (lower it if the GPU runs out of memory)
EXTRACTIVE_SENTENCES = {"brief": 1, "balanced": 3, "detailed": 5}  # fallback summary sizes
EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
EMBEDDING_BATCH_SIZE = 64
QUERY_EXPANSION_VOCAB_SIZE = 5000   # most common corpus words searched for related terms
DUPLICATE_SIMILARITY = 0.98         # embedding similarity above this = same story
QUERY_EXPANSION_METHOD = "embedding"  # "embedding", "wordnet" or "both" (WordNet added noise in testing)
ORIGINAL_QUERY_WEIGHT = 2.0         # the user's own words count this many times more than added words
WIKIPEDIA_MIN_SIMILARITY = 0.25     # a Wikipedia summary must be at least this close in meaning to the
                                    # article, or it's probably about something else ("Fox" -> the animal)

# Reference summaries for ROUGE scoring (two sets - see docs/technical_documentation.md)
# 1. BBC News Summary (Kaggle, https://www.kaggle.com/datasets/pariza/bbc-news-summary):
#    the zip as downloaded, or the unzipped folder. Its summaries are extractive.
BBC_SUMMARY_PATH = RAW_DATA_DIR / "bbc-news-summary.zip"
# 2. CNN/DailyMail test split (Hugging Face): human-written highlights. Note: BART-large-CNN
#    was fine-tuned on this dataset's training split, so it has a home-field advantage.
CNN_DM_REPO = "abisee/cnn_dailymail"
CNN_DM_TEST_FILE = "3.0.0/test-00000-of-00001.parquet"

# ---------------------------------------------------------------------------
# Multilingual
# ---------------------------------------------------------------------------
SUPPORTED_LANGUAGES = ["en", "es", "de", "it"]  # all from Multilingual CC-News
DEFAULT_TARGET_LANGUAGE = "en"
# MarianMT model name pattern, e.g. Helsinki-NLP/opus-mt-es-en
TRANSLATION_MODEL_PATTERN = "Helsinki-NLP/opus-mt-{src}-{tgt}"
TRANSLATION_MAX_TOKENS_PER_CHUNK = 200  # MarianMT reads ~512 tokens, but skips text in long chunks
                                        # (first run with 400: German translations 24% shorter)
TRANSLATION_BATCH_SIZE = 16             # chunks per GPU batch
TRANSLATION_MAX_CHARS = 2500            # translate only the first ~2,500 characters of long articles
                                        # (None = all; full articles take much longer)
MULTILINGUAL_EMBEDDING_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
LANGUAGE_MIN_RELIABLE_CHARS = 50        # shorter texts are flagged as unreliable
LANGUAGE_MIN_CONFIDENCE = 0.80

# ---------------------------------------------------------------------------
# Conversation
# ---------------------------------------------------------------------------
SUPPORTED_INTENTS = ["search", "summarize", "analyze", "compare", "explain", "help"]
MAX_SEARCH_RESULTS = 5
INTENT_MIN_CONFIDENCE = 0.40   # below this, keyword rules decide the intent instead of the model
TOPIC_MIN_SIMILARITY = 0.30    # an article "matches" a topic when its embedding similarity is at least this
SUMMARY_MAX_ARTICLES = 5       # how many of the best-matching articles a "summarize" answer reads
RECENT_DAYS = 30               # what "latest" / "recent" means

# ---------------------------------------------------------------------------
# API keys (read from environment variables - never commit real keys)
# See config/api_keys_template.txt
# ---------------------------------------------------------------------------
NEWS_API_KEY = os.getenv("NEWS_API_KEY", "")
HF_TOKEN = os.getenv("HF_TOKEN", "")

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
LOG_LEVEL = os.getenv("NEWSBOT_LOG_LEVEL", "INFO")
