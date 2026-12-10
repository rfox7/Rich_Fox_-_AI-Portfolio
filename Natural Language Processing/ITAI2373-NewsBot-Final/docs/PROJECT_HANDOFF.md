# NewsBot 2.0 – Project Handoff (for an AI assistant)

> **How to use this file:** paste it (or upload it) at the start of a chat with an AI assistant (Gemini, ChatGPT, Claude...). It describes the project, what's done, how it was built, and what's left, so the assistant can continue the work.
>
> **Snapshot date:** December 4, 2026. Code on GitHub may be newer – always check the repo before trusting a detail here.

---

## Instructions for the AI assistant

You are helping **Sergio Sanchez** (teammate of Richard "Rich" Fox) finish a college final project: **NewsBot Intelligence System 2.0** for **ITAI 2373 (Natural Language Processing)** at Houston City College.

- **Due: Friday, December 11, 2026, 11:59 PM (Central).** Worth 200 points + up to 50 bonus.
- Code runs in **Google Colab** from the GitHub repo. Python, scikit-learn, NLTK, spaCy, Hugging Face transformers, networkx, pandas, matplotlib.
- **Keep the existing structure and style.** Every class/method stub in `src/` is now implemented (Dec 8: nothing unfinished left in the code).
- **For every finished task, also update:** a test in `tests/`, the matching notebook section, `README.md` (results + limitations), `docs/technical_documentation.md`, `docs/api_reference.md`, and the AI-assistance list in `docs/individual_contributions.md`.
- **Write in plain, everyday language** in docs and notebook write-ups (Rich's preference) – keep the substance, skip academic phrasing.
- **Academic integrity:** the course requires documenting AI help. Record what the AI wrote in `docs/individual_contributions.md`. The students must be able to explain the code.
- Test with real data where possible, and report real numbers only – never invent results.
- Settings live in `config/settings.py` – don't hard-code values in modules.

---

## Repository and how to run

- **GitHub:** https://github.com/rfox7/Rich_Fox_-_AI-Portfolio (public)
- **Project folder in the repo:** `Natural Language Processing/ITAI2373-NewsBot-Final/`
- **Rich's local copy:** `C:\Rich_Fox_-_AI-Portfolio\Natural Language Processing\ITAI2373-NewsBot-Final`
- **Project plan (task tracker):** Google Sheets "NewsBot 2.0 Final Project Plan" (link in the README). Statuses: Not started / In progress / Done; "Completed by" column = Rich / Sergio / Both. Team members pick their own tasks.

### Running in Colab
1. Open a notebook with its **Open in Colab** badge (README → Notebooks table).
2. Runtime: **CPU** for notebooks 01 and 03; **T4 GPU** for 02 (emotion model), 04 (BART, embeddings), 05 (translation).
3. Run the first (setup) cell: it clones the repo to `/content/repo`, installs `requirements.txt`, downloads spaCy `en_core_web_sm`, `chdir`s into the project folder, and asks the user to upload `BBC News Train.csv` (not in the repo – Kaggle rules). Notebook 04 also asks for the BBC News Summary zip.
4. **Runtime → Run all.**

### Things that have caused trouble before
- **Colab runs old code after a push** (e.g. `AttributeError: ... has no attribute 'score_articles'`, or `unexpected keyword argument`). The setup cell only clones if `/content/repo` doesn't exist. Fix: **Runtime → Disconnect and delete runtime**, or `!git -C /content/repo pull` then **Runtime → Restart session**.
- **"Failed to fetch" pop-up** in Colab: browser/network issue (ad blockers, extensions), not the code. Usually harmless.
- **Running locally** (VS Code/Jupyter): install into the kernel with `%pip install -r ../requirements.txt`, then `import sys; !{sys.executable} -m spacy download en_core_web_sm`, then restart the kernel.
- **"Unauthenticated requests to the HF Hub" warning:** harmless; the team chose not to set an HF token.
- **Transformers v5 (what Colab installs) removed `pipeline("summarization")` and `pipeline("translation")`.** Load seq2seq models with `AutoTokenizer` + `AutoModelForSeq2SeqLM` and call `model.generate()` – see `src/language_models/summarizer.py`. **This matters for the MarianMT translator in Module C.**
- **Tests:** `!python -m pytest -q` (Colab) or `pytest`. Currently **142 passed**.

---

## Project requirements (from the instructions PDF)

### Required deliverables (each team member uploads ALL of them to Canvas)
| Deliverable | File name (use your own name) |
|---|---|
| GitHub repo link | portfolio repo, `ITAI2373-NewsBot-Final/` folder |
| Technical documentation PDF | `FP_TechnicalDoc_[SubmitterName]_[GroupName]_ITAI2373.pdf` |
| Executive summary PDF | `FP_ExecutiveSummary_[SubmitterName]_[GroupName]_ITAI2373.pdf` |
| Presentation (pick one) | `FP_Presentation_[SubmitterName]_[GroupName]_ITAI2373.pptx` or `FP_VideoPresentation_[SubmitterName]_[GroupName]_ITAI2373.mp4` |
| Reflective journal (team-written, each uploads) | `FP_ReflectiveJournal_[SubmitterName]_[GroupName]_ITAI2373.pdf` |

### Grading (200 points)
- **GitHub repo (50):** folder structure, README, requirements, docstrings, error handling, tests, `docs/individual_contributions.md`
- **NLP features (75):** Topic modeling 20 · Language models 20 · Multilingual 20 · Conversational interface 15
- **Documentation (40):** Technical 15 (architecture, API reference, install, config) · User 15 (user guide, tutorials, FAQ, demo videos) · Business 10 (executive summary, ROI, use cases, competitor comparison)
- **Presentation (35):** 15 min, live demo with real data, technical deep dive, business impact, Q&A; 15–20 slides with speaker notes (or 10–15 min video with both members)
- **Bonus:** web app frontend (+30), advanced research extension (+20, e.g. fine-tuned BERT, bias detection)

### Required modules
- **A. Content analysis:** enhanced classification, topic modeling (LDA, topics over time, interactive chart, clustering), sentiment over time, entity relationships
- **B. Language understanding:** summarization, semantic search with embeddings, content enhancement, query expansion
- **C. Multilingual:** language detection with confidence, translation, cross-lingual comparison, cultural context
- **D. Conversational:** intent classification, natural-language queries, context across turns, response generation

---

## Code layout

```
ITAI2373-NewsBot-Final/
├── config/settings.py            all settings (paths, models, thresholds, aliases)
├── src/
│   ├── newsbot_system.py         NewsBot2System – every module wired in; analyze, batch, report, chat, timing
│   ├── data_processing/          data_validator.py (BBC + CC-News loaders), text_preprocessor.py, feature_extractor.py
│   ├── analysis/                 classifier.py, sentiment_analyzer.py, ner_extractor.py, topic_modeler.py (all done)
│   ├── language_models/          summarizer.py, embeddings.py, generator.py        (done, incl. clustering and information gaps)
│   ├── multilingual/             language_detector.py, translator.py, cross_lingual_analyzer.py (done)
│   ├── conversation/             intent_classifier.py, intent_examples.py, query_processor.py, response_generator.py (done)
│   └── utils/                    logger.py, visualization.py, evaluation.py, export.py, benchmark.py
├── app/                          build_data.py (run once), web.py (local Gradio app); run_app.bat for Windows
├── notebooks/                    01_Data_Exploration … 07_System_Integration (setup cell + sections + Analysis cell); 08_Web_App (starts the app in Colab)
├── tests/                        conftest.py, test_preprocessing.py, test_classification.py, test_ner.py,
│                                 test_topic_modeling.py, test_integration.py, test_language_models.py
├── data/raw (BBC CSV, git-ignored) · data/processed (CC-News cache, git-ignored) · data/models · data/results
├── docs/                         technical_documentation.md, user_guide.md, api_reference.md,
│                                 deployment_guide.md, deployment_instructions.md, individual_contributions.md
└── reports/                      final PDFs go here
```

---

## Data

| | BBC News (midterm) | Multilingual CC-News (new) |
|---|---|---|
| Source | Kaggle "learn-ai-bbc", `BBC News Train.csv` | Hugging Face `intfloat/multilingual_cc_news`, read from its parquet copy (`refs/convert/parquet`) |
| Size | 1,440 articles after removing 50 duplicates | ~2,000 each: English, Spanish, German, Italian |
| Labels | Business 335, Entertainment 263, Politics 266, Sport 342, Tech 234 | none |
| Dates / case | none / all lowercase | dates / normal capitalization |
| Use | train the classifier | everything over time, entities, languages |

- **Loader:** `load_ccnews_dataset()` scans each language's dates, keeps the **16 months all four languages share (June 2015 – March 2017)**, takes **125 articles per language per month**, and caches per language in `data/processed/`. Standard columns: `article_id, title, content, category, date, source, language`.
- **French was dropped** (no parquet copy on Hugging Face); Italian replaced it.
- **Known data issues:** some CC-News dates are wrong (auto-extracted); one site can dominate a week (all of March 2017's English articles fall in one week, mostly automotiveworld.com); the longest unbroken run of months is Jan 2016 – Jan 2017.
- **Reference summaries (notebook 04 only):** BBC News Summary (Kaggle `pariza/bbc-news-summary`, zip saved as `data/raw/bbc-news-summary.zip`; 2,225 BBC articles with real headlines and *extractive* reference summaries – also the search corpus) and a 200-article sample of the CNN/DailyMail 3.0.0 **test** split (`abisee/cnn_dailymail`, human-written highlights; BART-large-CNN was fine-tuned on its training split). Loaders: `load_bbc_summary_dataset()`, `load_cnn_dailymail()`.
- Notebook 01's Analysis text still says 7,942 articles from the first sample; a later loader fix tops up short months, so the true count is likely ~8,000. **Re-run notebook 01 and update the numbers in its Analysis cell and the README Datasets section.**

---

## What's done (Module A in notebook 02; Module B in notebook 04)

### Classifier – `src/analysis/classifier.py` (`AdvancedNewsClassifier`)
- TF-IDF (3,000 features, 1–2 grams) + VADER sentiment + length features.
- Models: Naive Bayes, Logistic Regression, linear SVM, and a **soft-voting ensemble** of the three. **Best model picked by 5-fold cross-validation.**
- Methods: `train`, `predict_with_confidence` (category, confidence, alternatives, `needs_review` if < 0.70), `predict_batch`, `predict_multi_label(cutoff=0.3)`, `explain_prediction` (LR weights × TF-IDF), `evaluation_report`, `save`/`load`.
- **Results:** ensemble 95.1% test / **97.1% ± 0.6 CV**; SVM 95.1% / 96.6%; NB 93.1% / 96.4%; LR 93.8% / 95.7%. Sport 68/68, Tech weakest 42/47. Multi-label: 7 of 288 test articles get 2 labels at 0.3.
- **On English CC-News:** average confidence 53.8% (vs 83.8% on BBC); 77.7% flagged for review – many stories don't fit BBC's 5 categories.

### Sentiment – `src/analysis/sentiment_analyzer.py` (`SentimentEvolutionTracker`)
- `analyze_sentiment` (VADER whole text – used by the classifier, unchanged).
- `analyze_article_sentiment`: **average of sentence scores** (whole-article VADER pushed 73% of BBC articles past ±0.9).
- `score_articles`, `track_sentiment_over_time(freq "D"/"W"/"M", group_col, min_articles)`.
- **Unusual weeks:** `detect_sentiment_anomalies` (z-score ≥ 2) + `anomaly_headlines`. 4 of 62 weeks flagged: Sept 19 2016 (NY/NJ bombings, Uri attack – real), Feb 15 2016 (Ankara bombing – partly real, one site + a mis-dated article), Jan 16 2017 (probably chance), Mar 13 2017 (data side effect).
- **Emotions:** `analyze_emotions` / `score_emotions` with Hugging Face `j-hartmann/emotion-english-distilroberta-base`, title + first 5 sentences, averaged; returns 7 emotion scores + `dominant_emotion` + `dominant_non_neutral`. Results: 50.9% neutral; joy most common (11.2%); Politics has the most anger/disgust/fear/sadness.
- Results: average tone +0.10; Politics the only negative category (−0.025).
- **English only** (VADER and the emotion model are English).

### Entities and knowledge graph – `src/analysis/ner_extractor.py` (`EntityRelationshipMapper`)
- spaCy `en_core_web_sm`. `extract_entities`, `extract_entities_batch`.
- `extract_relationships`: rule-based from the dependency parse – subject–verb–object, passive "by", prepositions ("meet with"), xcomp ("agreed to buy"), lists, job titles ("Tim Cook, chief executive of Apple"; "Apple CEO Tim Cook").
- `build_knowledge_graph(texts, article_ids, sources)` (networkx): nodes = entities (`label`, `articles`); edges = same article (`weight`, `article_ids`) + `relations`; each article links its top 10 entities; drops entities in < 2 articles. Name cleanup: `ENTITY_ALIASES` (US/U.S./America → United States, etc.), drops photo credits/links, ignores a site's own name on its own pages, merges a lone surname into the dominant full name (3× rule).
- `find_entity_connections` (shortest path, case-insensitive/partial names, suggestions on typos), `top_entities`.
- Charts (`src/utils/visualization.py`, done Dec 5): `plot_sentiment_timeline`, `plot_knowledge_graph`, `plot_topic_trends`, each with `interactive=True` (plotly) and `save_as="name"` (PNG/HTML in `data/results/`, allowed into git). Notebook 02 saves `confusion_matrix`, `sentiment_by_month`, `sentiment_weekly_unusual` (+ .html), `knowledge_graph_top40` (+ .html), `knowledge_graph_center` on its next run.
- Results: 5,597 entities, 21,501 links, 3,210 relationships; top: United States 374, Donald Trump 181, India 170. Remaining noise: "Kamala Harris Congress" (89, likely menu text), Twitter/Instagram/Tamil Nadu labelled PERSON.

### Module B – Language models (notebook 04) – done Dec 4, 2026 (run twice; Analysis cell written)
- `summarizer.py` (`IntelligentSummarizer`): `summarize_extractive` (sum of TF-IDF word weights per sentence, top n in original order), `summarize_article` / `summarize_many` (BART via `AutoModelForSeq2SeqLM.generate`, brief 20–60 / balanced 40–120 / detailed 80–200 new tokens, input cut to 1,024 tokens, 4 beams; falls back to extractive 1/3/5 sentences), `summarize_multiple_articles` (brief per article, then summary of summaries; `focus_topic`), `generate_headline`, `last_method`.
- `utils/evaluation.py`: `rouge_scores` (ROUGE-1/2/L F1, stemmed), `rouge_table` (average per method). Notebook compares **Lead-3, extractive and BART** on 200 BBC (40/category) and 200 CNN/DM articles → `data/results/rouge_scores.csv`.
- `embeddings.py` (`SemanticSearchEngine`): `encode_documents` (MiniLM, normalized, cached to `data/processed/embeddings_<name>.npz` with a fingerprint), `semantic_search` (skips near-copies > 0.98), `find_similar_articles`, `keyword_search` (TF-IDF baseline), `expand_query` (nearest corpus words in embedding space + WordNet synonyms the corpus uses; spelling variants skipped; `last_expansion`).
- `generator.py` (`ContentEnhancer`): `enhance_article` (headline + brief summary, tone vs. its category, 3 related articles, key entities with corpus counts / main category / graph neighbours / optional Wikipedia REST summary, plain-English `notes`), `generate_insights` (category mix, tone, most negative/positive category, worst article, emotions, dates and tone change, languages, sources, top entities).
- **First-run results:** ROUGE-1/2/L on BBC: extractive 0.49/0.38/0.36, Lead-3 0.44/0.36/0.35, BART 0.34/0.25/0.26; on CNN/DM: BART 0.45/0.22/0.32, Lead-3 0.40/0.18/0.25, extractive 0.31/0.11/0.19. Semantic search clearly beats keyword search (see README).
- **Fixes after the first run:** embedding-only expansion with 2× weight on the user's words and no near-duplicate words; entity title/short-name clean-up and a Wikipedia relevance check ("Fox" returned the animal); headlines = first complete sentence; BART warnings silenced; CC-News insights limited to Jun 2015 – Mar 2017.
- **Second run:** expansion now never hurts (small gains); Liam Fox / Michael Howard get correct Wikipedia pages; CC-News insights find January 2017 as the lowest month (matches notebook 02). Known remaining issue: "Mrs Howard" merged into Michael Howard (could keep female titles).

### Other finished pieces
- `src/newsbot_system.py` `NewsBot2System.analyze_article` (classification, sentiment, entities; other sections fill in once modules exist).
- Notebook 01 (data exploration + analysis), notebook 02 (all of the above, with a full Analysis cell).
- Docs written and current: README, technical documentation, user guide, API reference, deployment guide.

---

## What's left (stubs in the code + project plan rows)

### Module A – Topic modeling (`src/analysis/topic_modeler.py`, notebook 03) – done Dec 7, 2026 (Sergio's version + completion)
- Sergio built the first full version (Dec 7). Completed on top: news filler-word removal (`TOPIC_EXTRA_STOPWORDS`), automatic topic names (`THEME_WORDS`), `evaluation.topic_coherence()` used by `find_optimal_topics()` over 5–15 topics, `coherence()`, `topics_table()`, `compare_clusters()` (purity / adjusted Rand / NMI), topic shares in `track_topic_trends()`, small HTML chart, `plot_topic_coherence()`.
- BBC results (deterministic): NMF 5 topics = BBC's 5 categories, purity 0.91, ARI 0.79; LDA 5 purity 0.87, ARI 0.71; coherence best NMF 15 (0.821, flat 0.78–0.82), LDA 5 (0.709).
- **Run done (Dec 7), Analysis written.** CC-News: best 12 topics (0.735); peaks match real events (Pope Jun/Oct 2015, Trump Aug/Nov 2016 + Jan 2017, Rio Olympics Aug 2016, VW scandal Sep 2015); Cars = 54% of Mar 2017 is a data artifact. Charts in `data/results/`.

### Module B – remaining
- Optional: `cluster_similar_content` (KMeans on embeddings), `detect_information_gaps`.

### Module C – Multilingual (`src/multilingual/`, notebook 05, GPU) – done Dec 8, 2026 (run twice; Analysis written)
- `language_detector.py` (Sergio's first version + `detection_report`, 50-char reliability rule, no rule-based fallback).
- `translator.py`: MarianMT via `AutoModelForSeq2SeqLM`; `translate_text`, `translate_batch` (chunks of whole sentences ≤ 200 tokens, loop block + sentence-by-sentence retry, `fix_mojibake`, shared GPU batches, routes through English if no direct model), `assess_translation_quality` / `assess_quality_batch` (back-translation; BLEU, chrF via sacrebleu; similarity via `paraphrase-multilingual-MiniLM-L12-v2`), `quality_report`.
- `cross_lingual_analyzer.py`: `analyze_cross_lingual` (per language: count, tone on English version, top names, top topics from one shared NMF model), `build_reference` + `extract_cultural_context` (names English news rarely mentions; Wikipedia explanations checked for relevance), `compare_story_coverage` (added Dec 8: the same story in each language, matched on the original text with multilingual embeddings within ±3 days or by a question; compares tone, shared names and names only one language mentions).
- Notebook 05: detection accuracy on 8,000 CC-News articles (whole vs headline), 100 translated articles per language, quality on 30 per language, comparison table + charts, cultural-context examples. **First run (Dec 8):** detection 99.9% (whole) / 92.2% (headlines; reliable ones 97.8%). Found translation loops, dropped text (German 24% shorter) and garbled Spanish accents → fixed (`no_repeat_ngram_size=4`, retry runaway chunks, 200-token chunks, `fix_mojibake`, `tidy_name`). **Second run (Dec 8):** no loops; BLEU es 58.0 / it 55.6 / de 45.4 (was 39.8 / 31.5 / 24.6); German length 0.91 of the original (was 0.76). Spanish news most negative (34% negative) with most politics/crime; Italian most sport (32%). Cultural context: good explanations (De la Rúa) plus one wrong one ("Congreso" → Chilean band). Analysis written. **Third run (Dec 8):** same numbers as the second run. Section 6 (story coverage): 8 real shared stories by date (Carrie Fisher, Peres, encyclical, Turkey coup…); question mode finds topics rather than exact events. Analysis part 6 written. **Notebook 05 complete.**

### Module D – Conversation (`src/conversation/`, notebook 06) – done Dec 4, 2026 (run twice; Analysis written)
- `intent_classifier.py`: TF-IDF + LR on `intent_examples.TRAIN_EXAMPLES` (20 per intent); keyword rules when confidence < 0.40. **89.6% on 48 unseen test questions** (CV on training 55%). `extract_query_entities`: category, sentiment, timeframe, names (spaCy + graph names), topic, sort.
- `query_processor.py`: `QueryProcessor(articles, search_engine, summarizer, sentiment, graph, reference_date)`; follow-ups merge details with the last turn; `split_multi_part`; actions search/summarize/analyze/compare/explain/help. Notebook 06 answers from English CC-News (predicted categories), "today" = 2016-12-31.
- `response_generator.py`: one template per action, helpful message when nothing is found.
- **Run results:** follow-ups and the two-part question worked; Apple → iPhone, Tim Cook (CEO of); weak point = predicted CC-News categories. First-run bugs fixed: graph names that are ordinary words ("Tech", "WHO") matched questions; articles after "today" were included.
- Wired into `NewsBot2System` (Dec 8) – `process_query` answers from the collection given to `index_articles`.

### Integration and wrap-up
- **Code done Dec 8, 2026** (on top of Sergio's first version of `NewsBot2System`, notebook 07 and `batch_analysis`):
  - `newsbot_system.py`: every slot filled with the finished class; `components()`, `index_articles()`; `analyze_article()` fills every section with per-step timings and errors; `batch_analysis()` batches language detection, translation and summaries, then runs each article with a progress bar; `results_table()`; `generate_insights_report()` (JSON + Markdown + CSV + charts); `benchmark()`.
  - `utils/export.py`: `export_markdown_report`, `report_to_markdown`, `export_csv`. `utils/benchmark.py`: `time_steps`, `compare_devices` (GPU vs CPU).
  - `device` option added to the summarizer, search engine, translator and emotion model.
  - Fix: the enhancer crashed on collections with an empty category column (CC-News); `index_articles` now fills it with predicted categories (`category_source = "predicted"`).
  - `tests/test_integration.py`: 14 tests (every section filled, translation first, one failing step/article doesn't stop the rest, one translation batch per language, report + exports, conversation, timing incl. scaling, spaCy graph).
- Notebook 07 rebuilt: train, index, 3 articles end to end (+ check every section is filled), 100-article batch (75 en + 25 es), insights report, conversation, GPU vs CPU timing. **Run Dec 8: no errors; Analysis written; timing table in the technical doc** (BART 25× and MarianMT 20× faster on the T4; batch of 100 in 123 s, 0 failures). Fix after the run: the report's "seconds per article" now counts the whole batch (1.23 s), not just the per-article steps (0.106 s).
- **Then: run all 7 notebooks in a fresh Colab session** and fix anything that breaks.

### Web app (bonus) - done Dec 8, 2026, runs locally
- `app/build_data.py` (run once: train on BBC, index 2,000 English CC-News articles, save to `data/models/newsbot_app/`), `app/web.py` (Gradio: Analyze, Chat, Explore, About tabs; 127.0.0.1 only), `run_app.bat` (Windows double-click).
- `NewsBot2System.save()` / `load()`, and `index_articles(embeddings=, graph=)` so loading doesn't rebuild anything.
- Fixes along the way: the summarizer kept using BART once loaded even when switched off; cultural context in the system now uses the knowledge graph's English article counts (London is no longer "needs context").
- **Notebook 08 (Dec 8):** the second way to start the app, inside Colab (private, `share=False`). It builds the app data in the session or uploads a saved `newsbot_app.zip`, and can download the build. Dry-run here: build, load in 1 s, page serves, upload works for both zip layouts. **Not yet run in Colab.**
- `tests/test_web_app.py` (8 tests). Tested here with stand-in models: build 141 s (BBC collection), load 0.5 s, the page serves.
- **Works on Rich's laptop (Windows 11, CPU only, Python 3.12, Dec 8):** built from 2,000 CC-News articles (ensemble classifier, 5,547 names in the graph), and the app runs. Setup notes: Python 3.14 was the only version installed, so 3.12 was added with `py install 3.12`. Smart App Control blocked pip.exe and SciPy's DLLs until it was turned off. Both are now in the deployment guide's troubleshooting.
- **Docs:** README, technical doc (+ PDF `reports/FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf`), API reference and user guide done Dec 8 (no TODOs). **Executive summary done Dec 8** (`reports/FP_ExecutiveSummary_RichFox_SanchezFox_ITAI2373.pdf`, source `reports/executive_summary.md`: 100 articles/day ≈ 900 h ≈ $46.6k/yr saved vs $9.7k year-1 cost, payback ~2.5 months; compared with Google Alerts, Feedly, Cision, Meltwater). **Done Dec 10:** slides (`reports/FP_Presentation_RichFox_SanchezFox_ITAI2373.pptx`, 18 slides with speaker notes, presenter marked; Markdown copy `docs/presentation.md`, images in `docs/images/`), reflective journal (`reports/FP_ReflectiveJournal_RichFox_SanchezFox_ITAI2373.pdf`; Markdown copy `docs/reflective_journal.md`), individual contributions. Canvas copies for both members are in the local `Submission/` folder. Chat box in the web app now fills ~70% of the window height.
- **Optional bonus:** web app (the midterm had a Gradio app), research extension.

---

## Conventions to keep

- Notebooks: first cell = setup (don't change except to improve); each section has a markdown intro in plain language, code cells, and the notebook ends with a `## Analysis` markdown cell written from real outputs.
- New features expose small, documented methods; heavy models load lazily on first use; English-only tools log a warning if non-English rows are passed.
- Tests use small built-in examples and stand-ins (e.g. a fake emotion model) so they run fast without downloads; spaCy tests skip if the model isn't installed.
- Report limitations honestly in the Analysis cells, README and technical doc.
