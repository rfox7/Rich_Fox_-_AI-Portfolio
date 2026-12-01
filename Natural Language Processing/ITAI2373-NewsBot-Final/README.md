# 🤖 NewsBot Intelligence System 2.0

**ITAI 2373 – Natural Language Processing | Final Project**
**Team:** Sergio Sanchez & Richard Fox
**Houston City College – December 2026**

> 🚧 Work in progress. Sections marked TODO are filled in as each module is finished.

NewsBot 2.0 builds on our [midterm NewsBot](../../ITAI2373-NewsBot-Midterm) (95.1% category accuracy on BBC News). It adds topic discovery, summaries, search by meaning, multiple languages, and a chat-style interface where you can ask questions in plain English.

---

## What It Does

| Module | What it does | Status |
|---|---|---|
| **A. Content analysis** | Category with confidence and explanation, tone over time, people/companies/places and how they connect, topics | Classification ✅ (from midterm), sentiment ✅, NER ✅, topics TODO |
| **B. Language understanding** | Article summaries, search by meaning, added context and insights | TODO |
| **C. Multilingual** | Detect language, translate, compare coverage across languages | TODO |
| **D. Conversation** | Ask questions like "Show me positive tech news from this week" | TODO |

---

## Project Structure

```
ITAI2373-NewsBot-Final/
├── config/            settings.py (all settings), api_keys_template.txt
├── src/
│   ├── newsbot_system.py      NewsBot2System - connects every module
│   ├── data_processing/       cleaning, TF-IDF features, data checks
│   ├── analysis/              classifier, sentiment, NER, topic modeling
│   ├── language_models/       summaries, embeddings/search, content enhancement
│   ├── multilingual/          language detection, translation, cross-language analysis
│   ├── conversation/          intents, query handling, responses
│   └── utils/                 logging, charts, evaluation, export
├── notebooks/         01–07, one per part of the system
├── tests/             pytest unit and integration tests
├── data/              raw / processed / models / results
├── docs/              technical docs, user guide, API reference, deployment
└── reports/           executive summary, technical report, slides (PDF)
```

---

## How to Run

**Google Colab**
1. Open any notebook in `notebooks/` in Colab.
2. In the first cell, set `REPO_URL` to this repository. The cell clones the repo and installs everything.
3. Upload `BBC News Train.csv` (from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data)) to `data/raw/`.
4. **Runtime → Run all.**

**Locally**
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
pytest                      # run the tests
jupyter notebook notebooks/
```

**Quick example**
```python
from src.data_processing.data_validator import load_bbc_dataset, DataValidator
from src.newsbot_system import NewsBot2System

df, _ = DataValidator().remove_duplicates(load_bbc_dataset())
bot = NewsBot2System()
bot.train_classifier(df)
bot.analyze_article("Bank raises rates", "The central bank raised interest rates today...")
```

---

## Datasets

- **BBC News Classification** ([Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data)) - 1,440 articles after removing duplicates, 5 categories. Used for classification. Not included in the repo (Kaggle rules).
- **TODO: second dataset** with dates, normal capitalization and several languages (for trends, NER and multilingual).

---

## Key Results

| Area | Result |
|---|---|
| Classification | Linear SVM **95.1%** test accuracy (LR 93.8%, NB 93.1%) |
| Topic modeling | TODO |
| Summarization | TODO (ROUGE) |
| Multilingual | TODO |
| Conversation | TODO (intent accuracy) |

---

## Team Contributions

Full details: [docs/individual_contributions.md](docs/individual_contributions.md)

### Richard Fox
- Restructured the midterm notebook into the `src/` package, config, tests and notebooks
- TODO

### Sergio Sanchez
- TODO

---

## Limitations and Future Work

TODO

---

## Tools and Acknowledgments

- Midterm NewsBot (Sanchez & Fox, October 2026) and the ITAI 2373 starter materials
- Dataset: BBC News Classification, Kaggle
- AI assistants (Claude) were used, as the course allows, to set up the project structure, move midterm code into modules, and help debug. All results come from running the code.
