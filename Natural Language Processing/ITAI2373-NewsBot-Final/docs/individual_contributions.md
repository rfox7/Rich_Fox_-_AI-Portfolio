# Individual Contributions

> Required by the project instructions: "Each person's contribution must be clearly documented."
> Update this as you go - it also feeds the Reflective Journal.

## Richard Fox

| Area | What I did | Files |
|---|---|---|
| Project setup | Moved the midterm notebook into the `src/` package, config, tests and 7 notebooks | `src/`, `config/`, `tests/`, `notebooks/` |
| TODO | | |

## Sergio Sanchez

| Area | What I did | Files |
|---|---|---|
| TODO | | |

## Shared work

| Area | Notes |
|---|---|
| TODO | |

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

TODO: add any other AI help as it happens.
