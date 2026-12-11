# 🤖 NewsBot Intelligence System 2.0

**ITAI 2373 – Natural Language Processing | Final Project**
**Team:** Sergio Sanchez & Richard Fox
**Houston City College – December 2026**

📋 **Project plan and task tracker:** [NewsBot 2.0 Final Project Plan (Google Sheets)](https://docs.google.com/spreadsheets/d/1AZ5PbhTM08ntbsAhaXIsWXACejFWmXwYVjbdur8iHg0/edit?pli=1&gid=1584373405#gid=1584373405)

NewsBot 2.0 builds on our [midterm NewsBot](../../ITAI2373-NewsBot-Midterm) (95.1% category accuracy on BBC News). It adds topic discovery, summaries, search by meaning, multiple languages, and a chat-style interface where you can ask questions in plain English.

---

## What It Does

| Module | What it does | Status |
|---|---|---|
| **A. Content analysis** | Category with confidence and explanation, tone and emotions over time, unusual news weeks, people/companies/places and how they connect, topics | Classification ✅ (ensemble, multi-label, batch), sentiment over time ✅, emotions ✅, unusual weeks ✅, relationships + knowledge graph ✅, topics ✅ (LDA + NMF, best topic count by coherence, clusters vs categories, topics over time, interactive charts) |
| **B. Language understanding** | Article summaries, search by meaning, added context and insights | Summaries ✅ (extractive + BART, 3 lengths, headlines, multi-article), ROUGE on 2 reference sets ✅, semantic search ✅, query expansion ✅, article enhancement + insights ✅ |
| **C. Multilingual** | Detect language, translate, compare coverage across languages | Language detection ✅ (with confidence and a reliable flag), translation ✅ (MarianMT, long articles in chunks), back-translation quality scores ✅, cross-language comparison ✅, cultural context ✅, the same story in different languages ✅ (`compare_story_coverage`: matched across languages with multilingual embeddings, then tone and names compared) |
| **D. Conversation** | Ask questions like "Show me positive tech news from this week" | Intent classifier ✅ (6 intents), question details ✅ (category, tone, time period, names, topic), follow-ups ✅, two-part questions ✅, reply templates ✅ |
| **Integration** | One system for everything: analyze one article or a batch, report on a collection, chat, export | `NewsBot2System` ✅ (every module wired in; articles in other languages translated first), batch analysis ✅ (progress bar, failures isolated), insights report ✅ (JSON + Markdown + CSV + charts), timing ✅ (GPU vs CPU), **local web app ✅** (Gradio: analyze, chat, about; save/load so it starts in seconds) |

---

## Project Structure

```
ITAI2373-NewsBot-Final/
├── README.md          this page
├── requirements.txt   Python packages
├── run_app.bat        Windows: double-click to start the web app
├── config/            settings.py (all settings), api_keys_template.txt
├── src/
│   ├── newsbot_system.py      NewsBot2System - connects every module (analyze, batch, report, chat, save/load)
│   ├── data_processing/       data checks and loaders, text cleaning, TF-IDF features
│   ├── analysis/              classifier, sentiment and emotions, names and knowledge graph, topic modeling
│   ├── language_models/       summaries, embeddings/search/story groups, content enhancement and coverage gaps
│   ├── multilingual/          language detection, translation, cross-language analysis
│   ├── conversation/          intents (with example questions), query handling, responses
│   └── utils/                 logging, charts, evaluation scores, export, speed benchmark
├── app/               local web app: build_data.py (builds its data once), web.py (Gradio page)
├── notebooks/         01–07, one per part of the system; 08 starts the web app in Colab
├── tests/             pytest unit and integration tests (147, none skipped)
├── data/              raw / processed / models (local only, not in GitHub) and results/ (charts, CSVs)
├── docs/              technical docs, API reference, user guide, deployment, contributions,
│   │                  presentation and reflective journal (Markdown)
│   ├── images/        charts and app screenshots used by docs/presentation.md
│   └── videos/        three short demo videos of the web app (linked from the user guide)
├── reports/           final files: technical doc, executive summary, slides, reflective journal
│                      (FP_…_ITAI2373 names) and the scripts that build the PDFs
└── Submission/        local folder with each person's Canvas copies (not part of the project code)
```

---

## Notebooks

| Notebook | What it covers | Run it |
|---|---|---|
| [01_Data_Exploration.ipynb](notebooks/01_Data_Exploration.ipynb) | Data Exploration | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/01_Data_Exploration.ipynb) |
| [02_Advanced_Classification.ipynb](notebooks/02_Advanced_Classification.ipynb) | Classification (ensemble, multi-label, labelling CC-News), sentiment over time, unusual weeks, emotions, entity relationships and knowledge graph. Use a **GPU runtime** (emotion model) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/02_Advanced_Classification.ipynb) |
| [03_Topic_Modeling.ipynb](notebooks/03_Topic_Modeling.ipynb) | Topic Modeling | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/03_Topic_Modeling.ipynb) |
| [04_Language_Models.ipynb](notebooks/04_Language_Models.ipynb) | Language Models | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/04_Language_Models.ipynb) |
| [05_Multilingual_Analysis.ipynb](notebooks/05_Multilingual_Analysis.ipynb) | Multilingual Analysis | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/05_Multilingual_Analysis.ipynb) |
| [06_Conversational_Interface.ipynb](notebooks/06_Conversational_Interface.ipynb) | Conversational Interface | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/06_Conversational_Interface.ipynb) |
| [07_System_Integration.ipynb](notebooks/07_System_Integration.ipynb) | System Integration | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/07_System_Integration.ipynb) |
| [08_Web_App.ipynb](notebooks/08_Web_App.ipynb) | Bonus: starts the web app inside Colab (private to you, no public link) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/notebooks/08_Web_App.ipynb) |

In Colab, run the first cell: it clones this repo, installs everything, and asks you to pick `BBC News Train.csv` from your computer. The CC-News articles download from Hugging Face automatically the first time a notebook loads them.

---

## Documentation

| Document | For |
|---|---|
| [Executive summary](reports/executive_summary.md) ([PDF](reports/FP_ExecutiveSummary_RichFox_SanchezFox_ITAI2373.pdf)) | Managers: the problem, use cases, estimated time and cost savings, comparison with existing tools |
| [User guide](docs/user_guide.md) ([demo videos](docs/user_guide.md#demo-videos)) | Anyone: how to open and use NewsBot, what each result means, example questions, FAQ, three short videos of the web app |
| [Technical documentation](docs/technical_documentation.md) ([PDF](reports/FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf)) | Architecture, design choices, installation, settings, evaluation results, limitations |
| [API reference](docs/api_reference.md) | Every class, method and function |
| [Deployment guide](docs/deployment_guide.md) | Installing and running: Colab, your own computer, the web app |
| [Individual contributions](docs/individual_contributions.md) | Who did what, and what the AI helped with |
| [Presentation](docs/presentation.md) ([slides](reports/FP_Presentation_RichFox_SanchezFox_ITAI2373.pptx)) | The 18-slide final presentation with speaker notes and app screenshots |
| [Reflective journal](docs/reflective_journal.md) ([PDF](reports/FP_ReflectiveJournal_RichFox_SanchezFox_ITAI2373.pdf)) | What each of us worked on, the challenges, what we learned and would do differently |

---

## How to Run

**Google Colab**
1. Click an **Open in Colab** badge in the Notebooks table above.
2. Run the first cell. It clones the repo, installs everything, and asks for `BBC News Train.csv` (download it from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data) first).
3. **Runtime → Run all.** Notebooks 02 and 04–08 need a **T4 GPU** runtime (08 also works on a CPU, just slower) (01 and 03 run on a CPU). Notebook 04 also asks for the [BBC News Summary zip](https://www.kaggle.com/datasets/pariza/bbc-news-summary).

**Locally**
```bash
pip install -r requirements.txt
python -m spacy download en_core_web_sm
pytest                      # run the tests
jupyter notebook notebooks/
```

**Web app** - two ways to run it:

*In Colab:* open [notebook 08](notebooks/08_Web_App.ipynb) and choose **Run all**. The app appears inside the notebook, visible only to you (no public link). It takes ~15–20 min the first time, or a few minutes if you upload a build you saved.

*On your computer (no GPU needed):*
```bash
python -m app.build_data    # once: trains and prepares 2,000 news articles (~15-25 min)
python -m app.web           # opens http://127.0.0.1:7860
```
On Windows, double-click `run_app.bat`. The app has four tabs:
- **Analyze:** paste an article in English, Spanish, German or Italian and get language, translation, category, tone, emotion, topics, summary, highlighted names, who-did-what, similar articles and insights.
- **Chat:** ask about the news collection, e.g. "Show me positive tech news from this week" or "Who is connected to Angela Merkel?".
- **Explore:** group the news into similar stories, and find gaps in a topic's coverage (websites, languages or months without it, one-sided tone).
- **About:** what's loaded and how fast each part is.

Everything but the optional AI summary and translation answers in under a second on a laptop. Setup and speeds: [deployment guide, section 7](docs/deployment_guide.md#7-web-app-bonus).

**Quick example**
```python
from src.data_processing.data_validator import load_bbc_dataset, DataValidator
from src.newsbot_system import NewsBot2System

df, _ = DataValidator().remove_duplicates(load_bbc_dataset())
bot = NewsBot2System()                    # every module; big models load on first use
bot.train_classifier(df)                  # categories + topics
bot.index_articles(news_df)               # search, knowledge graph, conversation
bot.analyze_article("Bank raises rates", "The central bank raised interest rates today...")
records = bot.batch_analysis(news_df.head(100))
report = bot.generate_insights_report(news_df, records)   # JSON + Markdown in data/results/
bot.process_query("Show me positive tech news from this week")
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

**Reference summaries (notebook 04 only).** ROUGE needs "correct" summaries to compare against, and neither main dataset has any, so notebook 04 uses two more sets. Each one favors a different method, so using both gives a fair picture:

| | BBC News Summary | CNN/DailyMail (test split) |
|---|---|---|
| Source | [Kaggle: pariza/bbc-news-summary](https://www.kaggle.com/datasets/pariza/bbc-news-summary) | [Hugging Face: abisee/cnn_dailymail](https://huggingface.co/datasets/abisee/cnn_dailymail) (3.0.0) |
| Size used | 2,225 articles (200 scored, 40 per category); all of them for search and enhancement | 200 random test articles of 800 words or fewer |
| Reference summaries | **Extractive**: sentences copied from the article | **Written by people**: the bullet-point highlights |
| Favors | Our extractive method | BART, which was fine-tuned on this dataset's training split |
| Getting it | Download the zip from Kaggle; notebook 04 asks for it (or save it as `data/raw/bbc-news-summary.zip`) | Downloads automatically with `load_cnn_dailymail()` |

BBC News Summary is the same 2004–2005 BBC collection as our classification data, but with real headlines and normal capitalization, so notebook 04 also uses it as the search corpus.

---

## Key Results

| Area | Result |
|---|---|
| Classification | **Soft-voting ensemble** (new): 95.1% test accuracy, **97.1% cross-validation** (± 0.6). Midterm best, linear SVM: 95.1% test, 96.6% cross-validation (± 0.8). LR 93.8%, NB 93.1% test |
| Multi-label | At a 0.3 cutoff, 7 of 288 test articles get two categories (e.g. a game-tax story → Business + Politics) |
| Classifier on new news | On 2,000 English CC-News articles, average confidence drops from **83.8% (BBC) to 53.8%** and **77.7%** get flagged for review. Many CC-News stories (lifestyle, crime, local news) don't fit BBC's 5 categories, and the review flag catches them |
| Sentiment over time | English CC-News leans slightly positive (average **+0.10**; 62.6% positive, 21.1% negative). **Politics is the only negative category** (−0.025); Tech and Sport are the most positive (+0.19). Lowest months: Feb 2016 and Dec 2016 – Jan 2017 |
| Unusual weeks | 4 of 62 weeks flagged (\|z\| ≥ 2). **Two match real events:** the week of the New York / New Jersey bombings and the Uri attack in Kashmir (Sept 2016), and the Ankara car bombing (Feb 2016). One looks like chance; one (Mar 2017) is a data side effect (one website, one week) |
| Emotions | Half of news text is **neutral (50.9%)**; joy is the most common emotion (11.2%). **Politics has the most anger, disgust, fear and sadness** and the least joy; Entertainment and Sport have the most joy; Tech is the most neutral (64.6%) |
| Entities and knowledge graph | From 2,000 English CC-News articles: **5,597 entities**, 21,501 links and **3,210 relationships** in 1,130 articles. Most mentioned: United States (374 articles), Donald Trump (181), India (170), United Kingdom (113), Hillary Clinton (87). Job titles give the most reliable relationships ("president of" 75, "minister of" 55, "director of" 38), e.g. James Comey → director of → FBI. Donald Trump and Hillary Clinton are directly linked in 48 articles (win, beat, lead) |
| Topic modeling (BBC, 1,440 articles) | **NMF with 5 topics rediscovers BBC's 5 categories** without being told them: Economy & business, Politics, Film & TV, Sport, Technology. Clusters match the real categories with **91% purity** (adjusted Rand 0.79). LDA is weaker (87%, 0.71; it puts 61 Tech articles with Business). Coherence (c_v) is best at 15 topics for NMF (0.82, finer stories such as tennis, a Greek doping case, Yukos) and 5 for LDA (0.71). **Topics over time (CC-News, 12 topics, 21 months):** peaks line up with real events: the Pope in June/October 2015 (encyclical, synod), Trump in Aug/Nov 2016 and Jan 2017 (campaign, election, inauguration), Sport in Aug 2016 (Rio Olympics), Cars in Sept 2015 (Volkswagen emissions scandal). The biggest "rise" (Cars, 54% of March 2017) is one website's press releases, not news |
| Summarization (ROUGE-1 / 2 / L, 200 articles each) | **Each method wins on its home ground.** BBC News Summary (copied-sentence references): **extractive 0.49 / 0.38 / 0.36**, Lead-3 0.44 / 0.36 / 0.35, BART 0.34 / 0.25 / 0.26. CNN/DailyMail (human-written): **BART 0.45 / 0.22 / 0.32**, Lead-3 0.40 / 0.18 / 0.25, extractive 0.31 / 0.11 / 0.19. BART's CNN/DM scores match the published ones (44.2 / 21.3 for R-1 / R-2). BART takes ~1 s per article on a T4 GPU |
| Semantic search | 2,225 BBC articles encoded in 19 s. "Athletes failing drug tests" and "video game consoles" find 5/5 relevant stories; "people losing their jobs" finds job-loss stories that keyword search misses (keyword search returns a tennis match and phone recycling). All 5 articles most like an iPod story are about Apple or portable music |
| Query expansion | Related words come from the articles' own vocabulary (film → movie, cinema, screenplay; election → voting, voters, ballot). After fixing the first version (duplicate words, wrong-sense WordNet synonyms), expansion never lowered results and helped a little (e.g. internet keyword search: share of top 10 in the right category 0.8 → 0.9). The gains are small because semantic search already understands related words |
| Article enhancement and insights | Related articles, tone vs. category (e.g. an iPod launch story is more positive than 94% of Tech articles) and correct Wikipedia background (Liam Fox, Michael Howard). Insights on English CC-News found the same low month as notebook 02 (January 2017) |
| Multilingual | **Language detection: 99.9% correct on 7,979 whole articles** (the 6 "misses" are articles in other languages filed under the wrong feed, e.g. Somali in the English feed); **92.2% on headlines alone**, where only 64% are flagged reliable, and the reliable ones are 97.8% correct. **Translation (MarianMT, back-translation on 30 articles per language): BLEU Spanish 58.0, Italian 55.6, German 45.4; meaning kept 0.96–0.97** (up from BLEU 24.6–39.8 in the first run, before the loop, dropped-text and accent fixes). **Spanish-language news is the most negative** (a third of articles) and has the most politics and crime; Italian is the most about sport (32%); each language mostly covers its own country. **Same story across languages:** matching on the original text found 8 real shared stories in 28 s (Carrie Fisher's death, the failed coup in Turkey, Pope Francis's encyclical…); the same event can be told very differently (the English Carrie Fisher piece is a tribute, the German one a death report, tone −0.01 vs −0.47) |
| Conversation | **Intent accuracy 89.6%** (43 of 48) on test questions the model never saw (TF-IDF + Logistic Regression on 120 example questions; 87.5% from the model alone, the rest from keyword rules when it's unsure). Compare and explain 100%, analyze weakest (75%). Cross-validation on the training questions is only 55%, so the score depends a lot on how questions are worded. In an 11-question example conversation, follow-ups ("What about last month?", "Only the negative ones") and a two-part question ("Summarize tech news and compare it with business") were understood correctly. Weakest link: the predicted CC-News categories (a Delhi police raid filed under Tech) |
| System integration and timing | **Every module in one `NewsBot2System`**; all 14 sections filled for English and Spanish articles (Spanish translated first). **100-article batch (75 en + 25 es): 123 s, 0 failures**, languages detected correctly. Insights report saved as JSON + Markdown + CSV. **T4 GPU vs CPU on 100 articles:** BART 106 s vs ~45 min (25×), MarianMT 59 s vs ~19 min (20×), search encoding 0.5 s vs 7.8 s; classification (0.8 s) and spaCy (6.5 s) are CPU-only and fast |

---

## Team Contributions

From our [project plan](https://docs.google.com/spreadsheets/d/1AZ5PbhTM08ntbsAhaXIsWXACejFWmXwYVjbdur8iHg0/edit?gid=1584373405#gid=1584373405): 60 tasks: **25 by Rich, 21 by Sergio and 14 together**. The full task list is in [docs/individual_contributions.md](docs/individual_contributions.md).

### Richard Fox
- **Setup:** project structure from the midterm code, GitHub repo, repo address in every notebook
- **Classification and sentiment:** classifier upgrades (ensemble, multi-label), sentiment over time, emotions, unusual weeks, notebook 02
- **Entities:** relationships between names and the knowledge graph
- **Language models:** extractive and BART summaries, headlines, ROUGE, semantic search, query expansion, article enhancement and insights, notebook 04
- **Conversation:** intent classifier, question details, follow-ups, two-part questions, reply templates, notebook 06
- **Bonus:** the web app (on your own computer or in Colab)
- **Submission:** his Canvas upload

### Sergio Sanchez
- **Data:** choice of the second dataset (dated, multilingual CC-News) and its loader, notebook 01
- **Topic modeling:** LDA/NMF topics, best topic count by coherence, topics over time, clustering, interactive chart, notebook 03 and its tests
- **Multilingual:** language detection, MarianMT translation, back-translation quality, cross-language comparison, cultural context, notebook 05
- **Integration:** `NewsBot2System` connecting every module, batch analysis, insights report and export, speed and performance numbers (CPU vs GPU), notebook 07 and the fresh-Colab run of all notebooks
- **Presentation and submission:** the slides; his Canvas upload

### Together
Charts, unit tests (147, none skipped), this README and the contributions file, the technical documentation and API reference, the user guide, the executive summary, demo videos, the demo script and backup recording, the presentation rehearsal, the reflective journal, the final check that every notebook runs in a fresh Colab, and Canvas file names.

### AI use
As the course allows, we used Claude (Anthropic) as a coding assistant to help draft and debug code and tests and to edit the write-ups. We planned and split the work, chose the datasets and methods, ran every notebook and checked every result. All numbers in this README come from our runs.

---

## Limitations and Future Work

**Data**
- The CC-News sample covers only 16 months (2015–2017), so trends show month-to-month changes, not long-term shifts.
- BBC is the only labelled dataset, so the classifier is trained on English BBC news only and knows just 5 categories; crime, lifestyle, travel and local news get forced into one of them.
- CC-News publication dates are extracted automatically, and some are wrong: at least two articles in the flagged weeks are dated months away from the events they describe.
- One website can dominate a week or month of the sample (e.g. all of March 2017's English articles come from one week, mostly one site).

**Models**
- Sentiment (VADER) and emotions only work on English, so Spanish, German and Italian articles are measured on their MarianMT translations; translation mistakes carry into the tone and names.
- Only the first ~2,500 characters of each article are translated (to keep the notebook under ~10 minutes of translation).
- VADER is a general-purpose word list, so everyday news words like "win" and "support" push scores positive.
- The emotion model was trained on short texts, not news, and reads only the first 5 sentences of each article. Its "surprise" scores are weak.
- spaCy's small English model sometimes gets the entity type wrong (it labelled Twitter, Instagram and Tamil Nadu as people, and a lone surname as an organization), and relationships are only found between named entities.
- Repeated website text can look like news: "Kamala Harris Congress" appears as a person in 89 articles, most likely page menu text. First names on their own ("Hillary") and misspellings ("Jon Bel Edwards") stay as separate entities.

- BART (`bart-large-cnn`) reads only the first 1,024 tokens (~750 words), so the end of a long article is left out of its summary. In practice it mostly copies and trims the article's own sentences; when it does rewrite, it can state things the article doesn't say.
- Summary lengths don't separate much (brief 43, balanced 46, detailed 67 words on one test article): BART tends to stop after about three sentences.
- A summary across many articles only works on articles about the same event; across a mixed set it reads like a list.
- ROUGE only counts shared words. A good summary in different words scores low, and each reference set favors one method (see Datasets).
- Generated headlines are the first sentence of a short BART summary: informative, but much longer than real headlines. The model was never trained to write headlines.
- Search, query expansion and enhancement only work on English. The embedding model (MiniLM) is English-only, and Wikipedia background describes entities as they are today, not when the article was written.
- Entity background counts articles that mention a name anywhere, so a common surname ("Johnson") also counts other people with that name.
- Name clean-up can merge two people who share a surname: "Mrs Howard" (Sandra) was counted under Michael Howard. spaCy labels products such as "iPod Photo" as organizations.
- WordNet synonyms are often the wrong sense (film → "shoot"), so query expansion uses the articles' own words by default.

- The intent model learned from only 120 example questions. Unusual wording ("what share of tech stories are positive") can land on the wrong intent.
- Categories for CC-News come from the BBC classifier, which is unsure about most of them (notebook 02), so "tech news" can include articles that aren't really tech.
- The news is historical, so "this week" means a week inside the data (notebook 06 treats 31 Dec 2016 as "today"). With ~2,000 articles over 21 months, narrow questions ("positive tech news from yesterday") often find nothing.
- Follow-ups only look back one question, and only understand simple references ("what about...", "them", "it").
- Names are matched anywhere in the text, ignoring capitals, so "Apple" also counts articles about the fruit.
- A summary of several unrelated articles mostly describes one of them.

- Topic trends come from about 95 sampled articles per month, so one busy website or big story can swing a topic by 10–20 points; March 2017 should be left out of trend conclusions.
- Topic names are made automatically from each topic's top words and a theme word list; a topic with no matching theme is named by its first three words. Coherence scores for NMF barely change between 5 and 15 topics (0.78–0.82), so the "best" count is a close call.

- Translation (MarianMT) changes names ("Buzzati" → "Buizzati"), translates idioms word for word, garbles ALL-CAPS text and still sometimes drops a sentence. "Needs context" depends on what the English sample happens to cover (Cristiano Ronaldo was flagged), and one Wikipedia explanation was wrong ("Congreso" → a Chilean band).
- Story matching by question has no date filter, so it can return a different event on the same subject.
- On CC-News, 3 in 4 articles are flagged for review by the BBC classifier, and one BBC topic takes 36% of the articles: both models were trained on 2004–2005 BBC news.
- Information gaps and story clusters are only as good as the sample: with ~2,000 articles, a "missing" website or month can just be chance.
- Loading CC-News takes ~14 minutes per Colab session; the web app avoids this by saving its data once.

**Future work**
- Train the classifier on labelled news closer to CC-News (more categories, recent years), or fine-tune DistilBERT; fit topics on CC-News itself.
- Use multilingual models for sentiment, names and search instead of analyzing translations.
- Protect names during translation (mark them, translate, put them back) and lowercase ALL-CAPS text first; try a larger translation model such as NLLB.
- Add a date range to story matching and the conversation ("compare coverage in March 2016").
- Save the CC-News sample to Google Drive so notebooks don't reload it every session.

---

## Tools and Acknowledgments

- Midterm NewsBot (Sanchez & Fox, October 2026) and the ITAI 2373 starter materials
- Datasets: BBC News Classification (Kaggle); Multilingual CC-News (intfloat/multilingual_cc_news on Hugging Face, built from Common Crawl news)
- Reference summaries: BBC News Summary (Kaggle, pariza); CNN/DailyMail 3.0.0 (abisee/cnn_dailymail on Hugging Face)
- Translation: Helsinki-NLP MarianMT (`opus-mt-{es,de,it}-en` and back), `paraphrase-multilingual-MiniLM-L12-v2`, langdetect, sacrebleu
- Models and libraries: scikit-learn, NLTK (VADER sentiment, WordNet), spaCy `en_core_web_sm`, Hugging Face `j-hartmann/emotion-english-distilroberta-base`, `facebook/bart-large-cnn`, `sentence-transformers/all-MiniLM-L6-v2`, rouge-score, Wikipedia REST API, networkx, pandas, matplotlib
- AI assistants (Claude) were used, as the course allows, to set up the project structure, move midterm code into modules, write and test several of the new features, and help debug. The full list is in [docs/individual_contributions.md](docs/individual_contributions.md). All results come from running the code.
