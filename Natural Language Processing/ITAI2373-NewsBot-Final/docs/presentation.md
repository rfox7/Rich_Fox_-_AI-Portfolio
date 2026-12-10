# NewsBot 2.0 – Presentation

Markdown version of [`FP_Presentation_RichFox_SanchezFox_ITAI2373.pptx`](../reports/FP_Presentation_RichFox_SanchezFox_ITAI2373.pptx): each slide's content, followed by its speaker notes. 18 slides, about 15–19 minutes. Text in [brackets] in the notes is a stage direction.

| # | Slide | Presenter |
|---|---|---|
| 1 | [NewsBot Intelligence System 2.0](#1-newsbot-intelligence-system-20) | Both |
| 2 | [The Problem and Our Data](#2-the-problem-and-our-data) | Sergio |
| 3 | [How NewsBot Fits Together](#3-how-newsbot-fits-together) | Sergio |
| 4 | [Sorting Articles into Categories](#4-sorting-articles-into-categories) | Rich |
| 5 | [Tone, Emotions and Unusual Weeks](#5-tone-emotions-and-unusual-weeks) | Rich |
| 6 | [Who and What the News Mentions](#6-who-and-what-the-news-mentions) | Rich |
| 7 | [Finding Topics and Trends](#7-finding-topics-and-trends) | Sergio |
| 8 | [Summaries and Search by Meaning](#8-summaries-and-search-by-meaning) | Rich |
| 9 | [Four Languages, One Analysis](#9-four-languages-one-analysis) | Sergio |
| 10 | [Asking NewsBot Questions](#10-asking-newsbot-questions) | Rich |
| 11 | [The App: Analyze an Article](#11-the-app-analyze-an-article) | Rich |
| 12 | [The App: Articles in Other Languages](#12-the-app-articles-in-other-languages) | Sergio |
| 13 | [The App: Chat with NewsBot](#13-the-app-chat-with-newsbot) | Rich |
| 14 | [The App: Explore the Collection](#14-the-app-explore-the-collection) | Sergio |
| 15 | [Runs on a Laptop or in Colab](#15-runs-on-a-laptop-or-in-colab) | Rich |
| 16 | [Speed: Why the GPU Matters](#16-speed-why-the-gpu-matters) | Sergio |
| 17 | [Business Value](#17-business-value) | Both |
| 18 | [Team, Lessons Learned and Next Steps](#18-team-lessons-learned-and-next-steps) | Both |

---

## 1. NewsBot Intelligence System 2.0

**Reads, sorts and explains the news in four languages, and answers questions about it**

ITAI 2373 Final Project · Group SanchezFox · Sergio Sanchez & Richard Fox · Houston City College · Dec 2026

<details><summary><b>Speaker notes</b></summary>

Hi, we're Sergio Sanchez and Richard Fox, group SanchezFox. This is NewsBot 2.0, our ITAI 2373 final project.

NewsBot takes in news articles and, in one pass, tells you what each one is about, whether it's good or bad news, who and what it mentions, and gives you a short summary. It works in English, Spanish, German and Italian, and you can ask it questions in plain English.

We'll show the problem we started with, how the system is built, what each part does with real results, then a walk-through of the app, speed numbers, the business case, and what we learned. Sergio and I split the talk by who built each part; the presenter is marked in the top-right corner of each slide.

</details>

---

## 2. The Problem and Our Data

*Presenter: Sergio*

- Sorting and reading news by hand takes over 4 hours a day for 100 articles
- Our midterm data (BBC) had no dates, was all lowercase, and English only
- So we added CC-News: dated, normal text, in 4 languages
- We checked both sets: removed 50 duplicate BBC articles and impossible dates

| 1,440 | ~8,000 | 4 | 16 |
|---|---|---|---|
| BBC articles, 5 labelled categories (training) | CC-News articles (about 2,000 per language) | languages: English, Spanish, German, Italian | months covered: June 2015 – March 2017 |

*Data: Kaggle BBC News Classification · Hugging Face `intfloat/multilingual_cc_news`*

<details><summary><b>Speaker notes</b></summary>

People who follow the news for work, like a PR or communications team, read and sort articles by hand. At 100 articles a day that's more than four hours of someone's day.

We started from our midterm, which used the BBC News dataset. It's great for training a classifier because every article has a category, but it has no dates, everything is lowercase, and it's English only. That blocks anything over time, hurts name detection, and rules out the multilingual part.

So I added a second dataset, multilingual CC-News from Hugging Face. We took the same number of articles from each of 16 months that all four languages share, about 2,000 per language. Notebook 01 checks both sets: we removed 50 duplicate BBC articles and dropped articles with impossible dates like 1945 and 2053.

Bottom line: BBC teaches the categories, CC-News gives us real, dated, multilingual news to analyze.

</details>

---

## 3. How NewsBot Fits Together

*Presenter: Sergio*

```mermaid
flowchart LR
    A["News article<br/>(any of 4 languages)"] --> B[Detect language] --> C["Translate to English<br/>(if needed)"]
    C --> D
    subgraph D [NewsBot2System analyzes]
        D1[Category] ~~~ D2[Tone & emotions] ~~~ D3[Names & links]
        D4[Topics] ~~~ D5[Summary] ~~~ D6[Similar articles]
    end
    D --> E["Report & export<br/>JSON · Markdown · CSV"]
    D --> F[Chat and web app]
```

- One failed step or article never stops the rest
- Big models load only when first needed

<details><summary><b>Speaker notes</b></summary>

This is the whole system on one slide. Everything lives in one class, NewsBot2System, which I connected in notebook 07.

An article comes in, in any of our four languages. First we detect the language. If it isn't English, we translate it to English with MarianMT, then run the same analysis on every article: its category, tone and emotions, the people, places and organizations it mentions and how they're linked, its topics, a summary, and similar articles.

The results go into a report you can export as JSON, Markdown or CSV, and the same system powers the chat and the web app Rich will show.

Two design choices made it reliable. Each step is wrapped so a failure is recorded instead of crashing, so one bad article never stops a batch of 100. And the big AI models only load the first time they're needed, so starting up is quick.

</details>

---

## 4. Sorting Articles into Categories

*Presenter: Rich*

**95.1%** accuracy on 288 unseen BBC articles · **97.1%** average across 5 cross-validation rounds

- Ensemble: 3 models vote (Naive Bayes, Logistic Regression, SVM)
- Can give an article two categories when it fits both
- Flags unsure answers (under 70%) for a person to check

![Confusion matrix of the ensemble classifier](images/confusion_matrix.png)

*Sport 68 of 68 correct · Tech hardest: 42 of 47*

<details><summary><b>Speaker notes</b></summary>

First, sorting articles into categories: business, entertainment, politics, sport and tech.

In the midterm our best single model was an SVM at 95.1%. For the final, three models vote together, Naive Bayes, Logistic Regression and SVM. On the test set it ties the SVM at 95.1%, but across five cross-validation rounds it's the most stable at 97.1%.

The chart shows where it gets confused. Sport is perfect, 68 out of 68. Tech is the hardest: a few tech articles about games or phones look like sport or business.

Two upgrades matter in real use. An article can get two categories if it fits both. And when the model is less than 70% sure, it flags the article for a person. That flag mattered a lot on CC-News, where many stories, like crime or lifestyle, don't fit BBC's five categories: 78% of those got flagged, which is exactly what you want.

</details>

---

## 5. Tone, Emotions and Unusual Weeks

*Presenter: Rich*

![Weekly tone of English CC-News with unusual weeks circled](images/weekly_tone.png)

**+0.10** average tone (mostly mild good news) · **4 of 62** weeks flagged as unusual · **2** of them match real events (bombings, Sept 2016 & Feb 2016)

- Scores each article from −1 (bad news) to +1 (good news)
- Finds emotions: joy, anger, fear, sadness, surprise, disgust
- Politics is the only negative category, with the most anger and fear
- Tracks tone by week or month to spot unusual weeks

<details><summary><b>Speaker notes</b></summary>

Next is tone. Every article gets a score from minus one, bad news, to plus one, good news. We also measure emotions like joy, anger and fear with a Hugging Face model.

Because CC-News has dates, we can now track tone over time. The chart shows the weekly average for English news. Overall it's slightly positive, about plus 0.10.

The red circles are weeks that are unusually far from normal. Two of the four match real events: the New York and New Jersey bombings in September 2016, and the Ankara car bombing in February 2016. One looks like chance, and one is a side effect of the data, where a single website dominated a week.

By category, politics is the only negative one, and it carries the most anger, fear and sadness. That's a good sanity check that the scores mean something.

</details>

---

## 6. Who and What the News Mentions

*Presenter: Rich*

**5,597** people, organizations and places found in 2,000 articles · **3,210** relationships found between them

- **Job titles are the most reliable link:** James Comey → director of → FBI
- **Connections:** Trump and Clinton linked directly in 48 articles
- **Cleanup:** 4 spellings of United States merged into one

![Knowledge graph of the 37 most-mentioned entities](images/knowledge_graph.png)

<details><summary><b>Speaker notes</b></summary>

This part finds the people, organizations and places in each article with spaCy, then works out how they're related.

Across 2,000 English articles it found about 5,600 names and 3,200 relationships. The most reliable relationships come from job titles, for example James Comey, director of the FBI, or Donald Trump, president of the United States, which showed up in five separate articles.

All of this goes into a knowledge graph. Each dot is a name and each line means they appear together or are directly related. You can ask how two names are connected: Trump and Clinton are linked directly in 48 articles.

We also had to clean up names. United States appeared under four different spellings; merging them took it from 168 to 374 articles. It still makes mistakes, like labelling Twitter as a person, which we list in the limitations.

</details>

---

## 7. Finding Topics and Trends

*Presenter: Sergio*

![CC-News share of coverage by topic, per month](images/topic_trends_ccnews.png)

- **NMF found BBC's 5 categories on its own** (91% purity, no labels used)
- **Coherence picked 12 topics** for CC-News (score 0.735)

| Peaks that match real events | |
|---|---|
| Pope Francis | Jun 2015 encyclical |
| Cars | Sep 2015 VW emissions scandal |
| Sport | Aug 2016 Rio Olympics |
| Trump / election | Nov 2016 election, Jan 2017 inauguration |

<details><summary><b>Speaker notes</b></summary>

Topic modeling finds themes in a pile of articles without being told the categories.

On BBC, NMF with five topics rediscovered BBC's own five categories by itself, with 91% purity, without ever seeing a label. We used coherence scores to choose the number of topics; for CC-News the best was 12.

The chart shows CC-News topics month by month. The peaks line up with real news: Pope Francis's encyclical in June 2015, the Volkswagen emissions scandal in September 2015, the Rio Olympics in August 2016, and the election and inauguration.

One honest caveat: the big jump at the very end is cars in March 2017. That's one website posting car-industry press releases, not a real trend. It's a good reminder that real data is messy.

</details>

---

## 8. Summaries and Search by Meaning

*Presenter: Rich*

**Summary quality (ROUGE-1, 200 articles each)**

| Method | BBC (copied-sentence references) | CNN/DailyMail (human-written) |
|---|---|---|
| Lead-3 (first 3 sentences) | 0.44 | 0.40 |
| Extractive (TF-IDF) | **0.49** | 0.31 |
| BART (AI-written) | 0.34 | **0.45** |

- **Two summary styles:** fast sentence picking, or BART writing its own
- **Search by meaning:** "athletes failing drug tests" → 5 of 5 relevant
- **Adds related words:** film → movie, cinema; election → voters, ballot
- **Adds background:** similar articles, Wikipedia notes, tone vs category

<details><summary><b>Speaker notes</b></summary>

This is notebook 04, the language models.

We have two ways to summarize. The fast one picks the most important sentences. The other uses BART, an AI model that writes its own short summary. We scored both with ROUGE against two sets of reference summaries.

The chart shows an interesting result: which method wins depends on the references. BBC's references are copied sentences, so sentence picking wins there. CNN/DailyMail's references are written by people, and BART wins, with scores close to the BART paper, which tells us our setup is right.

Search works by meaning, not just keywords. "Athletes failing drug tests" returned five out of five relevant articles, and "people losing their jobs" found job-loss stories that never used those words. We also add related words to searches and add background to an article: similar articles, short Wikipedia notes on the people in it, and how its tone compares with its category.

</details>

---

## 9. Four Languages, One Analysis

*Presenter: Sergio*

**99.9%** language detection on ~8,000 full articles

| Translated to English | BLEU | Meaning kept |
|---|---|---|
| Spanish | 58.0 | 97% |
| Italian | 55.6 | 96% |
| German | 45.4 | 96% |

*Checked by translating back and comparing with the original (30 articles each)*

- **Compare coverage:** Spanish-language news is the most negative; Italian the most about sport
- **Same story, different countries:** 8 of 8 matches were truly the same event
- **Told differently:** Carrie Fisher, an English tribute vs a German death report
- **Local context:** flags names an outside reader may need explained

<details><summary><b>Speaker notes</b></summary>

This is notebook 05, multilingual analysis.

Language detection is almost perfect on full articles, 99.9%. The handful of misses were actually mislabelled data, like a Somali article sitting in the English feed.

Foreign articles are translated to English with MarianMT. To check quality without human translations, we translate back and compare with the original. Spanish and Italian score well; German is harder. Our first run had problems, like the model repeating itself and dropping sentences, and we fixed those before the final run.

Then we compared the languages. Spanish-language news in our sample, which is largely Argentine, is the most negative and the most about politics and crime. Italian news is the most about sport.

My favorite part: matching the same story across languages. All eight top matches were really the same event, like Carrie Fisher's death, covered as a warm tribute in English and as a plain, negative death report in German.

</details>

---

## 10. Asking NewsBot Questions

*Presenter: Rich*

| You ask | NewsBot understands / answers |
|---|---|
| Show me positive tech news from this week | Search · Tech, positive, this week → 4 articles |
| What about last month? | Follow-up · keeps Tech + positive, now last month → 11 articles |
| Summarize tech news and compare it with business | Two parts: a summary, then Tech +0.17 vs Business +0.06 |
| Who is connected to Apple? | iPhone, macOS Sierra, China, Tim Cook (CEO of) |

*From the example conversation in notebook 06*

**89.6%** of 48 new test questions understood correctly

- **6 kinds of question:** search, summarize, analyze, compare, explain, help
- **Remembers the conversation,** so follow-ups just work
- **Splits two-part questions** and answers both

<details><summary><b>Speaker notes</b></summary>

This is notebook 06, the conversation part. You type a question in plain English and NewsBot works out what you want.

It first decides the kind of question, like search, summarize, compare or explain. On 48 test questions it had never seen, it got 89.6% right. Then it pulls out the details: the category, good or bad news, the time period, and any names.

What makes it feel like a conversation is memory. After "show me positive tech news from this week", you can just say "what about last month?" and it keeps tech and positive. It also splits two-part questions, so "summarize tech news and compare it with business" gives you both answers.

It isn't perfect: phrasing it hasn't seen, like "mood of this week's articles", can confuse it, and we list those cases in the docs. Next I'll show how all of this looks in the app.

</details>

---

## 11. The App: Analyze an Article

*Presenter: Rich*

![Analyze tab with an English article](images/app_analyze_english.png)

- Paste any article and press Analyze
- Category and how sure it is
- Tone, emotion and topics
- Short summary written by BART
- Below: names, similar articles, background

<details><summary><b>Speaker notes</b></summary>

Here's the web app. It runs on your own computer or in Colab; nothing goes to an online service.

On the Analyze tab you paste any article and press Analyze. In one screen you get everything we just talked about: the category and how confident the model is, the tone and emotions, a short summary, the people, places and organizations it found, and the most similar articles from our collection.

Our example is a short story about the Houston Astros beating the Yankees. NewsBot says it's English, Sport with 73% confidence, positive tone at +0.31, joy as the main emotion, and it highlights the names: the Astros and Yankees as organizations, Dusty Baker and Jose Altuve as people. It even pulls out who did what: Dusty Baker praised Jose Altuve. Further down the page it lists similar articles and short Wikipedia background on the teams and people.

Notice "Took 93 seconds": this was on my laptop with no GPU, with the AI summary turned on. That's the speed trade-off Sergio will show in a minute.

</details>

---

## 12. The App: Articles in Other Languages

*Presenter: Sergio*

![Analyze tab with a Spanish article](images/app_analyze_spanish.png)

- Detects the language and how sure it is
- Analyzes the English translation
- Summary comes out in English
- Below: full translation and names to explain

<details><summary><b>Speaker notes</b></summary>

Same tab, but now with a Spanish article. The app detects the language and shows how sure it is, translates the article to English, and then runs exactly the same analysis on the translation: category, tone, names and summary.

Our example is a Spanish article about OPEC and oil prices. NewsBot is 100% sure it's Spanish, analyzes the English translation, and calls it Business with 87% confidence and a neutral tone. The summary is in English, and the names it found, OPEC, New York, London and the $53.95 price, all come through the translation. Further down the page the app shows the full English translation, and it flags names an English reader may need explained, here the Organization of Petroleum Exporting Countries, with a Wikipedia note. This is the multilingual pipeline from notebook 05 working inside the app.

</details>

---

## 13. The App: Chat with NewsBot

*Presenter: Rich*

![Chat tab: first two questions](images/app_chat.png)

- Ask in plain English
- Follow-ups use what you asked before
- New conversation starts fresh

<details><summary><b>Speaker notes</b></summary>

The Chat tab is the conversation engine from notebook 06 with a chat box on top. You ask in plain English, and it answers from the 2,000 articles the app has loaded.

The slide shows my first two questions. "Show me positive tech news from this week" found 4 articles, with the dates and tone of each. "Compare Donald Trump and Hillary Clinton coverage" counted 70 articles for Trump and 32 for Clinton and compared their tone. My third question, further down the chat, was "Summarize news about the refugee crisis": it found 38 articles and wrote an AI summary of the top 5, listing the headlines it used.

You can also follow up, for example "What about last month?", and it keeps the topic and tone from before; the example buttons under the chat box show those. The New conversation button clears its memory.

</details>

---

## 14. The App: Explore the Collection

*Presenter: Sergio*

![Explore tab: similar stories grouped together](images/app_explore_stories.png)

![Explore tab: coverage gaps for "electric cars"](images/app_explore_gaps.png)

- Groups similar stories and names what each group is about
- Shows group size, describing words and example headlines
- Coverage gaps: missing websites, one source dominating, quiet months

<details><summary><b>Speaker notes</b></summary>

The Explore tab looks across the whole collection the app has loaded, 2,000 English news articles, instead of one article.

At the top, Group stories sorts the articles into 8 groups of similar stories, using the same meaning-based vectors as search. For each group you see how many articles it has, the words that describe it and example headlines. You can see real groups: government and politics, prices and markets, police and crime, the Pope, Trump and Obama, sport, and cars. The biggest group is a catch-all of lifestyle and health stories. If you scroll the table right, it also shows each group's main category and average tone.

At the bottom, coverage gaps for "electric cars": 39 articles from 8 websites. It points out that 4 of the 10 biggest websites never cover it, that more than half the coverage comes from one site, automotiveworld.com, and that 10 months have no coverage at all. For a communications team, that's easy to miss when reading by hand. The app says it plainly: a gap is a hint to look closer, not proof.

</details>

---

## 15. Runs on a Laptop or in Colab

*Presenter: Rich*

| Your own computer | Google Colab (notebook 08) |
|---|---|
| Double-click `run_app.bat` (Windows) | Open notebook 08 and choose Run all |
| First run builds the data (about 2,000 articles) | Free T4 GPU makes summaries and translation fast |
| Opens in the browser at 127.0.0.1:7860; stays on your machine | App opens right inside the notebook |

**Speed tip:** on a laptop without a GPU, a summary takes about 27 s per article vs about 1 s in Colab. Category, names and search are fast either way.

<details><summary><b>Speaker notes</b></summary>

We chose not to put the app on an online hosting service. Instead there are two ways to run it.

On your own computer, double-click run_app.bat. The first time, it builds its data, about 2,000 news articles, and trains the classifier. After that it opens in your browser, and everything stays on your machine. I run it on my Windows laptop with no GPU.

Or open notebook 08 in Google Colab and choose Run all; the app appears right inside the notebook.

The trade-off is speed. On a laptop without a GPU, the AI-written summary and the translation are slow, about 27 seconds per article for a summary. In Colab with the free GPU it's about a second. The category, names and search are quick either way. Sergio has the exact numbers next.

</details>

---

## 16. Speed: Why the GPU Matters

*Presenter: Sergio*

**Seconds for 100 articles**

| Step | T4 GPU | CPU |
|---|---|---|
| Summaries (BART) | 106 | 2,673 (~45 min) |
| Translation (MarianMT) | 59 | 1,156 (~19 min) |
| Search: encode articles | 0.49 | 7.8 |

**123 s** to fully analyze 100 articles (75 English, 25 Spanish) on a T4 GPU · **0 failures** in that batch · **20–25×** faster with a GPU for summaries and translation

*Category (0.8 s) and names (6.5 s) for 100 articles run on CPU only*

<details><summary><b>Speaker notes</b></summary>

We timed each main step on 100 articles in Colab, once with the T4 GPU and once on the CPU. The chart uses a log scale because the gap is so big.

Summaries with BART took 106 seconds on the GPU and about 45 minutes on the CPU. Translation took about one minute versus 19 minutes. That's 20 to 25 times faster with a GPU. Search is fast on both.

The category and the names don't need a GPU at all: under a second and about six seconds for 100 articles.

The full pipeline, every step for 100 articles, 75 English and 25 Spanish, took 123 seconds, about 1.2 seconds per article, with zero failures. So the conclusion is simple: for summaries and translation, use a GPU; everything else runs fine on a normal laptop.

</details>

---

## 17. Business Value

*Presenter: Both*

**For a team reviewing 100 articles a day:** ~900 h staff time saved per year · ~$46,600 value of that time · $9,720 first-year cost (setup + upkeep) · ~2½ months to pay back · then about $3,700 a year to run

| Tool | Typical price per year |
|---|---|
| Google Alerts | Free (alerts only, no analysis) |
| Feedly (AI plans) | $99 per person to $1,600 a month |
| Cision | ~$12,600 (median) |
| Meltwater | $10,000–$25,000+ (median ~$25,800) |
| **NewsBot 2.0** | **~$3,700 after ~$6,000 setup** |

NewsBot is not a full Meltwater replacement: no live feed of every source, no TV, radio or social media.

*Full numbers and sources: [executive summary](../reports/executive_summary.md)*

<details><summary><b>Speaker notes</b></summary>

Why would a business care? Take a team that reviews 100 articles a day. Reading and sorting by hand is over four hours a day. If NewsBot does the first pass and people only read the articles that matter, we estimate about 900 hours saved a year, worth about $46,600 in staff time using Bureau of Labor Statistics pay for PR specialists.

Setting it up and keeping it running costs about $9,700 in the first year, so it pays for itself in about two and a half months, and after that it's about $3,700 a year.

Compared with commercial tools: Cision and Meltwater typically cost $10,000 to $25,000 or more a year. To be fair, they do things we don't, like live feeds of every news source, TV, radio and social media. Our recommendation in the executive summary is a four-week pilot with one team to measure the real hours saved.

</details>

---

## 18. Team, Lessons Learned and Next Steps

*Presenter: Both*

| Who did what | Lessons learned | Next steps |
|---|---|---|
| **Sergio:** data and notebook 01, topics (03), multilingual (05), system integration and speed tests (07), slides | Real data is messy: wrong dates, one website flooding a month | Train on more than BBC's 5 categories (crime, lifestyle, local) |
| **Rich:** project setup, classification, sentiment and entities (02), summaries and search (04), chat (06), web app (08) | Check results by reading them; numbers alone hid errors | Fine-tune a BERT model for categories |
| **Together:** tests (147, none skipped), documentation, executive summary, demo videos | Translation mistakes carry into tone and names; a GPU is a must for summaries and translation | Add more languages and a live news feed; run a 4-week pilot with a real team |

**Thank you! Questions?**

<details><summary><b>Speaker notes</b></summary>

**Sergio:** To wrap up, here's how we split the work. I did the data and notebook 01, topic modeling, the multilingual module, and the system integration and speed tests in notebook 07, plus these slides.

**Rich:** I set up the project and did classification, sentiment and entities, the summaries and search, the chat, and the web app. We did the tests, documentation and executive summary together. The full task list is in individual_contributions.md in the repo.

**Sergio:** What we learned: real data is messy. Wrong dates and one website flooding a month showed up as fake trends until we looked closer.

**Rich:** And always read the actual results. Several of our bugs only showed up when we read the summaries and translations, not from the scores. Translation mistakes also carry into tone and names.

**Sergio:** Next, we'd train on more categories than BBC's five, try a fine-tuned BERT model, add languages and a live feed, and run a real pilot.

**Both:** Thank you, we're happy to take questions.

</details>
