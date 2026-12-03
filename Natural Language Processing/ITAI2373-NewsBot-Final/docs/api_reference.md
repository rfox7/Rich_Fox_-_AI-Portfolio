# NewsBot 2.0 – API Reference

> Every finished class and function, with what it returns. Full details are in each function's docstring.

## `src.newsbot_system.NewsBot2System`

| Method | Returns | Description |
|---|---|---|
| `train_classifier(df)` | dict | Trains the category classifier on a DataFrame with `title`, `content`, `category` |
| `analyze_article(title, content)` | dict | Full analysis: classification, sentiment, entities, topics, summary, language, insights |
| `process_query(user_query)` | str | Answers a plain-English question |
| `batch_analysis(df)` | list | TODO |
| `generate_insights_report(df, report_type)` | dict | TODO |

## `src.data_processing.data_validator`

| Function / method | Returns | Description |
|---|---|---|
| `load_bbc_dataset(path=settings.BBC_DATASET_PATH)` | DataFrame | BBC News CSV in the standard columns: `article_id`, `title` (first 8 words), `content`, `category`, `date` (empty), `source`, `language` |
| `load_ccnews_dataset(languages=None, n_per_language=2000, start_date=None, end_date=None, min_articles_per_month=500, min_words=80, seed=42, use_cache=True)` | DataFrame | Dated CC-News sample in the standard columns, the same number of articles per month for every language, limited to the months all languages share. Saved in `data/processed/` |
| `load_all_datasets(**ccnews_kwargs)` | DataFrame | BBC + CC-News together |
| `clean_ccnews(raw, language, min_words=80)` | DataFrame | Maps raw CC-News rows to the standard columns; drops rows with no title/date, short articles and duplicates |
| `ccnews_month_coverage(language)` | DataFrame | Articles per month (and where to find them) in a language's full CC-News data |
| `shared_months(languages, min_articles_per_month=500, start_date=None, end_date=None)` | list | Months every language covers with enough articles |
| `DataValidator().remove_duplicates(df, column="content")` | (DataFrame, int) | Drops duplicate articles; returns how many were removed |
| `DataValidator().report(df)` | dict | Rows, missing values, empty and duplicate articles, average words, whether there are dates |

## `src.data_processing.text_preprocessor.TextPreprocessor`

| Method | Returns | Description |
|---|---|---|
| `clean_text(text, keep_case=False)` | str | Removes HTML, links, emails, numbers and symbols; lowercases unless `keep_case=True` (use that before NER) |
| `preprocess(text)` | str | Clean, split into words, drop stopwords and short words, lemmatize |
| `preprocess_series(texts)` | list | `preprocess` for many texts |

## `src.data_processing.feature_extractor.FeatureExtractor`

| Method | Returns | Description |
|---|---|---|
| `fit_transform(processed_texts, full_texts, titles, sentiments)` | array | TF-IDF + scaled sentiment + scaled length features (fits on this data) |
| `transform(...)` | array | Same features for new articles |
| `feature_names()` | list | TF-IDF words followed by the 7 extra feature names |
| `top_terms_by_category(processed_texts, categories, n_terms=10)` | dict | Highest average TF-IDF words per category |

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
| `analyze_article_sentiment(text)` | dict | Tone of a whole article: average VADER score of its sentences (`compound`, `n_sentences`, `sentiment_label`) |
| `score_articles(df)` | DataFrame | Copy of `df` with `compound` and `sentiment_label` added (title + content) |
| `track_sentiment_over_time(df, date_col="date", freq="M", group_col=None, min_articles=5)` | DataFrame | Average tone per day/week/month (`D`/`W`/`M`), optionally per group: `period`, `n_articles`, `avg_compound`, `pct_positive`, `pct_negative`. English text only |
| `detect_sentiment_anomalies(timeline, z_threshold=2.0, value_col="avg_compound", group_col=None)` | DataFrame | Adds `z_score`, `anomaly` and `direction` to a `track_sentiment_over_time()` result; flags periods with \|z\| ≥ 2 |
| `anomaly_headlines(df, period_start, freq="W", n=5)` | DataFrame | The most negative and most positive articles of one period, to see what happened |
| `analyze_emotions(text, max_sentences=5)` | dict | Emotion scores for one article (anger, disgust, fear, joy, neutral, sadness, surprise; they add up to 1), averaged over the title and first sentences, plus `dominant_emotion` and `dominant_non_neutral`. Uses `j-hartmann/emotion-english-distilroberta-base`; English only |
| `score_emotions(df, max_sentences=5, batch_size=32)` | DataFrame | Copy of `df` with one column per emotion plus `dominant_emotion` and `dominant_non_neutral`; all sentences scored in one batched run (use a GPU) |

## `src.analysis.ner_extractor.EntityRelationshipMapper`

| Method | Returns | Description |
|---|---|---|
| `extract_entities(text)` | list | Entities with label and character positions |
| `extract_entities_batch(texts)` | list | Faster version for many articles |
| `extract_syntactic_features(text)` | dict | Subjects, objects, noun phrases |
| `extract_relationships(text, labels=None)` | list | (entity, relation, entity) triples from the dependency parse: subject–verb–object ("Microsoft acquired LinkedIn" → acquire), passive "by", prepositions ("meet with"), "agreed to buy", job titles ("Apple CEO Tim Cook" → ceo of). Each dict: `source`, `source_label`, `relation`, `target`, `target_label`, `sentence` |
| `build_knowledge_graph(texts, article_ids=None, sources=None, labels=None, max_entities_per_article=10, min_mentions=2)` | networkx.Graph | Nodes = entities (`label`, `articles`); edges = same article (`weight` = number of articles, `article_ids`) plus any `relations` found. Merges a lone surname into the matching full name ("Trump" → "Donald Trump"; if several people share it, only when one is mentioned 3× more than the next). With `sources`, ignores a website's own name on its own pages. Also sets `.relationships` (DataFrame of all triples with `article_id`) |
| `canonical_name(text)` | str | Tidied entity name: drops "the" and "'s", maps spelling variants to one name (`settings.ENTITY_ALIASES`, e.g. "U.S." → "United States"), returns "" for photo credits and links |
| `find_entity_connections(graph, entity1, entity2)` | dict or None | Shortest chain of links: `source`, `target`, `hops`, `path`, `steps` (`from`, `to`, `articles_together`, `relations`). Names matched ignoring case or partly; `ValueError` with suggestions if a name isn't found; `None` if not connected |
| `top_entities(graph, n=15, label=None)` | DataFrame | Most-mentioned entities with type, number of articles and number of connections |

## `src.utils.visualization`

| Function | Returns | Description |
|---|---|---|
| `plot_knowledge_graph(graph, max_nodes=40, center=None, min_weight=2)` | Axes | Network chart: node size = articles (relative to the largest), color = entity type, dark lines = relationships found; `center` zooms in on one entity. Draws the largest connected group and lists entities left without links underneath |
| `plot_sentiment_timeline(timeline_df, group_col=None, value_col="avg_compound")` | Axes | Line chart of a `track_sentiment_over_time()` result, one line per group; circles flagged periods in red if the table has an `anomaly` column |
| `plot_confusion_matrix(cm, labels, title)` | Axes | Heatmap of a confusion matrix |
| `plot_category_distribution(df, column="category")` | Axes | Bar chart of articles per category |

## `src.utils.evaluation` and `src.utils.export`

| Function | Returns | Description |
|---|---|---|
| `classification_metrics(y_true, y_pred)` | dict | Accuracy, macro F1 and the per-category report |
| `topic_diversity(topic_words)` | float | Share of unique words across topics (1.0 = no overlap) |
| `export_json(results, name="analysis")` | str | Saves results to `data/results/<name>_<timestamp>.json`; returns the path |
| `topic_coherence`, `rouge_scores`, `intent_accuracy`, `export_markdown_report` | – | TODO |

## TODO: TopicModeler, IntelligentSummarizer, SemanticSearchEngine, ContentEnhancer, LanguageDetector, Translator, CrossLingualAnalyzer, IntentClassifier, QueryProcessor, ResponseGenerator
