# Individual Contributions

> Required by the project instructions: "Each person's contribution must be clearly documented."
> Source: our project plan and task tracker ([NewsBot 2.0 Final Project Plan](https://docs.google.com/spreadsheets/d/1AZ5PbhTM08ntbsAhaXIsWXACejFWmXwYVjbdur8iHg0/edit?gid=1584373405#gid=1584373405)), filtered by the *Completed by* column. It lists 60 tasks: **25 by Rich, 21 by Sergio and 14 together**.

## Richard Fox – 25 tasks

| Phase | Finished tasks | Where |
|---|---|---|
| Setup | Set up the project folder structure and moved the midterm code into `src/` · pushed the project to the GitHub portfolio repo · set the repo address in the first cell of every notebook | `src/`, `config/`, `tests/`, notebooks |
| Classification | Upgraded the classifier (soft-voting ensemble, multi-label output) · finished notebook 02 with results, charts and analysis | `src/analysis/classifier.py`, notebook 02 |
| Sentiment | Sentiment over time · emotion analysis · unusual-week (anomaly) detection | `src/analysis/sentiment_analyzer.py`, notebook 02 |
| Entities | Relationship extraction between entities · knowledge graph and entity connections | `src/analysis/ner_extractor.py`, notebook 02 |
| Language models | Extractive summaries · BART summaries, multi-article summaries and headlines · ROUGE scores · semantic search and similar articles · query expansion · content enhancement and collection insights · finished notebook 04 | `src/language_models/`, `src/utils/evaluation.py`, notebook 04 |
| Conversation | Intent classifier, example questions and accuracy score · pulling category, tone, time period and names out of questions · query processor with conversation memory and follow-ups · two-part questions · reply templates · finished notebook 06 with an example conversation | `src/conversation/`, notebook 06 |
| Bonus | Web app with the new features (Analyze, Chat, Explore and About tabs), run on your own computer or in Colab | `app/`, `run_app.bat`, notebook 08 |
| Submission | Uploaded all files and the repo link to Canvas | Canvas |

## Sergio Sanchez – 21 tasks

| Phase | Finished tasks | Where |
|---|---|---|
| Data | Chose the second dataset (dated, multilingual CC-News) · wrote its loader · finished notebook 01 with its analysis | `src/data_processing/data_validator.py`, notebook 01 |
| Topic modeling | LDA/NMF topic model with top words and topic names · picking the number of topics by coherence · topics over time · grouping articles by topic (clustering) · interactive topic chart · finished notebook 03 and switched on the skipped topic tests | `src/analysis/topic_modeler.py`, `tests/test_topic_modeling.py`, notebook 03 |
| Multilingual | Language detection with confidence scores · translation (MarianMT) · translation quality check (back-translation) · comparing coverage across languages · cultural and regional context · finished notebook 05 | `src/multilingual/`, notebook 05 |
| Integration | Connected every finished module in `NewsBot2System` · batch analysis, insights report and export · finished notebook 07 and ran all notebooks in a fresh Colab · recorded speed and performance numbers (CPU vs GPU) | `src/newsbot_system.py`, `src/utils/export.py`, `src/utils/benchmark.py`, notebook 07 |
| Presentation | Slides with speaker notes, each member's part marked | `FP_Presentation_…_SanchezFox_ITAI2373` |
| Submission | Uploaded all files and the repo link to Canvas | Canvas |

## Together – 14 tasks

| Task | Where |
|---|---|
| Got the project running in Colab and on our own machines; ran the tests | `tests/` |
| Charts: sentiment timeline, topic trends, knowledge graph | `src/utils/visualization.py`, notebooks 02–03 |
| Unit tests for every new module (147 tests, none skipped) | `tests/` |
| Final README: results, how to run, contributions | `README.md` |
| Technical documentation and API reference (PDF) | `docs/technical_documentation.md`, `docs/api_reference.md`, `reports/FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf` |
| User guide, tutorials and FAQ | `docs/user_guide.md`, `docs/deployment_guide.md` |
| Executive summary: value, ROI, use cases, comparison with existing tools (PDF) | `reports/FP_ExecutiveSummary_RichFox_SanchezFox_ITAI2373.pdf` |
| Filled in this contributions file and the README contributions section | `docs/individual_contributions.md`, `README.md` |
| Short demo videos of key features | `docs/user_guide.md` |
| Live demo script and backup demo recording | notebook 07 |
| Rehearsed the 15-minute presentation | – |
| Reflective journal | `FP_ReflectiveJournal_…_SanchezFox_ITAI2373.pdf` |
| Final check: repo public, all notebooks run in a fresh Colab | – |
| Named every file to the Canvas convention | – |

We also reviewed each other's work: each notebook was run in Colab and its results checked before its analysis was kept. Both of us built the October 2026 midterm NewsBot that this project grows out of.

## AI assistance

As the course allows, we used Claude (Anthropic) as a coding assistant. It helped draft and debug code and tests, and edited the notebook write-ups and documentation. We planned and split the work, chose the datasets, methods and evaluation, ran every notebook and checked every result ourselves.
