# NewsBot 2.0 – API Reference

> Every public class, method and function, with its arguments and what it returns. Full details are in each function's docstring. Appendix to the technical documentation.

## `src.newsbot_system.NewsBot2System`

`NewsBot2System(load_ner=True, use_transformers=True, n_topics=10, topic_method="nmf", device=None)` fills every slot with the finished class: `preprocessor`, `classifier`, `sentiment`, `entity_mapper`, `topic_modeler`, `summarizer`, `search_engine`, `enhancer`, `language_detector`, `translator`, `cross_lingual`, `intent_classifier`, `query_processor`. Big models load the first time they're used. `use_transformers=False` means extractive summaries and no emotions (fast, no downloads); `device="cpu"`/`"cuda"` forces a device.

| Method | Returns | Description |
|---|---|---|
| `components()` | DataFrame | Each slot, its class and status (e.g. "needs index_articles()", "BART loads on first use") |
| `train_classifier(df, run_cv=True)` | dict | Trains the category classifier on `title`, `content`, `category` and fits the topic model (named topics) |
| `index_articles(df, cache_name=None, build_graph=True, reference_date=None, embeddings=None, graph=None)` | DataFrame | `embeddings`/`graph`: already computed (from `save()`), so nothing is rebuilt. Loads the collection used by search, similar articles, insights and conversation: predicts categories when there are none (`category_source = "predicted"`), scores tone, encodes for search, builds the knowledge graph, hands it all to the query processor |
| `analyze_article(title, content, summarize=True, translate=True, emotions=True, relationships=True, similar=True, cultural_context=True, enhance=False, language=None)` | dict | Every section in `SECTIONS`: `language`, `translation` (other languages, done first), `classification`, `sentiment`, `emotions`, `entities`, `relationships`, `topics` (named), `summary` + `summary_method`, `headline`, `similar_articles` (after `index_articles`), `cultural_context` (other languages), `enhancement` (Wikipedia, only with `enhance=True`), `insights`. Plus `timings` (seconds per step), `errors` (steps that failed) and `total_seconds` |
| `batch_analysis(df, summarize=True, translate=True, emotions=False, relationships=False, similar=False, cultural_context=False, show_progress=True)` | list of dicts | Many articles: language detection, translation (one batch per language) and summaries in batches first, then each article with a progress bar. A failed article or step is recorded in its `error`/`errors`; the rest carry on |
| `results_table(records)` | DataFrame | One row per analyzed article: language, English title, category, confidence, tone, emotion, main topic, key names, summary, seconds, error |
| `generate_insights_report(df=None, records=None, report_type="comprehensive", name="insights_report", save=True, charts=True)` | dict | Collection report: overview, plain-English insights, categories, tone (overall, by category, by month), topics, most-mentioned names, the analyzed batch (`seconds_per_article` = the whole batch incl. batched translation and summaries; `per_article_steps_seconds` = the per-article steps only), charts. Saved as JSON + Markdown (+ batch CSV) in `data/results/`; paths in `saved_to`. `"brief"` = overview + insights |
| `process_query(user_query)` | str | Answers a plain-English question about the indexed articles (needs `index_articles` first) |
| `save(folder=None)` | Path | Saves what takes long to build to `data/models/newsbot_app/` (git-ignored): `classifier.joblib`, `topic_model.joblib`, `articles.pkl` (indexed collection), `embeddings.npy`, `knowledge_graph.joblib`, `info.json`. Pretrained models aren't saved |
| `NewsBot2System.load(folder=None, **kwargs)` | NewsBot2System | Loads a saved system in seconds, ready for analysis, search and chat; `kwargs` go to the constructor (e.g. `device="cpu"`). `info` holds `info.json` |
| `generate_article_insights(results)` | list | Plain-English insights for one `analyze_article` result (language, category or review flag, tone, emotion, key names, a relationship, main topic, most similar article, names needing context, failed steps) |
| `benchmark(df, n=100, steps=(...), translation_language=None, max_seconds_per_step=600)` | DataFrame | Times classification, NER, summary, translation and search on `n` articles (see `src.utils.benchmark`) |

## `app` - local web app

| Function | Returns | Description |
|---|---|---|
| `python -m app.build_data [--collection ccnews\|bbc] [--articles 2000] [--reference-date 2016-12-31] [--folder ...]` | – | Trains on BBC, indexes the news collection and saves it with `NewsBot2System.save()` |
| `app.build_data.build(collection="ccnews", n_articles=2000, reference_date=None, folder=None, bbc_path=None)` | Path | The same, from Python |
| `python -m app.web [--port 7860] [--cpu] [--no-browser] [--folder ...]` | – | Starts the Gradio page on http://127.0.0.1:7860 (local only, `share=False`) |
| `app.web.analyze(bot, title, content, ai_summary=False, emotions=True, background=False)` | tuple | What the Analyze tab shows: overview (Markdown), category probabilities, summary, highlighted names, details, insights, English translation |
| `app.web.chat(bot, message, history)` | (list, str) | Adds the question and answer to the chat history (role/content messages) |
| `app.web.story_groups(bot, n_groups=8)` | DataFrame | Explore tab: `cluster_similar_content()` as a readable table (articles, describing words, example headlines, main subject, tone) |
| `app.web.coverage_gaps(bot, topic)` | str | Explore tab: `detect_information_gaps()` as Markdown |
| `app.web.build_ui(bot)` | gr.Blocks | The page: Analyze, Chat, Explore and About tabs |
| `app.web.load_bot(folder=None, device=None)` | NewsBot2System | `NewsBot2System.load()` for the app |
| `app.web.new_conversation(bot)` | (list, str) | Clears the chat and the conversation memory |
| `app.web.about_md(bot)` | str | The About tab: what's loaded, speeds on this computer, limits |
| `app.web.main(argv=None)` / `app.build_data.main(argv=None)` | – | The command-line entry points behind `python -m app.web` / `python -m app.build_data` |

## `src.utils.benchmark`

| Function | Returns | Description |
|---|---|---|
| `time_steps(bot, df, n=100, steps=STEPS, device=None, translation_language=None, max_seconds_per_step=600)` | DataFrame | Seconds and ms per article for each step on one device, with model-loading time separately. Slow steps are timed on fewer articles and scaled up (`scaled_from`) |
| `compare_devices(bot, df, n=100, ...)` | DataFrame | GPU vs CPU side by side with the speed-up (CPU only if there's no GPU). Classification and NER run on the CPU either way |

## `src.data_processing.data_validator`

| Function / method | Returns | Description |
|---|---|---|
| `load_bbc_dataset(path=settings.BBC_DATASET_PATH)` | DataFrame | BBC News CSV in the standard columns: `article_id`, `title` (first 8 words), `content`, `category`, `date` (empty), `source`, `language` |
| `load_ccnews_dataset(languages=None, n_per_language=2000, start_date=None, end_date=None, min_articles_per_month=500, min_words=80, seed=42, use_cache=True)` | DataFrame | Dated CC-News sample in the standard columns, the same number of articles per month for every language, limited to the months all languages share. Saved in `data/processed/` |
| `load_all_datasets(**ccnews_kwargs)` | DataFrame | BBC + CC-News together |
| `load_bbc_summary_dataset(path=settings.BBC_SUMMARY_PATH)` | DataFrame | BBC News Summary (Kaggle zip or unzipped folder): `article_id`, `category`, `title` (real headline), `content`, `reference` (extractive summary). Duplicate copies in the zip are merged; glued sentences are fixed |
| `load_cnn_dailymail(n_articles=200, seed=42, max_words=None)` | DataFrame | Random sample of the CNN/DailyMail 3.0.0 **test** split from Hugging Face: `article_id`, `content`, `reference` (highlights) |
| `clean_ccnews(raw, language, min_words=80)` | DataFrame | Maps raw CC-News rows to the standard columns; drops rows with no title/date, short articles and duplicates |
| `ccnews_month_coverage(language)` | DataFrame | Articles per month (and where to find them) in a language's full CC-News data |
| `shared_months(languages, min_articles_per_month=500, start_date=None, end_date=None)` | list | Months every language covers with enough articles |
| `DataValidator().remove_duplicates(df, column="content")` | (DataFrame, int) | Drops duplicate articles; returns how many were removed |
| `DataValidator().report(df)` | dict | Rows, missing values, empty and duplicate articles, average words, whether there are dates |
| `DataValidator().check_columns(df)` | list | Required columns (`title`, `content`, `category`) that are missing |

## `src.data_processing.text_preprocessor.TextPreprocessor`

| Method | Returns | Description |
|---|---|---|
| `clean_text(text, keep_case=False)` | str | Removes HTML, links, emails, numbers and symbols; lowercases unless `keep_case=True` (use that before NER) |
| `preprocess(text)` | str | Clean, split into words, drop stopwords and short words, lemmatize |
| `preprocess_series(texts)` | list | `preprocess` for many texts |
| `download_nltk_data()` (module function) | None | Downloads the NLTK packages NewsBot needs (stopwords, WordNet, VADER, tokenizers); safe to call more than once |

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
| `clean_name(text)` | str | Tidies an entity name: drops a leading "the", a trailing "'s" and extra spaces |
| `canonical_name(text)` | str | Tidied entity name: drops "the" and "'s", maps spelling variants to one name (`settings.ENTITY_ALIASES`, e.g. "U.S." → "United States"), returns "" for photo credits and links |
| `find_entity_connections(graph, entity1, entity2)` | dict or None | Shortest chain of links: `source`, `target`, `hops`, `path`, `steps` (`from`, `to`, `articles_together`, `relations`). Names matched ignoring case or partly; `ValueError` with suggestions if a name isn't found; `None` if not connected |
| `top_entities(graph, n=15, label=None)` | DataFrame | Most-mentioned entities with type, number of articles and number of connections |

## `src.utils.visualization`

Every `plot_*` chart below except the confusion matrix and category bars takes **`interactive=False`** (True = a plotly figure with hover details instead of a matplotlib chart) and **`save_as=None`** (a file name without extension: saves `data/results/<name>.png`, or `.html` when interactive).

| Function | Returns | Description |
|---|---|---|
| `save_figure(fig, name, folder=None, dpi=150)` | Path | Saves a matplotlib figure/axes as PNG or a plotly figure as HTML (plotly.js loaded from the internet, so files stay small) in `data/results/` |
| `plot_knowledge_graph(graph, max_nodes=40, center=None, min_weight=2, interactive=False, save_as=None)` | Axes or plotly Figure | Network chart: node size = articles (relative to the largest), color = entity type, dark lines = relationships found; `center` zooms in on one entity. Draws the largest connected group and lists entities left without links underneath. Interactive: hover an entity for type and article count, or a line's midpoint for shared articles and relationships |
| `plot_sentiment_timeline(timeline_df, group_col=None, value_col="avg_compound", interactive=False, save_as=None)` | Axes or plotly Figure | Line chart of a `track_sentiment_over_time()` result, one line per group; circles flagged periods in red if the table has an `anomaly` column. Interactive hover shows the number of articles and z-scores |
| `plot_topic_coherence(scores, best=None, interactive=False, save_as=None)` | Axes or plotly Figure | Coherence vs number of topics; `scores` = `{k: score}` or `{"LDA": {...}, "NMF": {...}}`; best count circled |
| `plot_topic_trends(topic_trends_df, topic_labels=None, kind="area", share=True, top_n=None, interactive=False, save_as=None)` | Axes or plotly Figure | Topic weight over time. Accepts wide (one column per topic) or long (`period`, `topic`, `weight`) tables. `kind="area"` stacks topics (with `share=True`, each period scaled to 100%); `"line"` draws one line per topic. `topic_labels` names topics (dict or list); `top_n` keeps the biggest |
| `plot_confusion_matrix(cm, labels, title)` | Axes | Heatmap of a confusion matrix |
| `plot_category_distribution(df, column="category")` | Axes | Bar chart of articles per category |

## `src.utils.logger`

| Function | Returns | Description |
|---|---|---|
| `get_logger(name)` | logging.Logger | Logger with the project's format; level from the `NEWSBOT_LOG_LEVEL` environment variable (default INFO) |

## `src.utils.evaluation` and `src.utils.export`

| Function | Returns | Description |
|---|---|---|
| `classification_metrics(y_true, y_pred)` | dict | Accuracy, macro F1 and the per-category report |
| `topic_diversity(topic_words)` | float | Share of unique words across topics (1.0 = no overlap) |
| `export_json(results, name="analysis", folder=None)` | str | Saves results to `data/results/<name>_<timestamp>.json`; returns the path |
| `export_csv(table, name="results", folder=None)` | str | Saves a DataFrame or list of dicts to `data/results/<name>.csv` |
| `rouge_scores(reference, summary, detail=False)` | dict | ROUGE-1/2/L F1 (stemmed). With `detail=True`, precision, recall and F1 for each |
| `rouge_table(references, systems)` | DataFrame | Average ROUGE per method; `systems = {"name": [summaries...]}`; adds `avg_words` |
| `intent_accuracy(examples, intent_classifier, return_details=False)` | float (or float, DataFrame) | Share of `(question, intent)` pairs predicted correctly; details = question, expected, predicted, confidence, method, correct |
| `topic_coherence(topic_words, tokenized_texts, coherence="c_v")` | float | Average c_v coherence of the topics (gensim; 0–1, higher = words really appear together) |
| `export_markdown_report(results, name="report", folder=None)` | str | Saves a report as readable Markdown, `data/results/<name>.md`: headings, bullet insights, tables, links to the charts saved next to it. Sections it doesn't know are written as tables or lists |
| `report_to_markdown(report)` | str | The Markdown text itself |

## `src.language_models.summarizer.IntelligentSummarizer`

| Method | Returns | Description |
|---|---|---|
| `IntelligentSummarizer(model_name=settings.SUMMARIZER_MODEL, use_transformer=True, device=None)` | – | `device`: "cpu"/"cuda" (default: GPU if there is one). Switching `use_transformer` off also stops an already-loaded BART from being used. BART loads on first use (~1.6 GB). `use_transformer=False` = extractive only |
| `summarize_extractive(text, n_sentences=3)` | str | The n sentences with the highest total TF-IDF weight, in original order. No GPU or download |
| `summarize_article(text, summary_type="balanced")` | str | BART summary: `"brief"`, `"balanced"` or `"detailed"`. Input cut to 1,024 tokens. Falls back to extractive (1 / 3 / 5 sentences) if BART can't load or fails |
| `summarize_many(texts, summary_type="balanced", batch_size=8)` | list | Same, for many articles in GPU batches |
| `summarize_multiple_articles(texts, focus_topic=None, summary_type="balanced")` | str | Brief summary of each article, then one summary of those. `focus_topic` keeps only articles that mention it |
| `generate_headline(text)` | str | One-line headline (a very short BART summary; extractive fallback cut to 12 words) |
| `assess_summary_quality(reference, summary)` | dict | ROUGE scores (same as `rouge_scores`) |
| `last_method` | str | `"bart"` or `"extractive"` – what the last call actually used |

`split_sentences(text)` (same module) splits text into sentences with NLTK, or a simple rule if NLTK data is missing.

## `src.language_models.embeddings.SemanticSearchEngine`

| Method | Returns | Description |
|---|---|---|
| `SemanticSearchEngine(model_name=settings.EMBEDDING_MODEL, model=None, device=None)` | – | MiniLM loads on first use; `model` lets tests pass a stand-in; `device` "cpu"/"cuda" |
| `encode_documents(texts, documents=None, cache_name=None, show_progress_bar=True)` | ndarray | One normalized 384-number vector per article. `documents` (DataFrame, same order) adds titles/categories to results. `cache_name` saves to `data/processed/embeddings_<name>.npz` and reuses it if the model and texts are unchanged |
| `semantic_search(query, top_k=5, expand=False, skip_duplicates=True)` | list of dict | `expand=True` mixes in the added words' vector (the query counts `ORIGINAL_QUERY_WEIGHT`× as much). Closest articles: `rank`, `index` (row), `score` (cosine), `title`/`category`/`source`/`date` when present, `snippet`. Near-copies of a higher result (> 0.98) are skipped |
| `find_similar_articles(article_index, top_k=5)` | list of dict | Articles most like row `article_index`, leaving out the article and its copies |
| `keyword_search(query, top_k=5, expand=False)` | list of dict | Plain TF-IDF search, for comparison; only finds articles containing the words. `expand=True` adds related words at lower weight |
| `expand_query(query, n_terms=3, method=settings.QUERY_EXPANSION_METHOD)` | str | The query plus related words: `"embedding"` (default; nearest corpus words, spelling variants of the query and of each other skipped), `"wordnet"` (synonyms the articles use) or `"both"`. Added words in `last_expansion` |
| `cluster_similar_content(n_clusters=8, n_words=5, n_examples=3)` | DataFrame | Groups the encoded articles into similar stories (KMeans on the embeddings). `n_clusters` can be a range: the count with the best silhouette score is used (`last_cluster_scores`). One row per cluster, biggest first: `cluster`, `articles`, `share`, `words` (TF-IDF, cluster vs the rest), `examples` (titles nearest the center), and `main_category` + `category_share`, `avg_tone`, `from`/`to` when the documents have them. Each article's cluster: `cluster_labels` |

## `src.language_models.generator.ContentEnhancer`

| Method | Returns | Description |
|---|---|---|
| `ContentEnhancer(entity_mapper=None, search_engine=None, sentiment=None, topics=None, summarizer=None, classifier=None, graph=None)` | – | Every helper is optional; parts that need a missing helper are skipped |
| `enhance_article(text, title=None, category=None, article_index=None, n_related=3, n_entities=3, use_wikipedia=False)` | dict | Entity names: titles dropped for people, a lone first/last name counted under the article's matching full name; Wikipedia only for multi-word person names and only if the summary is close in meaning to the article (`wikipedia_note` says why one was skipped). `headline`, `summary`, `category`, `tone` (score, category average, share of its category it's more positive than), `related_articles`, `entities` (mentions, articles in the corpus, main category, `often_with` from the graph, optional `wikipedia`), and `notes` – plain-English sentences |
| `generate_insights(df, graph=None, max_insights=12, min_month_articles=10)` | list of str | Plain-English findings: category mix, overall tone, most negative/positive category, most negative article, most common emotion, date range and most negative/positive month (months with ≥ `min_month_articles`), languages, sources, most-mentioned entities (uses whichever columns exist) |
| `wikipedia_summary(name, sentences=2)` | str or None | First sentences of the Wikipedia page (needs internet) |
| `detect_information_gaps(df, topic, min_similarity=None, major_sources=10)` | list | What's missing from a topic's coverage, in plain English: big websites that never cover it, languages with none, silent months between covered ones, one website supplying half or more, one-sided tone (≥ 80% positive or negative), only one category, too few articles, and names the knowledge graph links to the topic's main name that its articles never mention. Topic articles are found by meaning (search engine on the same collection; `min_similarity` default `TOPIC_MIN_SIMILARITY`) or else by keywords. `df=None` uses the search engine's collection. Details in `last_gaps` |

## `src.conversation.intent_classifier.IntentClassifier`

| Method | Returns | Description |
|---|---|---|
| `IntentClassifier(keywords=None, examples=None, nlp=None, known_names=None)` | – | `examples` default `intent_examples.TRAIN_EXAMPLES` (20 per intent); `nlp` a spaCy pipeline (loaded on first use; `False` = no spaCy); `known_names` recognised in lowercase |
| `train(examples=None)` | self | TF-IDF (1–2 word phrases) + Logistic Regression |
| `classify_intent(query)` | dict | `intent`, `confidence`, `method` ("model", "keywords" when confidence < `INTENT_MIN_CONFIDENCE`), `scores` per intent. Empty question → help |
| `keyword_intent(query)` | str or None | Keyword-rule intent |
| `extract_query_entities(query)` | dict | Any of: `category`/`categories`, `sentiment`/`sentiments`, `timeframe`/`timeframes` (today, yesterday, week, last_week, month, last_month, year, last_year, recent, "2016-11", "2016"), `names`, `topic`, `sort` (most_negative / most_positive) |
| `set_known_names(names)` | – | Names to match case-insensitively (e.g. knowledge-graph nodes) |

`intent_examples.TRAIN_EXAMPLES` / `TEST_EXAMPLES`: 120 training and 48 separate test questions.

## `src.conversation.query_processor`

| Method | Returns | Description |
|---|---|---|
| `QueryProcessor(newsbot_system=None, articles=None, search_engine=None, summarizer=None, sentiment=None, graph=None, entity_mapper=None, reference_date=None, intent_classifier=None)` | – | `articles`: DataFrame (title, content; date, source, category or predicted_category used when present; tone scored if missing). `search_engine` must be encoded on the same articles in the same order. `reference_date` = "today" (default newest article) |
| `process_query(query)` | str | Splits, classifies, fills follow-up details, runs the action, remembers the turn, returns the reply. Two-part answers are numbered. Details per part in `last_results` |
| `split_multi_part(query)` | list | Splits at "and" / "then" / ";" only when the next word starts a new request |
| `select(entities)` | (DataFrame, dict) | Articles matching the details, best first (topic by meaning when a search engine is given, else keywords) |
| `time_range(timeframe)` | (start, end, label) | Dates for a timeframe, counted back from `reference_date` |
| `set_articles(articles, reference_date=None)` | self | Load or replace the article collection |

Actions: **search** (count + top 5), **summarize** (summary of the 5 best matches), **analyze** (average tone, % positive/neutral/negative, by month or week, most positive/negative article), **compare** (2–4 categories, names, time periods or tones side by side; all categories if none named), **explain** (articles mentioning a name, main category, tone, knowledge-graph neighbours and relations, connection between two names), **help**.

`ConversationContext(max_turns=10)`: `add_turn(query, intent, entities, results)`, `reset()`, `history`, `last_entities`, `last_intent`.

## `src.conversation.response_generator.ResponseGenerator`

| Method | Returns | Description |
|---|---|---|
| `generate_response(results, intent, entities)` | str | One template per action; says when nothing was found and suggests what to change |
| `help_message()` | str | Example questions |

`describe(entities, results=None)`: "positive Tech articles mentioning Apple this week (…)".

## `src.analysis.topic_modeler.TopicModeler`

| Method | Returns | Description |
|---|---|---|
| `TopicModeler(n_topics=10, method="lda")` | – | `"lda"` (CountVectorizer word counts) or `"nmf"` (TF-IDF). News filler words (`TOPIC_EXTRA_STOPWORDS`) are removed |
| `fit_transform(processed_texts)` | ndarray | Fits the model; returns one row per article, one column per topic. Sets automatic `topic_labels` |
| `get_topic_words(topic_id, n_words=10)` / `all_topic_words(n_words=10)` | list | Top words, most important first |
| `get_topic_names()` / `set_topic_names(names)` / `suggest_topic_names()` | dict | Short human names ("Politics: labour, election"); `set_topic_names` overrides any of them |
| `topics_table(n_words=10)` | DataFrame | Per topic: name, top words, articles it leads, share |
| `get_article_topics(processed_text)` | dict | Topic mix of one article (shares adding to 1), largest first |
| `coherence(processed_texts)` | float | c_v coherence of the fitted topics |
| `find_optimal_topics(processed_texts, topic_range=range(5, 16))` | dict | `{"best_n_topics", "scores"}` by c_v coherence (uses `evaluation.topic_coherence`); also `coherence_scores` |
| `track_topic_trends(df, date_col="date", freq="W", min_articles=1, named=True)` | DataFrame | Average topic share per week/month (rows = period start); `df` must be the fitted articles in order. Article counts in `.attrs["n_articles"]` |
| `cluster_articles(use_kmeans=False)` | array | Each article's strongest topic, or KMeans clusters on topic shares |
| `compare_clusters(categories, clusters=None)` | dict | `crosstab`, `purity`, `adjusted_rand`, `nmi` against known categories |
| `visualize_topics(output_html=None, n_words=8)` | str | Interactive plotly bar chart per topic saved to `data/results/topic_model_<method>.html` (small file; plotly loaded from the internet) |

`fix_mojibake(text)` / `looks_broken(source, translation)` (translator module): repair "LÃ³pez"-style accents; spot a runaway translation (much longer than its source, or a 4-word phrase repeated 4+ times). `CrossLingualAnalyzer.tidy_name(name)`: drops names with digits, 6+ words or a word repeated 3+ times; "CONGRESS" → "Congress".

`suggest_topic_name(words)` (same module): "Theme: word, word" from `THEME_WORDS`, or the first three words.

## `src.multilingual.language_detector.LanguageDetector`

| Method | Returns | Description |
|---|---|---|
| `LanguageDetector(min_confidence=0.80, min_chars=50)` | – | langdetect with `DetectorFactory.seed = 0` |
| `detect_language(text)` | dict | `language`, `confidence`, `reliable` (False if shorter than `min_chars` or below `min_confidence`); empty or no letters → `"unknown"` |
| `detect_batch(texts)` | list | Same for many texts; a failure gives `"unknown"` |
| `detection_report(texts, true_languages)` | dict | `accuracy`, `reliable_share`, `accuracy_reliable`, `per_language` table, `details` |

## `src.multilingual.translator.Translator`

| Method | Returns | Description |
|---|---|---|
| `Translator(target_language="en", max_chars=2500, embedder=None, device=None)` | – | Helsinki-NLP MarianMT; models load on first use and are cached; `device` "cpu"/"cuda" |
| `Translator.model_name(source_language, target_language)` | str | Hugging Face name of the MarianMT model for a language pair (`settings.TRANSLATION_MODEL_PATTERN`) |
| `translate_text(text, source_language, target_language=None)` | dict | `translation`, `source_language`, `target_language`, `model`, `chunks`, `truncated`. Same language → returned unchanged; no direct model → through English |
| `translate_batch(texts, source_language, target_language=None)` | list | Many articles; all their chunks share GPU batches |
| `split_into_chunks(text, tokenizer=None, max_tokens=200)` | list | Whole sentences grouped up to `max_tokens` (very long sentences split by words) |
| `prepare(text)` | str | Repair garbled accents (`fix_mojibake`), clean spacing, cut to `max_chars` at the last full sentence |
| `repaired_chunks` | int | Chunks re-translated sentence by sentence because the first translation ran away (`looks_broken`) |
| `assess_translation_quality(original, translated, source_language, use_embeddings=True)` | dict | Back-translation, `bleu`, `chrf`, `back_similarity`, `cross_similarity` |
| `assess_quality_batch(originals, translations, source_language)` | DataFrame | Same for many articles |
| `quality_report(scores)` | DataFrame | Average scores per language |
| `_get_pipeline(src, tgt)` | (tokenizer, model) | Loads one MarianMT model (`AutoModelForSeq2SeqLM`); ValueError if Helsinki-NLP has none |

## `src.multilingual.cross_lingual_analyzer.CrossLingualAnalyzer`

| Method | Returns | Description |
|---|---|---|
| `CrossLingualAnalyzer(detector=None, translator=None, sentiment=None, entity_mapper=None, topics=None)` | – | All optional; missing tools are created when needed |
| `analyze_cross_lingual(df, language_col="language", text_col="text", english_col="text_en", n_entities=5, n_topic_words=3, n_topics=8)` | dict | `summary` (per language: articles, avg_tone, positive, negative, top_entities, top_topics), `topic_shares` (language × topic), `entities`. Measured on the English versions; missing ones are translated |
| `english_texts(df, ...)` | Series | English version of every article |
| `build_reference(english_texts)` | Counter | English articles mentioning each name |
| `extract_cultural_context(text, source_language, translation=None, min_english_mentions=2, explain=False)` | dict | `places`, `groups`, `organizations`, `people`, `needs_context` (names English news rarely mentions), `explanations` (Wikipedia, checked for relevance) |
| `compare_story_coverage(df, query=None, anchor_language="en", language_col="language", text_col="text", title_col="title", date_col="date", english_col="text_en", min_similarity=0.6, query_min_similarity=0.35, max_days=3, min_languages=2, n_stories=5)` | dict | The same story in different languages. Matches on the original headline + start of the article with `paraphrase-multilingual-MiniLM-L12-v2`. With `query`: the closest article in each language. Without: for each anchor-language article, the closest article in each other language within `max_days`. Returns `stories` (each: `story`, `coverage` table per language with English headline, source, date, similarity, tone, names; `shared_names`; `only_in`; `tone_range`) and `table` (one row per story) |
