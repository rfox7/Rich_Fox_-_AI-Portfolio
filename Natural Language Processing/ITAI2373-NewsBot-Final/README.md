# 🤖 NewsBot Intelligence System 2.0

**ITAI 2373 – Natural Language Processing | Final Project**
**Team:** Sergio Sanchez & Richard Fox
**Houston City College – December 2026**

> 🚧 Work in progress. Sections marked TODO are filled in as each module is finished.

📋 **Project plan and task tracker:** [NewsBot 2.0 Final Project Plan (Google Sheets)](https://docs.google.com/spreadsheets/d/1AZ5PbhTM08ntbsAhaXIsWXACejFWmXwYVjbdur8iHg0/edit?pli=1&gid=1584373405#gid=1584373405)

NewsBot 2.0 builds on our [midterm NewsBot](../../ITAI2373-NewsBot-Midterm) (95.1% category accuracy on BBC News). It adds topic discovery, summaries, search by meaning, multiple languages, and a chat-style interface where you can ask questions in plain English.

---

## What It Does

| Module | What it does | Status |
|---|---|---|
| **A. Content analysis** | Category with confidence and explanation, tone over time, people/companies/places and how they connect, topics | Classification ✅ (ensemble + multi-label added), sentiment ✅, NER ✅, topics TODO |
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

## Notebooks

| Notebook | What it covers | Run it |
|---|---|---|
| [01_Data_Exploration.ipynb](notebooks/01_Data_Exploration.ipynb) | Data Exploration | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/01_Data_Exploration.ipynb) |
| [02_Advanced_Classification.ipynb](notebooks/02_Advanced_Classification.ipynb) | Advanced Classification | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/02_Advanced_Classification.ipynb) |
| [03_Topic_Modeling.ipynb](notebooks/03_Topic_Modeling.ipynb) | Topic Modeling | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/03_Topic_Modeling.ipynb) |
| [04_Language_Models.ipynb](notebooks/04_Language_Models.ipynb) | Language Models | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/04_Language_Models.ipynb) |
| [05_Multilingual_Analysis.ipynb](notebooks/05_Multilingual_Analysis.ipynb) | Multilingual Analysis | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/05_Multilingual_Analysis.ipynb) |
| [06_Conversational_Interface.ipynb](notebooks/06_Conversational_Interface.ipynb) | Conversational Interface | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/06_Conversational_Interface.ipynb) |
| [07_System_Integration.ipynb](notebooks/07_System_Integration.ipynb) | System Integration | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/07_System_Integration.ipynb) |

In Colab, run the first cell: it clones this repo, installs everything, and asks you to pick `BBC News Train.csv` from your computer. The CC-News articles download from Hugging Face automatically the first time a notebook loads them.

---

## How to Run

**Google Colab**
1. Click an **Open in Colab** badge in the Notebooks table above.
2. Run the first cell. It clones the repo, installs everything, and asks for `BBC News Train.csv` (download it from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data) first).
3. **Runtime → Run all.**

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

NewsBot uses two datasets, each for what it does best:

| | BBC News | Multilingual CC-News |
|---|---|---|
| Source | [Kaggle: BBC News Classification](https://www.kaggle.com/competitions/learn-ai-bbc/data) | [Hugging Face: intfloat/multilingual_cc_news](https://huggingface.co/datasets/intfloat/multilingual_cc_news) |
| Size used | 1,440 articles (after removing 50 duplicates) | 7,942 articles: English 1,968, Spanish 2,000, German 1,976, Italian 1,998 |
| Languages | English | English, Spanish, German, Italian |
| Labels | 5 categories: Sport 342, Business 335, Politics 266, Entertainment 263, Tech 234 | None (topic modeling finds the themes) |
| Dates | None | Every article, June 2015 – March 2017 |
| Text | All lowercase | Normal capitalization |
| Used for | **Classification** | **Topics and sentiment over time, names and relationships (NER), multilingual comparison** |
| Getting it | Download the CSV from Kaggle into `data/raw/`. Not in this repo (Kaggle rules) | Downloads automatically with `load_ccnews_dataset()` and is saved to `data/processed/` |

**Why a second dataset:** BBC has no dates, is all lowercase and is English only. That blocks tracking topics or sentiment over time, finding names well, and comparing languages.

**How the CC-News sample is picked** (`load_ccnews_dataset()` in `src/data_processing/data_validator.py`):
1. It scans the dates of each language's full data. The source files are grouped by date, so a plain random sample landed on different months for each language, and some articles had impossible dates such as 1945 or 2053.
2. It keeps only the months that **all four languages share**, which also removes the bad dates. That gives **16 months between June 2015 and March 2017**.
3. It takes the **same number of articles from each month** (125 per language per month), so comparisons over time line up across languages.

**Notes on the data**
- A few months came up slightly short (German in September 2015 and January 2016, Italian in January 2016, English in March 2017), so three languages total a little under 2,000. Compare months using averages or percentages, not raw counts.
- The months aren't all back to back. The longest unbroken stretch is **January 2016 to January 2017**, which is the best range for trend charts.
- French was planned but dropped: Hugging Face has no parquet copy of French CC-News. Italian replaced it.
- CC-News leans toward sports, finance and general news, which reflects the sites it collected, not real-world news balance.

---

## Key Results

| Area | Result |
|---|---|
| Classification | **Soft-voting ensemble** (new): 95.1% test accuracy, **97.1% cross-validation** (± 0.6). Midterm best, linear SVM: 95.1% test, 96.6% cross-validation (± 0.8). LR 93.8%, NB 93.1% test |
| Multi-label | At a 0.3 cutoff, 7 of 288 test articles get two categories (e.g. a game-tax story → Business + Politics) |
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

**Data**
- The CC-News sample covers only 16 months (2015–2017), so trends show month-to-month changes, not long-term shifts.
- BBC is the only labelled dataset, so the classifier is trained on English BBC news only.

TODO: model and system limitations, future improvements.

---

## Tools and Acknowledgments

- Midterm NewsBot (Sanchez & Fox, October 2026) and the ITAI 2373 starter materials
- Datasets: BBC News Classification (Kaggle); Multilingual CC-News (intfloat/multilingual_cc_news on Hugging Face, built from Common Crawl news)
- AI assistants (Claude) were used, as the course allows, to set up the project structure, move midterm code into modules, and help debug. All results come from running the code.
