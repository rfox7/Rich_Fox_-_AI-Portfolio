# Individual Contributions

> Required by the project instructions: "Each person's contribution must be clearly documented."

## Richard Fox

| Area | What I did | Files |
|---|---|---|
| Project lead | Project plan and task tracker (Google Sheets), task split, deadlines | – |
| Project setup | Moved the midterm notebook into the `src/` package, config, tests and 7 notebooks | `src/`, `config/`, `tests/`, `notebooks/` |
| Modules A, B, C, D, charts, integration, web app | Directed and built these with AI assistance (see below): classification upgrades, sentiment over time, emotions, unusual weeks, relationships and knowledge graph; summaries, ROUGE, search, enhancement; translation, quality, cross-language comparison, cultural context, story matching; conversation; charts; `NewsBot2System`; the web app | `src/`, `app/`, notebooks 02, 04–08 |
| Data and evaluation choices | Dated CC-News for trends and languages; both ROUGE reference sets (BBC News Summary and CNN/DailyMail) | `src/data_processing/data_validator.py` |
| Running and checking | Ran every notebook in Colab, reported problems, verified fixes; reviewed Sergio's notebooks 03 and 05; tested the web app on Windows | `notebooks/` |

## Sergio Sanchez

| Area | What I did | Files |
|---|---|---|
| Topic modeling | First full version of `TopicModeler`: LDA and NMF, topic words, coherence-based topic count, topic trends, clustering, plotly topic chart; first version of notebook 03 | `src/analysis/topic_modeler.py`, `notebooks/03_Topic_Modeling.ipynb` |
| Language detection | First version of `LanguageDetector` (langdetect with seed, confidence, reliable flag, batch) and of notebook 05 | `src/multilingual/language_detector.py`, `notebooks/05_Multilingual_Analysis.ipynb` |
| System integration | First version of `NewsBot2System` connecting the finished modules safely (`_safe`), the first `batch_analysis()` with a progress bar and per-article error handling, the first `generate_insights_report()`, and the first notebook 07 | `src/newsbot_system.py`, `notebooks/07_System_Integration.ipynb` |

## Shared work

| Area | Notes |
|---|---|
| Midterm NewsBot | Both: the October 2026 midterm system this project builds on |
| Reviews | Each notebook was run in Colab and its results checked before its Analysis was kept |

## AI assistance

Claude (Anthropic) helped set up the project structure, move midterm code into modules, and write starter tests. It also wrote:
- the CC-News loader (`load_ccnews_dataset()` with month-balanced sampling) in `src/data_processing/data_validator.py`
- the classifier upgrades in `src/analysis/classifier.py`: the soft-voting ensemble, picking the best model by cross-validation, and `predict_multi_label()`, plus their tests and the notebook 02 cells
- `predict_batch()` and the notebook 02 section that labels English CC-News articles
- sentiment over time: `analyze_article_sentiment()`, `score_articles()`, `track_sentiment_over_time()` in `src/analysis/sentiment_analyzer.py`, `plot_sentiment_timeline()` in `src/utils/visualization.py`, their tests, and the notebook 02 sentiment section
- emotion analysis: `analyze_emotions()` and `score_emotions()` in `src/analysis/sentiment_analyzer.py`, their tests, and the notebook 02 emotions section
- sentiment anomalies: `detect_sentiment_anomalies()` and `anomaly_headlines()`, red circles in `plot_sentiment_timeline()`, their tests, and the notebook 02 unusual-weeks section
- entity relationships and knowledge graph: `extract_relationships()`, `build_knowledge_graph()`, `find_entity_connections()`, `top_entities()` in `src/analysis/ner_extractor.py`, `plot_knowledge_graph()` in `src/utils/visualization.py`, `tests/test_ner.py`, and the notebook 02 entities section, plus the entity-name cleanup (spelling variants, photo credits, a website's own name, surname merging)

- language models (Module B, notebook 04): the extractive and BART summarizer, headlines and multi-article summaries in `src/language_models/summarizer.py`; `rouge_scores()` and `rouge_table()` in `src/utils/evaluation.py`; the BBC News Summary and CNN/DailyMail loaders in `src/data_processing/data_validator.py`; embeddings, semantic and keyword search, similar articles and query expansion in `src/language_models/embeddings.py`; `enhance_article()` and `generate_insights()` in `src/language_models/generator.py`; `tests/test_language_models.py`; and notebook 04
- conversational interface (Module D, notebook 06): the intent classifier and its 168 example questions (`src/conversation/intent_classifier.py`, `intent_examples.py`), question details, follow-ups and two-part questions in `query_processor.py`, the reply templates in `response_generator.py`, `intent_accuracy()` in `src/utils/evaluation.py`, `tests/test_conversation.py`, and notebook 06
- charts: `plot_topic_trends()`, `save_figure()`, the interactive plotly versions of the three charts in `src/utils/visualization.py`, `tests/test_visualization.py`, and the chart-saving cells in notebook 02
- topic modeling, on top of Sergio's version: news filler-word removal, automatic topic names, `topic_coherence()` in `src/utils/evaluation.py` and its use in `find_optimal_topics()` (5–15 topics), `coherence()`, `topics_table()`, `compare_clusters()` (purity, adjusted Rand, NMI), scaled topic shares in `track_topic_trends()`, the smaller HTML chart, `plot_topic_coherence()`, `tests/test_topic_modeling.py` (2 tests switched on, 11 added), and the full notebook 03 workflow
- multilingual (Module C, notebook 05), on top of Sergio's detector: `detection_report()`, the 50-character reliability rule and removal of the rule-based fallback; `Translator` (MarianMT loading, chunking, batching, routing through English, back-translation quality with BLEU/chrF/embeddings); `CrossLingualAnalyzer` (`analyze_cross_lingual`, `build_reference`, `extract_cultural_context`, `compare_story_coverage`); `tests/test_multilingual.py`; translation fixes after the first run (loop block, retry, 200-token chunks, accent repair, name clean-up); and notebook 05 on real CC-News data, run twice, with its Analysis

- system integration, on top of Sergio's version: every module wired into `NewsBot2System` (`components()`, `index_articles()`, `analyze_article()` with every section, per-step timings and errors, translation first for other languages), batched `batch_analysis()`, `results_table()`, `generate_insights_report()`, `export_markdown_report()`/`export_csv()` in `src/utils/export.py`, the timing helpers in `src/utils/benchmark.py`, `tests/test_integration.py`, and the rebuilt notebook 07
- the web app: `app/build_data.py`, `app/web.py`, `run_app.bat`, notebook 08 (the Colab version), `NewsBot2System.save()`/`load()`, `tests/test_web_app.py`, and its setup steps in the deployment guide and user guide

- the two optional search/insight methods: `cluster_similar_content()` (story clusters) and `detect_information_gaps()` (what coverage is missing), with their tests
- the notebook Analysis sections and most of the documentation, from our runs' results
- the executive summary draft (`reports/executive_summary.md`): competitor prices and wage figures from public sources (cited in the report), savings worked out from our measured timings and stated assumptions
