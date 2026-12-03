# NewsBot 2.0 – Technical Documentation

> Source for `FP_TechnicalDoc_[SubmitterName]_[GroupName]_ITAI2373.pdf`.
> Required sections: architecture, API reference, installation guide, configuration manual.
> Sections marked TODO are filled in as the remaining modules are finished.

**Team:** Sergio Sanchez & Richard Fox · ITAI 2373 · Houston City College · December 2026

---

## 1. Overview

NewsBot 2.0 is a news analysis system built in Python. It reads news articles and works out:

- **what they're about** (category, with a confidence score and the words behind it)
- **how they feel** (positive/negative tone and emotions, and how that changes week to week)
- **who and what is in them** (people, organizations, places) and **how those are connected**
- *(TODO)* the main topics, short summaries, search by meaning, other languages, and a chat-style question interface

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
            │                             │  knowledge graph, topics (TODO)
            └──────────────┬──────────────┘
                           ▼
 ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐
 │ language_models  │  │ multilingual     │  │ conversation     │   (TODO)
 │ summaries, search│  │ detect, translate│  │ intents, queries │
 └────────┬─────────┘  └────────┬─────────┘  └────────┬─────────┘
          └─────────────────────┼─────────────────────┘
                                ▼
            ┌─────────────────────────────┐
            │ NewsBot2System              │  runs every finished module on an
            │ (src/newsbot_system.py)     │  article; skips unfinished ones
            └──────────────┬──────────────┘
                           ▼
            ┌─────────────────────────────┐
            │ utils: charts, evaluation,  │
            │ export, logging             │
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
| Topics | `src/analysis/topic_modeler.py` | 9 | LDA/NMF topics and trends | TODO |
| Summaries | `src/language_models/summarizer.py` | 10 | Short summaries, headlines | TODO |
| Search | `src/language_models/embeddings.py` | 10 | Search by meaning, similar articles | TODO |
| Multilingual | `src/multilingual/` | 11 | Language detection, translation, comparison | TODO |
| Conversation | `src/conversation/` | 12 | Questions in plain English | TODO |
| Charts | `src/utils/visualization.py` | – | Confusion matrix, tone timeline (unusual weeks circled), knowledge graph (sizes scaled to the largest entity; unlinked entities listed underneath) | ✅ (topic chart TODO) |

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

TODO: decisions for topics, summaries, search, multilingual and conversation.

---

## 5. Installation

See [deployment_guide.md](deployment_guide.md).

---

## 6. Configuration

All settings are in `config/settings.py`. The ones most likely to be changed:

| Setting | Default | What it controls |
|---|---|---|
| `LOW_CONFIDENCE_THRESHOLD` | 0.70 | Below this confidence, an article is flagged for human review |
| `TFIDF_MAX_FEATURES`, `TFIDF_NGRAM_RANGE` | 3000, (1, 2) | Size of the classifier's vocabulary; single words and two-word phrases |
| `TEST_SIZE`, `CV_FOLDS`, `RANDOM_STATE` | 0.20, 5, 42 | Train/test split, cross-validation folds, repeatable results |
| `SENTIMENT_POSITIVE_THRESHOLD` / `NEGATIVE` | +0.05 / −0.05 | Cutoffs for positive / neutral / negative |
| `EMOTION_MODEL`, `EMOTION_MAX_SENTENCES` | `j-hartmann/emotion-english-distilroberta-base`, 5 | Emotion model and how many sentences per article it reads |
| `SPACY_MODEL` | `en_core_web_sm` | spaCy model for entities and parsing |
| `GRAPH_ENTITY_LABELS` | PERSON, ORG, GPE, LOC, FAC, EVENT, PRODUCT | Entity types used for relationships and the graph |
| `GRAPH_MAX_ENTITIES_PER_ARTICLE`, `GRAPH_MIN_MENTIONS` | 10, 2 | Keeps the knowledge graph readable |
| `SUPPORTED_LANGUAGES` | en, es, de, it | Languages loaded from CC-News |
| `N_TOPICS`, `TOPIC_METHOD` | 10, "lda" | Topic model (TODO) |
| `SUMMARIZER_MODEL`, `EMBEDDING_MODEL`, `TRANSLATION_MODEL_PATTERN` | BART, MiniLM, Helsinki-NLP | Models for the TODO modules |
| `NEWS_API_KEY`, `HF_TOKEN`, `NEWSBOT_LOG_LEVEL` | read from environment variables | Never stored in the repo |

---

## 7. API reference

See [api_reference.md](api_reference.md).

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

TODO: results for topics, summaries (ROUGE), multilingual and conversation (intent accuracy).

---

## 9. Testing

- `pytest` from the project folder (in Colab: `!python -m pytest -q`).
- **33 tests pass, 2 skipped** (the skipped tests switch on when topic modeling is built).
- Tests cover data loading and cleaning, the CC-News loader, the classifier (ensemble, multi-label, batch), sentiment over time, unusual weeks, emotions (with a stand-in model so no download is needed), relationships, the knowledge graph and connections, and the full `NewsBot2System`.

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

TODO: limitations of the remaining modules.
