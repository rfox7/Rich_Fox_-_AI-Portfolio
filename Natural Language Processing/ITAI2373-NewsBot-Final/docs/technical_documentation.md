# NewsBot 2.0 – Technical Documentation

> Also submitted as `reports/FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf`; the API reference ([api_reference.md](api_reference.md)) is its appendix.
> Contents: overview, architecture, data, design decisions, installation, configuration, API reference, evaluation results, testing, limitations and ethics.

**Team:** Sergio Sanchez & Richard Fox · ITAI 2373 · Houston City College · December 2026

---

## 1. Overview

NewsBot 2.0 is a news analysis system built in Python. It reads news articles and works out:

- **what they're about** (category, with a confidence score and the words behind it)
- **how they feel** (positive/negative tone and emotions, and how that changes week to week)
- **who and what is in them** (people, organizations, places) and **how those are connected**
- **short summaries and headlines**, **search by meaning**, related words for searches, and **added context** for an article (related stories, background on key names, how its tone compares)
- **answers to questions in plain English** ("Show me positive tech news from this week"), with follow-ups and two-part questions
- **the main topics** in the news and how they rise and fall over time
- **news in Spanish, German and Italian**: detect the language, translate to English, check the translation, compare coverage, and point out local names an English reader may not know

It grows out of our midterm NewsBot, which classified BBC News articles with 95.1% accuracy.

---

## 2. Architecture

```
            ┌─────────────────────────────┐
 Articles ─►│ data_processing             │  load + check data (BBC, CC-News),
            │  data_validator, text_      │  clean text, TF-IDF features
            │  preprocessor, feature_     │
            │  extractor                  │
            └──────────────┬──────────────┘
                           ▼
            ┌─────────────────────────────┐
            │ analysis                    │  classifier (ensemble, multi-label)
            │                             │  sentiment over time, unusual weeks,
            │                             │  emotions, entities, relationships,
            │                             │  knowledge graph, topics
            └──────────────┬──────────────┘
                           ▼
 ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
 │ language_models  │  │ multilingual     │  │ conversation     │
 │ summaries, search│  │ detect, translate│  │ intents, queries │
 └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
          └─────────────────────┼─────────────────────┘
                                ▼
            ┌─────────────────────────────┐
            │ NewsBot2System              │  every module in one object: analyze
            │ (src/newsbot_system.py)     │  one article or a batch, report, chat
            └──────────────┬──────────────┘
                           ▼
            ┌─────────────────────────────┐
            │ utils: charts, evaluation,  │
            │ export (JSON/MD/CSV), timing│
            └─────────────────────────────┘
```

| Component | File | Course module | What it does | Status |
|---|---|---|---|---|
| Data loading and checks | `src/data_processing/data_validator.py` | 1 | Loads BBC and CC-News into the same columns; removes duplicates; data-quality report | ✅ |
| Text cleaning | `src/data_processing/text_preprocessor.py` | 2 | Lowercase, remove links/numbers/symbols, stopwords, lemmatize | ✅ (from midterm) |
| Features | `src/data_processing/feature_extractor.py` | 3 | TF-IDF (1–2 word phrases) + sentiment + length features | ✅ (from midterm) |
| Classifier | `src/analysis/classifier.py` | 7 | Category, confidence, explanation, multi-label, batch | ✅ upgraded |
| Sentiment | `src/analysis/sentiment_analyzer.py` | 6 | Tone per article, tone over time, unusual weeks, emotions | ✅ |
| Entities and relationships | `src/analysis/ner_extractor.py` | 5, 8 | Named entities, who-did-what relationships, knowledge graph, connections | ✅ |
| Topics | `src/analysis/topic_modeler.py` | 9 | LDA/NMF topics, human names, best topic count by c_v coherence, topics over time, clusters vs categories, interactive chart | ✅ |
| Summaries | `src/language_models/summarizer.py` | 10 | Extractive and BART summaries (3 lengths), multi-article summary, headlines | ✅ |
| Search | `src/language_models/embeddings.py` | 10 | Embeddings (saved to disk), search by meaning, similar articles, keyword search for comparison, query expansion, story clusters (KMeans on the embeddings) | ✅ |
| Enhancement and insights | `src/language_models/generator.py` | 10–11 | Related articles, entity background, tone vs. category; plain-English findings across many articles; information gaps in a topic's coverage | ✅ |
| ROUGE | `src/utils/evaluation.py` | 10 | ROUGE-1/2/L per summary and averaged per method | ✅ |
| Multilingual | `src/multilingual/` | 11 | Language detection (confidence, reliable flag, accuracy report), MarianMT translation in chunks, back-translation quality (BLEU, chrF, embedding similarity), cross-language comparison, cultural context, the same story in different languages | ✅ |
| Conversation | `src/conversation/` | 12 | Intent classifier, question details, follow-ups, two-part questions, reply templates | ✅ |
| Charts | `src/utils/visualization.py` | – | Confusion matrix, tone timeline (unusual weeks circled), topic trends, knowledge graph (sizes scaled to the largest entity; unlinked entities listed underneath). Each also as an interactive plotly page; `save_as` writes PNG/HTML to `data/results/` | ✅ |
| Web app | `app/build_data.py`, `app/web.py`, `notebooks/08_Web_App.ipynb` | – | Gradio page with Analyze, Chat, Explore (story groups, coverage gaps) and About tabs; runs on your own computer (no GPU needed) or inside Colab (notebook 08, private); loads a saved build in seconds | ✅ |

---

## 3. Data

| | BBC News | Multilingual CC-News |
|---|---|---|
| Source | Kaggle: BBC News Classification | Hugging Face: `intfloat/multilingual_cc_news` |
| Size used | 1,440 articles (50 duplicates removed) | about 2,000 articles each in English, Spanish, German, Italian |
| Labels | 5 categories | none |
| Dates / capitalization | none / all lowercase | every article / normal |
| Used for | training the classifier | everything over time, entities, languages |

**How the CC-News sample is picked** (`load_ccnews_dataset()`):
1. Read only the date column of each language's full data, to see which months it covers (saved to `data/processed/`).
2. Keep the months that all four languages share, with at least 500 articles each. This also removes impossible dates (1945, 2053). Result: 16 months, June 2015 – March 2017.
3. Take the same number of articles from each month (125 per language), reading many small chunks so the sample mixes many websites. If a month comes up short, top it up from articles already read.

French was planned but dropped, because Hugging Face has no parquet copy of French CC-News.

**Reference summaries for ROUGE (notebook 04).** Neither main dataset has reference summaries, so two more sets are used:

| | BBC News Summary (Kaggle, pariza) | CNN/DailyMail 3.0.0, test split (Hugging Face) |
|---|---|---|
| Loader | `load_bbc_summary_dataset(path)` – the zip or unzipped folder | `load_cnn_dailymail(n_articles=200, max_words=800)` |
| Size used | 2,225 articles; 200 scored (40 per category) | 200 random articles of ≤ 800 words |
| References | extractive (copied sentences) | written by people (highlights) |
| Favors | extractive methods | BART (fine-tuned on the training split) |

The Kaggle zip holds every file twice (two nested copies), so the loader keeps one of each. Its summaries join sentences with no space ("profits.The firm"), so the loader puts the space back. BBC News Summary has real headlines and normal capitalization, so it's also the corpus for search and enhancement.

---

## 4. Design decisions

| Decision | Why |
|---|---|
| **Soft-voting ensemble** of Naive Bayes, Logistic Regression and SVM | Averaging three models' probabilities lets two outvote one mistake. It ties the SVM on the test set (95.1%) and beats it on cross-validation (97.1% vs 96.6%) with less spread. |
| **Pick the best model by cross-validation**, not the test set | The test set has only 288 articles, so one article = 0.35%. Five-fold cross-validation is a fairer comparison. |
| **Train on BBC only, then label CC-News** | Only BBC has categories. Labelling CC-News with the trained model also shows how well it handles unfamiliar news. |
| **Article tone = average of sentence scores** | Scoring a whole article at once with VADER pushed 73% of BBC articles past ±0.9, hiding real differences. Sentence averages give a realistic spread. The classifier keeps the original whole-text scores so its accuracy is unchanged. |
| **Emotions scored on the title + first 5 sentences**, one sentence at a time | The emotion model was trained on short texts; scoring sentences and averaging matches how it was trained and keeps run time reasonable (~10,000 sentences for 2,000 articles). |
| **Show the strongest emotion apart from neutral** | About half of news text is neutral, so "neutral" would win almost every article. |
| **Unusual weeks = z-score ≥ 2**, plus the headlines behind each flag | Simple and explainable. With 62 weeks, ~3 flags are expected by chance, so each flag is checked against its headlines before calling it an event. |
| **Rule-based relationships from the dependency parse** | Subject–verb–object rules are fast, need no training data, and each result can be traced back to its sentence. |
| **Knowledge graph links only each article's 10 most-mentioned entities** and drops entities seen in fewer than 2 articles | Linking every pair in every article creates hundreds of thousands of weak links and an unreadable graph. |
| **Merge a lone surname into the matching full name** | Articles say "Donald Trump" once, then "Trump". When several people share a surname (Donald, Ivanka and Eric Trump), it goes to the one mentioned at least 3× more than the next; close calls and place names are never merged. |
| **Clean up entity names before building the graph** | The first real run showed the same place under four names ("US", "U.S", "United States", "America"), photo credits ("Brendan McDermid / Reuters") and a website's own name on every page ("Automotive World", 104 articles). Spelling variants are mapped to one name, credits and links are dropped, and a site's own name is ignored on its own pages. |
| **English only for sentiment, emotions and relationships** | VADER, the emotion model and `en_core_web_sm` are English models. Other languages need translating first (notebook 05). |
| **Load BART with `AutoModelForSeq2SeqLM` + `generate()`**, not `pipeline("summarization")` | Transformers v5 (what Colab installs) removed the summarization and translation pipelines. Loading the model directly works on v4 and v5. BART-large-CNN's own settings (4 beams, length penalty 2.0, no repeated 3-word phrases) are passed explicitly. |
| **Extractive fallback = sum of TF-IDF word weights per sentence**, top sentences kept in original order | Needs no download or GPU, so summaries still work if BART can't load or runs out of memory. TF-IDF is fitted on the article's own sentences, so words that matter in this article score highest. |
| **Three summary lengths** (brief 20–60, balanced 40–120, detailed 80–200 new tokens; extractive 1 / 3 / 5 sentences) | Matches the requirement for adjustable length. Very short inputs get a smaller limit so BART doesn't pad. |
| **Input cut to 1,024 tokens** | BART's limit. News puts the main facts first, so the cut part is usually background. |
| **ROUGE on two reference sets plus a Lead-3 baseline** | Each set favors one method (see Data). Lead-3 (first 3 sentences) is the standard news baseline, so it shows whether a method beats the simplest option. Words are stemmed before matching. |
| **all-MiniLM-L6-v2 embeddings, normalized** | Small (90 MB) and fast; with normalized vectors, cosine similarity is a dot product. Vectors are saved to `data/processed/embeddings_<name>.npz` with a fingerprint of the model and texts, so they're reused only if nothing changed. |
| **Skip near-copies in results** (similarity > 0.98) | BBC has duplicate articles, which would otherwise fill the top results. |
| **Keep a plain keyword (TF-IDF) search** | It's the "before" in the comparison that shows what embeddings and query expansion add. |
| **Query expansion from the corpus's own words** (embedding neighbors + WordNet synonyms the articles actually use) | WordNet alone suggests dictionary words the articles never use ("economy" → "thriftiness"). Nearest words in the embedding space give related news words (inflation, growth). Spelling variants (economic, economies) are skipped because they add nothing. |
| **Entity background from our own articles, Wikipedia optional** | Article counts and main category always work offline. Wikipedia's summary API adds a description when there's internet, but describes the entity today, not in 2004–2005. |
| **Expansion: embedding neighbors only by default; the user's words weigh 2×; skip variants of already-added words** | First run: WordNet added the wrong sense ("film" → "shoot", "economy" → "saving"), the embedding list included near-duplicates (movie/movies, voters/voter), and expansion lowered the share of results in the right category (film: 1.0 → 0.7 for keyword search). |
| **Entity names in enhancement: drop titles, match a lone first/last name to the article's full name, look up only multi-word person names on Wikipedia, and keep a Wikipedia summary only if it's close in meaning to the article (≥ 0.25)** | First run: "Fox" (Liam Fox) got the Wikipedia page for the animal, and "Sandra" and "Mrs Howard" were counted apart from "Sandra Howard". |
| **Headline = first complete sentence of a short BART summary** | First run: cutting BART at 20 tokens left headlines unfinished ("…contraction in"). |
| **Reset BART's built-in max_length/min_length** | Lengths are set with max_new_tokens/min_new_tokens; the model's own 142/56 settings made Transformers print a warning on every call. |
| **Intent = TF-IDF + Logistic Regression on 20 example questions per intent, keyword rules when confidence < 0.40** | Fast, explainable, no download. Keyword rules rescue questions the model is unsure about. Accuracy is measured on 48 separate test questions written with different wording, so it isn't inflated by testing on training questions. |
| **Details from keyword lists + spaCy for names** (plus the knowledge graph's names for lowercase questions) | Categories, tone words and time periods are a short, known list; names are open-ended, so spaCy finds them. "More positive than" and "how negative" are treated as measurements, not filters. |
| **Follow-up = starts like one ("what about", "only", "now") or refers back ("them", "it") without a new subject** | A new detail replaces the old one of the same kind; everything else carries over, so "What about last month?" keeps Tech + positive and only changes the period. |
| **Split two-part questions only where the next word starts a new request** | "Summarize tech news and compare it with business" splits; "Compare Apple and Google" doesn't. "It" in the second part refers to the first part's subject. |
| **"Today" = a fixed date inside the data** (31 Dec 2016 in notebook 06), and nothing after it is used | The news is historical. March 2017, the real end of the data, is mostly one website's press releases. The first run showed 2017 press releases answering questions about "tech news". |
| **Knowledge-graph names only match questions if they aren't ordinary words; acronyms must be in capitals** | First run: the graph held "Tech" and "WHO", so "tech news" required a mention of "Tech" and "who is…" looked up the World Health Organization. |
| **Charts: matplotlib PNGs + plotly HTML pages, both saved to `data/results/`** | PNGs go in the docs and slides. Plotly could also make PNGs, but only with kaleido, which needs Chrome and is unreliable in Colab, so the PNGs come from matplotlib. The HTML pages load plotly from the internet, so each is ~15 KB, and `.gitignore` lets `data/results/*.png` and `*.html` into GitHub (other results stay local). |
| **LDA on word counts, NMF on TF-IDF; both tried** | The project asks for LDA; NMF often gives cleaner topics on short news. Comparing them on the same data shows which works better here (NMF). |
| **Remove news filler words** ("said", "year", "mr"…) before topic modeling | In the first version, "said" was in all five LDA topics. |
| **Pick the topic count by c_v coherence (5–15)**, but also show 5 topics | Coherence measures whether a topic's words really appear together. 5 topics matches BBC's categories, so the clusters can be checked against them. |
| **Name topics automatically** from their top words and a theme word list ("Politics: labour, election") | Readable labels in tables, charts and the docs without hand-naming every run; no match → the first three words. `set_topic_names()` overrides. |
| **Topic trends: each article's topic weights scaled to add to 1, then averaged per month** | NMF weights have no fixed scale, so long articles would otherwise count more. Months with under 20 articles are left out. |
| **Language detection: langdetect with a fixed seed; "reliable" only with 50+ characters and 0.80+ confidence** | langdetect is random without a seed. Headlines are often too short for a sure guess, so the flag tells later steps when not to trust it. Without langdetect the result is "unknown" (the first version fell back to rules that called French "Spanish"). |
| **MarianMT loaded with `AutoModelForSeq2SeqLM`; articles split into chunks of whole sentences (≤ 400 tokens) and translated in shared GPU batches** | Free, no API key, one model per language pair. Transformers v5 removed `pipeline("translation")`. MarianMT reads ~512 tokens, so longer text would be cut off. Batching the chunks of many articles together is much faster than one article at a time. Pairs with no model go through English. |
| **Translation safeguards: chunks of ≤ 200 tokens, `no_repeat_ngram_size=4`, re-translate a runaway chunk sentence by sentence, repair garbled accents first** | The first run had loops, German translations 24% shorter than the originals (text skipped in long chunks), and Spanish pages with garbled accents ("LÃ³pez"). |
| **Reset MarianMT's built-in max_length** | Lengths are set with max_new_tokens; the model's own 512 made Transformers print a warning for every batch (second run). |
| **The notebooks' first cell updates an existing copy of the repo (fetch + reset to GitHub) and stops if old code is already loaded** | Twice, a still-connected Colab runtime ran old code after a fix was pushed (`cannot import name 'fix_mojibake'`, `unexpected keyword argument 'min_similarity'`), because the cell only cloned when the folder was missing. Files git ignores (the uploaded BBC CSV) are kept. |
| **Same story across languages: match on the original text with a multilingual embedding model, within ±3 days, then translate only the matches** | Translating all ~8,000 articles would take hours on a free GPU; the multilingual model compares languages directly in seconds. The date window stops two different stories on the same theme (two football matches) being paired. |
| **Translation quality by back-translation: BLEU, chrF and multilingual-embedding similarity** | No reference translations exist for CC-News. Translating back and comparing shows what got lost. BLEU is strict about wording, chrF less so, and embedding similarity checks meaning; the multilingual model can also compare the original with the English translation directly. |
| **Compare languages on the English versions** (tone, names, one shared topic model) | VADER, spaCy `en_core_web_sm` and the topic model are English tools; one shared topic model lets topic shares be compared directly. |
| **"Needs context" = English news rarely mentions the name** (fewer than 2 of 2,000 English articles) | A data-driven test of what an English reader is unlikely to know, instead of a hand-made list. Wikipedia explanations are kept only if they're close in meaning to the article. |
| **Tone compared within the same category** | Politics is more negative than Sport overall, so "more negative than 80% of Politics articles" means more than comparing with all news. |
| **One `NewsBot2System` object holds every module; big models load on first use** | Starting the system is quick, and a notebook that never summarizes never downloads BART. `components()` shows what is ready. |
| **Each analysis step runs separately, with its time and any error recorded** | One failing step (say, Wikipedia is unreachable) leaves the rest of the article's analysis intact, and the timings come for free. |
| **Other languages are translated first, then analyzed like English** | Every analysis tool after language detection is English-only (see the multilingual section). |
| **Batch analysis runs the GPU steps in batches first** (translation per language, summaries), then each article | Batching is much faster on a GPU than one article at a time; a failed batch is retried article by article. |
| **Collections without categories (CC-News) get predicted ones, marked `category_source = "predicted"`** | Search, insights and conversation all need a category; the report says the categories are predicted. Found when the enhancer crashed on CC-News's empty category column. |
| **Report saved as JSON (for code), Markdown (for people, with chart links) and CSV (the batch table)** | Each fits a different use: re-loading, reading or pasting into the docs, and spreadsheets. |
| **Web app runs locally (Gradio on 127.0.0.1, `share=False`) from a saved build** | No hosting account and no online copy of the Kaggle-derived model. Training plus indexing takes 15–25 min, so it's done once (`app/build_data.py`, `NewsBot2System.save()`) and the app loads in seconds. |
| **Colab version (notebook 08) shows the app inside the notebook with `share=False`** | Gradio uses Colab's own connection, so only the person running the notebook can see it, with no public link. The build can be downloaded as a zip and uploaded next time, or used on a laptop. Run all doesn't stop the app or download anything unless asked (`DOWNLOAD_BUILD`; the stop cell is commented out). |
| **App defaults suit a CPU: key-sentence summary unless "AI summary" is ticked; translation only for non-English articles** | BART takes ~27 s per article on Colab's CPU (notebook 07); everything else is under a second. Found that the summarizer kept using BART once loaded even when switched off - fixed (`_load` checks the switch first). |
| **Cultural context in the system uses the knowledge graph's article counts as the English reference** | Without a reference, every place counted as "needs context" (even London). The graph already counts how many English articles mention each name. |
| **Timing: the batched methods a real run uses, model loading timed separately, slow CPU steps timed on fewer articles and scaled up** | Loading happens once per session, and BART on a CPU would take ~30 min for 100 articles. |

---

## 5. Installation

Full steps, speeds and troubleshooting: [deployment_guide.md](deployment_guide.md).

**Data (both from Kaggle, free account):**
- `BBC News Train.csv` from [BBC News Classification](https://www.kaggle.com/competitions/learn-ai-bbc/data): every notebook asks for it.
- [BBC News Summary](https://www.kaggle.com/datasets/pariza/bbc-news-summary) zip: notebook 04 only.
- CC-News and CNN/DailyMail download from Hugging Face automatically.

**Google Colab (recommended)**
1. Open a notebook from the README's **Open in Colab** badges.
2. Choose **Runtime → Change runtime type → T4 GPU** for notebooks 02 and 04–08; 01 and 03 run on a CPU.
3. Run the first cell. It clones the repo (or updates an existing copy), installs `requirements.txt`, downloads the spaCy model and NLTK data, and asks for `BBC News Train.csv`.
4. **Runtime → Run all.**

**Your own computer** (Python 3.10–3.12; 3.12 recommended)
```
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
```
Then put `BBC News Train.csv` in `data/raw/` and run `pytest` (147 tests). Open the notebooks with `jupyter notebook notebooks/`.

**Web app:** in Colab, notebook 08. Locally, `python -m app.build_data` once (~15–25 min), then `python -m app.web` (http://127.0.0.1:7860), or `run_app.bat` on Windows. No GPU needed.

**Requirements:** pandas, numpy, scikit-learn, joblib, nltk, spacy, gensim, pyLDAvis, huggingface_hub, pyarrow, transformers, torch, sentence-transformers, sentencepiece, sacremoses, sacrebleu, rouge-score, langdetect, networkx, matplotlib, seaborn, plotly, wordcloud, gradio, jupyter, pytest (minimum versions in `requirements.txt`).

---

## 6. Configuration

All settings are in `config/settings.py`. The ones most likely to be changed:

| Setting | Default | What it controls |
|---|---|---|
| `PROJECT_ROOT`, `DATA_DIR`, `RAW_DATA_DIR`, `PROCESSED_DATA_DIR`, `MODELS_DIR`, `RESULTS_DIR` | project folder, `data/`, `data/raw`, `data/processed`, `data/models`, `data/results` | Where data, saved models (incl. the web app's build in `data/models/newsbot_app`) and results go |
| `BBC_DATASET_PATH` | `data/raw/BBC News Train.csv` | The BBC training data |
| `MIN_TOKEN_LENGTH` | 3 | Shorter words are dropped when cleaning text |
| `LOW_CONFIDENCE_THRESHOLD` | 0.70 | Below this confidence, an article is flagged for human review |
| `TFIDF_MAX_FEATURES`, `TFIDF_NGRAM_RANGE` | 3000, (1, 2) | Size of the classifier's vocabulary; single words and two-word phrases |
| `TFIDF_MIN_DF`, `TFIDF_MAX_DF` | 3, 0.85 | A word must appear in at least 3 articles and at most 85% of them |
| `TEST_SIZE`, `CV_FOLDS`, `RANDOM_STATE` | 0.20, 5, 42 | Train/test split, cross-validation folds, repeatable results |
| `SENTIMENT_POSITIVE_THRESHOLD`, `SENTIMENT_NEGATIVE_THRESHOLD` | +0.05, −0.05 | Cutoffs for positive / neutral / negative |
| `EMOTION_MODEL`, `EMOTION_MAX_SENTENCES` | `j-hartmann/emotion-english-distilroberta-base`, 5 | Emotion model and how many sentences per article it reads |
| `SPACY_MODEL` | `en_core_web_sm` | spaCy model for entities and parsing |
| `KEY_ENTITY_LABELS` | PERSON, ORG, GPE | Entity types shown as an article's "key" people, organizations and places |
| `ENTITY_ALIASES` | US/USA/America → United States, UK/Britain → United Kingdom, EU, UN | Different spellings merged into one name |
| `GRAPH_SURNAME_DOMINANCE` | 3 | A lone surname ("Trump") is merged into the most-mentioned full name if it is mentioned at least 3× as often as the next one |
| `GRAPH_ENTITY_LABELS` | PERSON, ORG, GPE, LOC, FAC, EVENT, PRODUCT | Entity types used for relationships and the graph |
| `GRAPH_MAX_ENTITIES_PER_ARTICLE`, `GRAPH_MIN_MENTIONS` | 10, 2 | Keeps the knowledge graph readable |
| `SUPPORTED_LANGUAGES` | en, es, de, it | Languages loaded from CC-News |
| `N_TOPICS`, `TOPIC_METHOD` | 10, "lda" | Default topic model |
| `TOPIC_RANGE`, `TOPIC_TOP_WORDS` | 5–15, 10 | Topic counts tried by `find_optimal_topics`; words per topic for printing, names and coherence |
| `TOPIC_EXTRA_STOPWORDS` | said, year, mr, would… (~60 words) | News filler words removed before topic modeling |
| `SUMMARIZER_MODEL`, `SUMMARIZER_MAX_INPUT_TOKENS`, `SUMMARIZER_BATCH_SIZE` | `facebook/bart-large-cnn`, 1024, 8 | Summary model, input limit, articles per GPU batch (lower it if the GPU runs out of memory) |
| `EXTRACTIVE_SENTENCES` | brief 1, balanced 3, detailed 5 | Size of the extractive fallback summaries |
| `EMBEDDING_MODEL`, `EMBEDDING_BATCH_SIZE` | `sentence-transformers/all-MiniLM-L6-v2`, 64 | Search model |
| `QUERY_EXPANSION_METHOD`, `ORIGINAL_QUERY_WEIGHT` | "embedding", 2.0 | Where added search words come from; how much more the user's own words count |
| `WIKIPEDIA_MIN_SIMILARITY` | 0.25 | A Wikipedia summary must be at least this close in meaning to the article to be shown |
| `QUERY_EXPANSION_VOCAB_SIZE`, `DUPLICATE_SIMILARITY` | 5000, 0.98 | Words considered for query expansion; above this similarity two articles count as copies |
| `BBC_SUMMARY_PATH`, `CNN_DM_REPO`, `CNN_DM_TEST_FILE` | `data/raw/bbc-news-summary.zip`, `abisee/cnn_dailymail`, `3.0.0/test-…parquet` | Reference-summary data |
| `DEFAULT_TARGET_LANGUAGE` | "en" | Language articles are translated into |
| `TRANSLATION_MODEL_PATTERN` | `Helsinki-NLP/opus-mt-{src}-{tgt}` | Translation models |
| `TRANSLATION_MAX_TOKENS_PER_CHUNK`, `TRANSLATION_BATCH_SIZE`, `TRANSLATION_MAX_CHARS` | 200, 16, 2500 | Chunk size (MarianMT reads ~512 tokens), chunks per GPU batch, characters of each article translated |
| `MULTILINGUAL_EMBEDDING_MODEL` | `paraphrase-multilingual-MiniLM-L12-v2` | Meaning similarity across languages (translation quality) |
| `LANGUAGE_MIN_RELIABLE_CHARS`, `LANGUAGE_MIN_CONFIDENCE` | 50, 0.80 | Below either, a detected language is flagged unreliable |
| `INTENT_MIN_CONFIDENCE`, `TOPIC_MIN_SIMILARITY`, `SUMMARY_MAX_ARTICLES`, `RECENT_DAYS` | 0.40, 0.30, 5, 30 | Conversation: when keyword rules decide the intent; how close an article must be to a question's topic; articles read for a summary answer; what "recent" means |
| `SUPPORTED_INTENTS`, `MAX_SEARCH_RESULTS` | search, summarize, analyze, compare, explain, help; 5 | What the conversation understands; results per search |
| `NEWS_API_KEY`, `HF_TOKEN`, `NEWSBOT_LOG_LEVEL` | read from environment variables | Never stored in the repo |

---

## 7. API reference

Every public class, method and function, with its arguments and what it returns, is in [api_reference.md](api_reference.md) (the appendix of the PDF). The main entry point is `src.newsbot_system.NewsBot2System`:

| Method | What it does |
|---|---|
| `train_classifier(df)` | Trains the category classifier and topic model on BBC News |
| `index_articles(df)` | Loads a collection for search, the knowledge graph, insights and chat |
| `analyze_article(title, content)` | Full analysis of one article (any of the 4 languages): 14 sections plus timings |
| `batch_analysis(df)` / `results_table(records)` | Many articles, with batched GPU steps; one row per article |
| `generate_insights_report(df, records)` | Collection report saved as JSON, Markdown and CSV |
| `process_query(question)` | Answers a plain-English question |
| `save()` / `NewsBot2System.load()` | Saves the trained system; loads it in seconds (web app) |
| `benchmark(df)` | Times each step on 100 articles |

---

## 8. Evaluation results

### Classification (BBC test set, 288 articles)

| Model | Test accuracy | Cross-validation (5 folds) |
|---|---|---|
| **Ensemble (soft voting)** – used | 95.1% | **97.1% ± 0.6** |
| SVM (midterm best) | 95.1% | 96.6% ± 0.8 |
| Naive Bayes | 93.1% | 96.4% ± 0.9 |
| Logistic Regression | 93.8% | 95.7% ± 1.1 |

- Sport 68/68 correct; Business 65/67; Entertainment 50/53; Politics 49/53; **Tech 42/47** (weakest – 3 called Sport, 2 Business).
- Multi-label at a 0.3 cutoff: 7 of 288 test articles get two categories.

### Classifier on unfamiliar news (2,000 English CC-News articles)

| | BBC test | CC-News English |
|---|---|---|
| Average confidence | 83.8% | 53.8% |
| Flagged for review (< 70%) | 15.3% | 77.7% |

Many CC-News stories (lifestyle, crime, local news) don't fit BBC's 5 categories; the review flag catches them.

### Sentiment, unusual weeks, emotions (English CC-News)

- Average tone **+0.10** (62.6% positive, 21.1% negative, 16.4% neutral). Politics is the only negative category (−0.025).
- **4 of 62 weeks** flagged. Two match real events (Sept 2016: New York / New Jersey bombings and the Uri attack; Feb 2016: Ankara car bombing). One looks like chance; one (March 2017) is a side effect of the data.
- Emotions: 50.9% neutral; joy the most common emotion (11.2%). Politics has the most anger, disgust, fear and sadness.

### Entities and knowledge graph

- Unit-tested on known sentence patterns (active/passive, prepositions, "agreed to buy", job titles, lists).
- **Full run, 2,000 English CC-News articles:** 5,597 entities (2,405 people, 2,051 organizations, 784 places), 21,501 links, 3,210 relationships found in 1,130 articles (57%).
- **Most mentioned:** United States 374 articles, Donald Trump 181, India 170, United Kingdom 113, Hillary Clinton 87, China 84, Barack Obama 78. Organizations are mostly political: BJP 40, Senate 37, House 36, White House 33, United Nations 27.
- **Relationship types:** job titles are the most common and most reliable ("president of" 75, "minister of" 55, "director of" 38, "chairman of" 31, "ceo of" 21). Plain verbs like "be" (100) and "tell" (90) are frequent but say less.
- **Relationships confirmed in several articles:** Donald Trump → president of → United States (5), Amit Shah → president of → BJP (4), James Comey → director of → FBI (4), Paul Ryan → speaker of → House (2), David Duke → leader of → Ku Klux Klan (2).
- **Connections:** Donald Trump – Hillary Clinton are linked directly in 48 articles (relations include win, beat, lead); Donald Trump → India → BJP takes 2 steps.
- **Effect of the name cleanup** (second run vs first): "United States" combines 4 spellings (374 articles vs 168 for the largest one before); "Trump" merged into Donald Trump (181 vs 137); the site name "Automotive World" (104 articles) no longer appears.

### Speed (approximate)

| Step | Time | Runtime |
|---|---|---|
| Train 4 classifiers with cross-validation | ~1.5–2 min | CPU |
| CC-News sample download (first run per session) | a few minutes | any |
| Emotions for 2,000 articles (~10,000 sentences) | under 1 min / 5–10 min | GPU / CPU |
| Knowledge graph, 2,000 articles | ~1.5–3 min | CPU (spaCy) |
| BART download (first run per session) | ~1–2 min | any |
| BART first call (loads the model) | 34 s | GPU |
| BART, 200 articles (balanced) | 138 s (BBC) / 221 s (CNN/DM, longer articles) | T4 GPU |
| Embeddings for 2,225 articles | 19 s (incl. model download) | T4 GPU |
| Full analysis of 100 articles (batch, 75 en + 25 es) | 123 s | T4 GPU (notebook 07) |
| BART / MarianMT, 100 articles | 106 s / 59 s vs ~45 min / ~19 min | T4 GPU vs CPU (notebook 07) |
| English CC-News date scan (first run per session) | ~4 min | any |

### System timing, 100 articles (notebook 07)

Measured in notebook 07 (Colab, Dec 8, 2026) with `compare_devices()`, using the batched methods a real run uses. Model loading is not included.

| Step | Articles | T4 GPU | CPU | GPU speed-up | Per article (GPU / CPU) |
|---|---|---|---|---|---|
| Classification (ensemble, scikit-learn) | 100 | – | 0.84 s | CPU only | – / 8 ms |
| Named entities (spaCy `en_core_web_sm`) | 100 | – | 6.5 s | CPU only | – / 65 ms |
| Summaries (BART-large-CNN, balanced) | 100 | 106 s | ~2,673 s (~45 min)* | 25× | 1.1 s / 27 s |
| Translation es→en (MarianMT, first 2,500 characters) | 100 | 59 s | ~1,156 s (~19 min)* | 20× | 0.6 s / 12 s |
| Search: encode articles (MiniLM-L6) | 100 | 0.49 s | 7.8 s | 16× | 5 ms / 78 ms |
| Search: answer 100 queries | 100 | 0.75 s | 2.1 s | 2.8× | 8 ms / 21 ms |

\*Timed on 6 (BART) and 11 (MarianMT) articles on the CPU, then scaled up to 100.

- **Whole pipeline, 100 articles (75 English + 25 Spanish), T4 GPU:** 123 s (1.23 s per article), 0 failures. Most of it is the batched translation and summaries. The per-article steps average names 66 ms, emotions 18 ms, category 13 ms, tone 6 ms, topics 3 ms.
- **One-time costs per session:** loading English + Spanish CC-News took 14 min (840 s). Indexing 2,000 articles took 202 s (search vectors + knowledge graph). Training took 126 s. First calls load the models: BART 29 s, emotions 7.6 s, MarianMT ~10 s (including downloads).
- **Conclusion:** the transformer steps need a GPU (20–25× faster). Classification, NER and search are fine on a CPU.

### Summaries, search and enhancement (notebook 04)

**ROUGE (F1), 200 articles per dataset** – saved to `data/results/rouge_scores.csv`:

| Method | BBC R-1 | BBC R-2 | BBC R-L | CNN/DM R-1 | CNN/DM R-2 | CNN/DM R-L | Avg words (BBC / CNN) |
|---|---|---|---|---|---|---|---|
| Lead-3 | 0.442 | 0.355 | 0.350 | 0.398 | 0.177 | 0.252 | 60 / 76 |
| Extractive (TF-IDF) | **0.493** | **0.379** | **0.363** | 0.307 | 0.110 | 0.190 | 89 / 106 |
| BART | 0.344 | 0.248 | 0.263 | **0.450** | **0.217** | **0.316** | 44 / 56 |

- Reference summaries average 178 words (BBC sample) and 51 words (CNN/DM).
- BBC's copied-sentence, long references favor the extractive method. CNN/DM's short, human-written highlights favor BART, which was trained on that kind of data.
- Lead-3 is second on both sets.
- The BART paper's CNN/DM results (R-1 44.16, R-2 21.28) and the usual Lead-3 baseline (40.4 / 17.6) are close to ours, so the pipeline checks out. The papers use a summary-level ROUGE-L, so R-L isn't comparable.
- **By category (BBC, ROUGE-L):** Politics and Tech are hardest for every method (Lead-3 0.29 / 0.26, BART 0.22 / 0.21). Those are the longest articles.

**Search examples:**

| Query | Result |
|---|---|
| "athletes failing drug tests" | 5 of 5 relevant (scores 0.54–0.58) |
| "video game consoles" | 5 of 5 relevant |
| "people losing their jobs" | Semantic: all job-loss or unemployment stories. Keyword: 2 relevant, plus a tennis match and phone recycling |
| "climate change and the environment" | top 2 relevant, the rest loosely related |
| Articles like "Apple iPod family expands market" | all 5 are about Apple or portable music (0.58–0.71) |

**Query expansion (second run, after the fixes):**
- Added words: economy → gdp, business, industries; film → movie, cinema, screenplay; election → voting, voters, ballot; internet → web, cyber, broadband.
- WordNet suggested saving / picture, shoot / – / net, so it's off by default.

| Share of top 10 in the right category | keyword | keyword + expansion | semantic | semantic + expansion |
|---|---|---|---|---|
| economy (Business) | 1.0 | 1.0 | 1.0 | 1.0 |
| election (Politics) | 1.0 | 1.0 | 1.0 | 1.0 |
| film (Entertainment) | 1.0 | 1.0 | 0.8 | 0.9 |
| internet (Tech) | 0.8 | 0.9 | 1.0 | 1.0 |

- In the first run (no duplicate skipping, WordNet on, equal weights), film keyword search fell to 0.7.
- With the fixes, expansion never lowers results, and semantic + expansion finds 1–2 relevant articles that lack the search word (economy, election).

**Enhancement:**
- Liam Fox and Michael Howard now get the correct Wikipedia summaries (the first run gave the animal for "Fox").
- An iPod launch story is more positive than 94% of Tech articles.
- Related articles are on topic (0.59–0.71).
- Remaining error: "Mrs Howard" (Sandra) was merged into Michael Howard.
- **Insights:** on BBC, Politics is the most negative category (33% negative). On English CC-News (2,000 articles, 21 months, 158 sources), the most negative month is January 2017, matching notebook 02.

### Conversation (notebook 06)

| Intent | Accuracy on 8 unseen test questions |
|---|---|
| compare, explain | 100% |
| search, summarize, help | 87.5% |
| analyze | 75% |
| **All 48** | **89.6%** (model alone 87.5%; keyword fallback +2.1 points) |

- 5-fold cross-validation on the 120 training questions is **55%**. The training questions are deliberately all different, so holding some out leaves the model with nothing similar to learn from. With so few examples, accuracy depends heavily on wording.
- Misses: "news mentioning Microsoft please" (no search word the model knows), "summarize articles about Google" (pulled toward search by "articles about"), "what share of tech stories are positive" and "mood of this week's articles" (analyze phrased without "tone"/"sentiment"), "show me how this works" ("show me" usually means search).
**Example conversation (notebook 06, 11 questions; "today" = 31 Dec 2016):**

| Question | Understood as | Result |
|---|---|---|
| Show me positive tech news from this week | search · Tech, positive, week | 4 articles |
| What about last month? | follow-up (search) · Tech, positive, last_month | 11 articles |
| Only the negative ones | follow-up · Tech, negative, last_month | 2 articles |
| Summarize tech news and compare it with business | 2 parts: summarize · Tech; compare · Tech vs Business | BART summary; Tech +0.17 vs Business +0.06; Business 476 articles vs Tech 241 |
| How has the tone of politics news changed this year? | analyze · Politics, year | 276 articles, -0.04, 46% negative; flat by month |
| Compare Donald Trump and Hillary Clinton coverage | compare · names | 70 vs 32 articles, +0.06 vs +0.04 |
| Who is connected to Apple? | explain · Apple | 31 articles; iPhone, macOS Sierra, China, Tim Cook (CEO of) |
| Find articles about climate change | search · topic | 13 articles by meaning (papal encyclical, Paris deal) |
| Show me negative entertainment news from yesterday | search · Entertainment, negative, yesterday | 1 article (actually a crime report – category error) |

- **Fixed after the first run:**
  - Knowledge-graph names that are ordinary words ("Tech", "WHO") were matched as names in questions. Now they're skipped, and acronyms must match in capitals.
  - Articles dated after "today" were included.
- **Remaining weak points:**
  - Predicted categories (e.g. a Delhi police raid under Tech).
  - A summary of mixed articles covers mostly one story.
  - Names match without regard to capitals ("apple" the fruit).

### Topics (notebook 03)

**BBC, 1,440 articles (duplicates removed):**

| Model | Coherence (c_v) | Diversity | Purity | Adjusted Rand | NMI |
|---|---|---|---|---|---|
| LDA, 5 topics | 0.709 | 0.98 | 0.867 | 0.712 | 0.714 |
| **NMF, 5 topics** | 0.804 | 1.00 | **0.908** | **0.791** | **0.766** |
| NMF, 15 topics (best coherence) | **0.821** | 0.94 | 0.913 | 0.434 | 0.611 |

- **NMF with 5 topics finds BBC's five categories on its own:**
  - Economy & business (growth, economy, rate…)
  - Politics (labour, election, blair…)
  - Film & TV (film, award, best…)
  - Sport (game, england, win…)
  - Technology (mobile, phone, technology…)
- **Main mix-ups:** 33 Entertainment articles go to Technology (music players) and 22 to Sport.
- **LDA puts 61 Tech articles in its Business topic,** because mobile phones show up in its business words.
- **Coherence is best at 15 topics for NMF (0.821), but nearly flat from 5 to 15 (0.78–0.82).** At 15, the categories split into specific stories: tennis (Hewitt, Roddick), a Greek doping case (Kenteris), the Yukos oil affair, games consoles and music. That's why purity stays high while adjusted Rand drops.
- **For LDA, coherence is best at 5 topics (0.709).**

**CC-News topics over time (2,000 English articles, June 2015 – March 2017):**

**Topic count:** coherence peaks at **12 topics (0.735)**. It rises from 0.674 at 5 topics, then falls. That's a clearer peak than BBC's.

**The 12 topics:**
- government/politics
- Trump/US election
- sport
- business/banking
- crime/police
- the Pope
- cars
- food & lifestyle (23% of articles; a catch-all, much of it from thrillist.com)
- schools
- health
- Canadian markets/oil
- gardening

**Monthly peaks that match real events:**

| Topic | Peak months | Event |
|---|---|---|
| Pope Francis | Jun 2015, Oct 2015 | *Laudato si'* encyclical; Synod on the Family |
| Trump / election | Aug 2016, Nov 2016, Jan 2017 | campaign; election; inauguration |
| Sport | Aug 2016 | Rio Olympics |
| Cars | Sep 2015 | Volkswagen emissions scandal |

**Data artifact:** Cars reaches **54% of March 2017** (one website's car-industry press releases; see notebook 02). It's the main reason Cars tops the first-3-vs-last-3-months "risers". Charts: `data/results/topic_trends_ccnews.png`/`.html`, `topic_trends_movers.png`, `topic_coherence_ccnews.png`.

### Multilingual (notebook 05)

**Language detection (7,979 CC-News articles, 16 shared months):**

| | Accuracy | Flagged reliable | Accuracy when reliable |
|---|---|---|---|
| Whole articles | 99.9% | 99.9% | 100% |
| Headlines only | 92.2% | 63.9% | 97.8% |

- **The 6 whole-article "misses" are really mislabelled data.** langdetect was right each time: a Somali article in the English feed, an English DVD advert on a Spanish site, an English recipe on a Swiss German site, and a Kabyle text in the German feed.
- **Short English headlines are the hardest** ("A dry Wednesday" → Welsh, "Fit for a queen" → Catalan). The reliable flag catches almost all of them.

**First translation run (fixed before the second run):**
- **Translation loops:** MarianMT repeated itself in 3 of the articles seen ("the district office of the district office…", "The weather in Stuttgart and the region" ×6, "F Fest Fest Fest…").
- **Dropped text:** German translations were 24% shorter than the originals. The Italian example lost its headline and first sentence.
- **Garbled accents in some Spanish source pages:** "LÃ³pez" for "López".

**Second run (after the fixes), 100 translated articles per language, quality on 30:**

| | BLEU | chrF | Meaning kept (back-translation) | Original vs English | English length vs original |
|---|---|---|---|---|---|
| Spanish | 58.0 (39.8) | 79.0 (60.8) | 0.971 | 0.895 | 0.95 |
| Italian | 55.6 (31.5) | 78.4 (55.3) | 0.958 | 0.846 | 0.96 |
| German | 45.4 (24.6) | 72.6 (47.9) | 0.956 (0.904) | 0.881 | 0.91 (0.76) |

First-run values in brackets.
- No loops (0 chunks needed the sentence-by-sentence retry); 13 of 300 articles had garbled accents repaired; translating 300 articles took 235 s (447 s before).
- **Where translation still struggles:**
  - Names change ("Buzzati" → "Buizzati"/"Butati"; accents dropped).
  - Idioms are translated word for word ("plantada en el altar" → "planted on the altar", "Biowetter" → "organic weather").
  - ALL-CAPS text is garbled ("SEGUNDA TEMPORADA" → "SECOND TEMPORATE").
  - Text is sometimes still dropped: one German article lost its headline and first sentence.
  - Stock tables get mangled labels ("OIL&GAS" → "ILO&GAS").

**Cross-language comparison (100 articles per language, measured on the English text):**

| | Tone | Negative | Top names | Biggest topics |
|---|---|---|---|---|
| English | 0.096 | 23% | United States, Trump, India | Film & TV 24%, Politics 16%, Crime 15% |
| German | 0.083 | 19% | German, Germany, United States, Berlin | Film & TV 35%, Business 16%, Politics 14% |
| Spanish | 0.033 | 34% | United States, WhatsApp, Argentina, Buenos Aires | Politics 28%, Film & TV 24%, Crime 20% |
| Italian | 0.092 | 21% | Italian, Rome, Naples, Italy | Sport 32%, Film & TV 23%, Politics 16% |

- **Findings that held in both runs:**
  - Spanish-language news (largely Argentine) is the most negative and the most about politics and crime.
  - Italian news is the most about sport.
  - Each language mostly covers its own country.
- **What changed between runs:** "Film & TV" is a broad catch-all topic (top words "film, world"), and the topic split moved when the translations changed.

**Cultural context:**
- The "local names" lists are sensible: PP, Anses; CDU, Baden-Württemberg; Sampdoria, "Bianconeri", Abruzzo.
- **Good explanation:** Fernando De la Rúa, the president who resigned in the 2001 crisis, for an article about that crisis.
- **Wrong explanation:** "Congreso" (Argentina's Congress) was explained as a Chilean band.
- spaCy labels Bielefeld, Düsseldorf and the Bernabéu stadium as people.
- Cristiano Ronaldo was flagged only because the 2,000-article English sample rarely mentions him.

**The same story in different languages (`compare_story_coverage`, third run):**
- **By date** (closest article in each language within 3 days, similarity ≥ 0.6): it searched ~8,000 articles in 28 s, and all 8 top matches are really the same story. Examples:
  - Carrie Fisher's death, English/German, 0.82
  - Shimon Peres's death, English/Italian
  - Pope Francis's encyclical, English/Italian
  - The failed coup in Turkey, in three languages
  - Mexico's president cancelling a meeting with Trump, English/Spanish
- **The same event can be told very differently.**
  - Carrie Fisher: an English tribute (tone −0.01) vs a German death report (−0.47).
  - Peres: English covers Hamas celebrating his death, Italian covers the funeral.
- **Tone doesn't lean one way per language** across these stories (German is more negative on two, English on the Turkey bombings). So the Spanish negativity in the comparison above comes from which stories are picked, not from how a shared story is told.
- **By question,** it finds the right topic but not always the same event, because the sample is small and no dates are used. "Terror attacks in Paris" returned the Berlin, Brussels and Barcelona-arrest stories, and "refugees arriving in Europe" returned an English hostel guide at 0.43. A cut-off of about 0.5 would be better than 0.35.

---

## 9. Testing

- `pytest` from the project folder (in Colab: `!python -m pytest -q`).
- **142 tests pass, none skipped.**
- Tests cover data loading and cleaning, the CC-News loader, the classifier (ensemble, multi-label, batch), sentiment over time, unusual weeks, emotions (with a stand-in model so no download is needed), relationships, the knowledge graph and connections, and the full `NewsBot2System` (`tests/test_integration.py`, 14 tests: every section filled, foreign articles translated first, a failing step or article doesn't stop the rest, one translation batch per language, the insights report and its JSON/Markdown/CSV files, conversation through the system, timing incl. scaling slow steps, knowledge graph with spaCy); `tests/test_web_app.py` (8 tests: save/load gives the same answers without re-encoding, the Analyze and Chat handlers, the AI-summary switch, translation and cultural context in the app, the page builds). `tests/test_language_models.py` (26 tests) covers summaries and the BART fallback, ROUGE, the BBC News Summary loader, embeddings and their saved copy, semantic and keyword search, similar articles, query expansion, enhancement and insights – using small stand-in models, so BART and MiniLM aren't downloaded. `tests/test_conversation.py` (22 tests) and `tests/test_visualization.py` (8 tests, every chart in both versions), and `tests/test_multilingual.py` (21 tests, incl. loop detection, accent repair and name clean-up; detection, chunking, batching, routing through English, quality scores, comparison, cultural context and story matching across languages, with a stand-in translator and embedding model), `tests/test_topic_modeling.py` (15 tests: LDA and NMF on a three-theme corpus, names, coherence, optimal topic count, monthly and weekly trends, clusters vs categories, the HTML chart) covers intents and their accuracy, question details, follow-ups, two-part questions, every action, empty results and errors.

---

## 10. Limitations and ethics

**Data**
- Only BBC has categories, so the classifier knows just 5 and was trained on UK news from 2004–2005.
- The CC-News sample covers 16 months, enough to compare months but not long-term trends.
- Some CC-News dates are wrong (extracted automatically from web pages), and one website can dominate a week.

**Models**
- Sentiment, emotions and relationships work in English only.
- VADER leans positive on everyday news words; the emotion model was trained on short texts, not news, and its "surprise" scores are weak.
- spaCy's small model sometimes mislabels entity types and only finds relationships between named entities.
- Repeated website text can look like news: "Kamala Harris Congress" appeared as a "person" in 89 articles, most likely page menu text.
- spaCy labels some names wrongly (Twitter, Instagram and Tamil Nadu as people). First names on their own ("Hillary") and misspellings ("Jon Bel Edwards") stay separate. A few relationships come from datelines or captions, e.g. (David Mark, president of, Abuja).

**Ethics**
- Sentiment and emotion scores describe word choice, not the truth or fairness of a story; they shouldn't be used to judge sources or people on their own.
- The knowledge graph links people who appear in the same article, which is not evidence of any real connection between them.
- The data comes from public news sites; no personal data is collected.

**Summaries and search**
- BART reads only the first 1,024 tokens (~750 words) and mostly copies and trims the article's sentences; when it rewrites, it can include details the article doesn't say, so summaries should be checked before being relied on.
- Brief/balanced/detailed lengths differ less than intended (43 / 46 / 67 words on one test article).
- Summaries across many articles read like a list unless the articles are about the same event.
- ROUGE only measures shared words, not whether a summary is correct or readable; each reference set favors one method.
- Generated headlines are very short summaries, not trained headlines.
- MiniLM, VADER and the Wikipedia lookup are English-only. Wikipedia describes entities today, not when the article was written.
- Entity background counts every article that contains the name, so a shared surname also counts other people.
- Name clean-up can merge two people with the same surname when spaCy finds only one full name ("Mrs Howard" → Michael Howard); keeping female titles would avoid this.
- WordNet synonyms are often the wrong sense; query expansion gains on top of semantic search are small.

**Conversation**
- Intent model trained on 120 questions; unusual wording can be misread.
- CC-News categories are predicted by the BBC classifier and are often uncertain.
- "This week" is relative to a fixed date in historical data; narrow questions on a 2,000-article sample often return nothing (with a suggestion).
- Follow-ups look back only one question and understand simple references only. Names must be spelled as in the articles, and are matched without regard to capitals ("apple" the fruit counts).
- Summaries of several unrelated articles mostly describe one of them.

**Multilingual**
- Tone, names and topics for Spanish, German and Italian come from machine translations, so translation errors carry through.
- Only the first ~2,500 characters of each article are translated, and only 100 articles per language are compared (time).
- Back-translation can look good even when the English is wrong (a mistake that reverses cleanly); BLEU punishes correct rewording.
- "Needs context" depends on what the English sample happens to cover (Cristiano Ronaldo was flagged).
- MarianMT changes names ("Buzzati" → "Buizzati"), translates idioms word for word, garbles ALL-CAPS text and still sometimes drops a sentence.
- The Wikipedia relevance check can pass a wrong page from the same region ("Congreso" → a Chilean band); spaCy's English model mislabels foreign places and venues as people.
- With 400 short articles, one broad topic takes 24–35% of each language, so the topic shares are less stable than tone.
- **System (notebook 07):**
  - The BBC-trained classifier and topic model fit CC-News poorly: 76 of 100 batch articles are flagged for review, and one BBC topic ("Crime & courts") takes 36% of CC-News.
  - The emotion model's second-strongest emotion (often disgust or fear for ordinary news) is a weak signal.
  - Loading CC-News costs ~14 min per session.
- Story matching by question has no date filter and a low cut-off (0.35), so it can return a different event on the same subject, or an unrelated article when a language has nothing close.

**Story clusters and coverage gaps**
- Clusters depend on the number of groups chosen. The silhouette score can pick it, but on news it is usually low whatever the count (topics overlap), so the choice is a judgement call.
- A "gap" in a ~2,000-article sample can just be chance (a website with 20 articles may simply not have covered a topic). The app says so next to every result.
- Topic articles are found by meaning with a fixed cut-off (`TOPIC_MIN_SIMILARITY`, 0.30). Too low pulls in loosely related stories; too high misses some.
- These two features weren't part of a notebook run, so this document reports no results for them. They are covered by unit tests and shown in the web app's Explore tab.

**Web app**
- It runs on one computer (or one Colab session) for one user. The conversation's memory is shared by everyone using the same running app.
- On a CPU, the AI summary (~10–15 s) and translation (~5 s) are slow. The defaults avoid them unless asked.
- Building the app data takes 15–25 minutes once. On Windows 11, Smart App Control can block Python libraries (see the deployment guide).
