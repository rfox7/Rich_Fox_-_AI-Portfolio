# NewsBot 2.0 – API Reference

> Fill in each class as it is finished. Copy signatures and docstrings from the code.

## `src.newsbot_system.NewsBot2System`

| Method | Returns | Description |
|---|---|---|
| `train_classifier(df)` | dict | Trains the category classifier on a DataFrame with `title`, `content`, `category` |
| `analyze_article(title, content)` | dict | Full analysis: classification, sentiment, entities, topics, summary, language, insights |
| `process_query(user_query)` | str | Answers a plain-English question |
| `batch_analysis(df)` | list | TODO |
| `generate_insights_report(df, report_type)` | dict | TODO |

## `src.analysis.classifier.AdvancedNewsClassifier`

| Method | Returns | Description |
|---|---|---|
| `train(titles, contents, labels, run_cv=True)` | dict | Trains NB, LR, SVM and a soft-voting ensemble of the three; keeps the best by cross-validation (by test accuracy if `run_cv=False`) |
| `predict_with_confidence(title, content)` | dict | `category`, `confidence`, `alternatives`, `probabilities`, `needs_review` |
| `predict_batch(titles, contents)` | DataFrame | Classifies many articles at once: `predicted_category`, `confidence`, `needs_review`, one `prob_<Category>` column per category |
| `predict_multi_label(title, content, cutoff=0.3)` | list | Every category with probability ≥ `cutoff`, highest first; always at least one |
| `explain_prediction(title, content, top_n=8)` | list | Words that pushed the prediction, with weights |
| `evaluation_report()` | dict | Classification report and confusion matrix |
| `save(path)` / `load(path)` | – / self | Save or load the trained model |

## `src.analysis.sentiment_analyzer.SentimentEvolutionTracker`

| Method | Returns | Description |
|---|---|---|
| `analyze_sentiment(text)` | dict | VADER `compound`, `pos`, `neu`, `neg`, `sentiment_label` |
| `analyze_many(texts)` | DataFrame | One row per text |
| `track_sentiment_over_time(df, ...)` | DataFrame | TODO |

## `src.analysis.ner_extractor.EntityRelationshipMapper`

| Method | Returns | Description |
|---|---|---|
| `extract_entities(text)` | list | Entities with label and character positions |
| `extract_entities_batch(texts)` | list | Faster version for many articles |
| `extract_syntactic_features(text)` | dict | Subjects, objects, noun phrases |
| `extract_relationships(text)` | list | TODO |
| `build_knowledge_graph(texts)` | graph | TODO |

## TODO: TopicModeler, IntelligentSummarizer, SemanticSearchEngine, ContentEnhancer, LanguageDetector, Translator, CrossLingualAnalyzer, IntentClassifier, QueryProcessor, ResponseGenerator
