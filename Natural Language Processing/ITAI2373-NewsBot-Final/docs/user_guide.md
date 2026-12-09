# NewsBot 2.0 – User Guide

> For people who aren't programmers. Sections marked TODO are added as the remaining features are finished.

## What NewsBot can do for you

- **Sort news by subject.** It reads an article and says whether it's Business, Entertainment, Politics, Sport or Tech, how sure it is, and which words led it there.
- **Flag articles that need a person to check them.** When it isn't sure (under 70% confident), it says so.
- **Spot articles that cover two subjects,** like a business story about a tech company.
- **Show the mood of the news over time,** week by week and month by month, and which subjects are the most positive or negative.
- **Name the emotions** in the news: anger, disgust, fear, joy, sadness and surprise.
- **Find unusual weeks,** when the news was much more negative or positive than normal, and show the headlines that caused it.
- **Find the people, companies and places in the news** and how they're connected ("Microsoft acquired LinkedIn"; "Tim Cook is CEO of Apple").
- **Write short summaries** of an article (brief, balanced or detailed), a headline, or one summary of many articles.
- **Search by meaning.** "People losing their jobs" also finds articles about layoffs and job cuts that never use those exact words.
- **Add related words to a search,** so "economy" also finds articles about inflation and growth.
- **Add context to an article:** related stories, background on the people and organizations in it, and whether its tone is unusual for its subject.
- **Sum up a pile of articles** in a few plain-English findings.
- **Answer questions in plain English,** follow-ups included: ask "Show me positive tech news from this week", then "What about last month?".
- **Find the main topics** in a pile of articles without being told the categories, and show which topics grow or shrink month by month.
- *(TODO)* Read Spanish, German and Italian news.

## Getting started

1. Open the project's GitHub page and find the **Notebooks** table.
2. Click the orange **Open in Colab** button next to a notebook. Each notebook covers one part of NewsBot:
   - **01** – the news data we use
   - **02** – subjects, mood, emotions, unusual weeks, people and connections
   - **04** – summaries, search by meaning, related words, added context
   - **06** – asking NewsBot questions
   - **03** – the main topics and how they change over time
   - **05** – Spanish, German and Italian news: detect, translate, compare, and find the same story in each language
   - **08** – the web app, inside Colab (see *Using the web app* below)
   - **07** – the full system: analyze any article (in English, Spanish, German or Italian), a batch of 100, a report on the whole collection, a chat, and how fast each step is
3. For notebooks 02 and 04–08, switch to a GPU first: **Runtime → Change runtime type → T4 GPU**. It's free and makes the AI models much faster.
   - Notebook 04 also asks for the **BBC News Summary** zip. Download it from [Kaggle](https://www.kaggle.com/datasets/pariza/bbc-news-summary) (Download button, top right) and choose it when asked.
4. Run the first cell. When it asks, choose the file **BBC News Train.csv** from your computer (download it from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data) first).
5. Click **Runtime → Run all.** The first run takes a few minutes while it downloads the news and the models.

## Reading the results

### Subject (category)
- **Category** – the subject NewsBot picked.
- **Confidence** – how sure it is, from 0% to 100%. Above about 70% is usually right.
- **Needs review** – "True" means a person should check it. This happens a lot on news that isn't one of the 5 subjects, like crime, travel or local events.
- **Words behind it** – the words that pushed the decision, e.g. "profit", "share", "analyst" for Business.
- **Two subjects** – some articles get two, like "Business + Politics" for a story about a new tax on game makers.

### Mood (sentiment)
- A score from **−1 (very negative)** to **+1 (very positive)**. Around 0 is neutral.
- Each article's score is the average of its sentences, so one strong word doesn't decide everything.
- The charts show the average mood per week or month, overall and per subject.

### Emotions
- Each article gets a share for anger, disgust, fear, joy, sadness, surprise and neutral (they add up to 100%).
- Most news is mainly **neutral** (factual), so look at the **strongest emotion apart from neutral** to see the article's real feeling.

### Unusual weeks
- Weeks circled in **red** had a mood far from normal.
- Under the chart, NewsBot lists the headlines that pushed each week up or down, so you can see what happened (for example, the September 2016 bombings in New York and New Jersey).
- A flag is a **lead to check**, not proof: a few weeks get flagged just by chance.

### People, companies and places
- **Most-mentioned** lists show who appears most in the news.
- **Relationships** show who did what to whom, with the sentence they came from.
- The **network chart** shows connections: bigger circles appear in more articles, colors show the type (person, organization, place), and dark lines are relationships NewsBot found.
- **Connections** show the shortest chain between two names, e.g. Tim Cook → Donald Trump ("met with").

### Topics
- A **topic** is a group of words that tend to appear together, like "film, award, oscar, actor". NewsBot finds them on its own and names each one, e.g. "Film & TV: film, award".
- The **coherence** chart shows how well the topics hang together for 5 to 15 topics. The circled point is the best.
- The **topics over time** chart shows each topic's share of the news per month. A growing band means more coverage.

### Saved charts
The notebooks save their charts in `data/results/`. The **.png** files are pictures for documents and slides. The **.html** files are interactive: open one in a browser, hover over a point or a name for details, and drag to zoom.

### Summaries
- **Extractive** summaries copy the article's most important sentences word for word.
- **BART** summaries are written by an AI model in its own words. They read better but can occasionally get a detail wrong, so check anything important against the article.
- **ROUGE scores** (0 to 1) show how many words a summary shares with a summary a person picked or wrote. Higher is closer. They count words, not quality.

### Search
- **Score** (0 to 1) is how close an article's meaning is to your search. Above about 0.5 is a strong match.
- **Keyword search** only finds articles that use your exact words. **Semantic search** finds articles about the same idea.
- **Expanded search** adds related words for you; the notebook shows which ones it added.

### Added context
- **Tone vs. its subject:** e.g. "more negative than 91% of Politics articles."
- **Background** on each key name: how many other articles mention it, mostly in which subject, and a short Wikipedia description. Wikipedia describes them *today*, which may differ from when the article was written.

## Using the web app (on your own computer)

The web app does the same things as the notebooks, in a browser page on your own computer. Nothing is put online, and no GPU is needed.

**Start it**, in either of two ways:
- **In Colab (nothing to install):** open notebook **08** from the README, switch to a T4 GPU and choose **Runtime → Run all**. Choose `BBC News Train.csv` when asked. After ~15–20 minutes the app appears inside the notebook. Only you can see it. Next time it's quicker: at the end of notebook 08, set `DOWNLOAD_BUILD = True` to save the app data as a zip, then upload it next time with `UPLOAD_SAVED_BUILD = True`.
- **On your computer:** follow the one-time setup in the [deployment guide, section 7](deployment_guide.md#7-web-app-bonus). After that, start it with `python -m app.web`, or on Windows double-click `run_app.bat`. Your browser opens http://127.0.0.1:7860.

**Analyze an article**
1. Paste a headline and the article text, or click one of the examples. Spanish, German and Italian articles work too: they're translated to English first, and the translation is shown at the bottom.
2. Choose the extras:
   - **AI summary:** a summary written by BART. On a laptop without a GPU it takes ~10–15 s. Unticked, you get the article's key sentences instantly.
   - **Emotions:** joy, anger, fear and so on, in about half a second.
   - **Wikipedia background:** a short description of the main names (needs internet).
3. Click **Analyze**. You get the language, the category with how sure NewsBot is (a ⚠️ means "best guess"), the tone, the emotion, the main topics, a summary, the names highlighted in the text, who did what, similar articles from the collection, and names that may need explaining.

**Chat about the news:** type a question, or click an example, and press Enter. It answers about the news collection loaded in the app (by default 2,000 English articles from 2015–2017, with "today" set to 31 Dec 2016). Follow-ups work ("What about last month?"). **New conversation** starts over.

**About:** what's loaded, and how fast each part is on your computer.

## Asking questions

Notebook 06 lets you ask NewsBot about 2,000 English news articles from 2015–2017.

| Try asking | What you get |
|---|---|
| "Show me positive tech news from this week" | How many matching articles there are, and the top 5 |
| "Summarize politics articles from last month" | A short summary of the 5 best-matching articles |
| "How has the tone of business news changed?" | Average tone, % positive/negative, month by month |
| "Compare coverage of Apple and Google" | Article counts and tone side by side |
| "Who is connected to Microsoft?" | How often it appears, the tone, and who it's mentioned with |
| "Find articles about climate change" | Articles about the topic, even if they use different words |
| "help" | Example questions |

**Follow-ups:** after a question, you can say "What about last month?", "Only the negative ones" or "Now summarize them". NewsBot keeps the rest of your last question.

**Two questions at once:** "Summarize tech news and compare it with business".

**Time periods** (today, this week, last month, this year, "in November 2016") count back from **31 December 2016**, because the news is from 2015–2017.

If nothing matches, NewsBot says so and suggests what to change, e.g. a longer time period.

## FAQ

**Why does NewsBot say it has "low confidence"?**
The article doesn't look like anything it learned from. It learned from 5 subjects of BBC news, so stories about crime, travel or local events often get flagged. That's the flag doing its job.

**Why is the mood and emotion analysis only in English?**
The tools that read mood and emotion only understand English, so notebook 05 translates Spanish, German and Italian articles into English first and measures those. A translation mistake can change the result.

**Why is most news "neutral"?**
News is mostly factual reporting. That's normal and expected.

**Does a link in the network chart mean two people know each other?**
No. It only means they appeared in the same article. Check the relationship and its sentence for what was actually said.

**Why did NewsBot misunderstand my question?**
It learned what people mean from 120 example questions and gets about 9 out of 10 new questions right. Using words like "show", "summarize", "compare", "tone" or "who is" helps. The notebook shows what it understood for each question.

**Why does "tech news" include an article that isn't about tech?**
The 2015–2017 articles have no subjects, so NewsBot guesses them with the BBC classifier, and it's unsure about many of them.

**Why is a summary missing the end of a long article?**
BART can read about 750 words at a time, so the rest of a long article is cut off. News puts the key facts first, so usually little is lost.

**Why does the notebook use two extra datasets for summaries?**
To score a summary, you need a "correct" one to compare against, and our main datasets don't have any. One set's correct summaries are copied sentences, which favors copying; the other's are written by people, which favors BART. Using both is fairer.

**Which languages are supported?**
English, Spanish, German and Italian news is loaded. French was planned but isn't available in the data source we use.

## Troubleshooting

| Problem | What to do |
|---|---|
| A pop-up says **"Failed to fetch"** | A connection problem between your browser and Colab, not NewsBot. Usually harmless; if it keeps happening, turn off ad blockers for Colab or try an incognito window. |
| **"No module named …"** when running on your own computer | Install the packages first: run `%pip install -r ../requirements.txt` in a notebook cell, then restart the notebook. |
| Error about a missing feature that should exist (e.g. `has no attribute 'score_articles'`, `cannot import name …`, `unexpected keyword argument …`) | Colab is using an old copy of the code. The first cell now downloads the latest code when the runtime is still connected, and stops with **"Newer code was pulled…"** if the old code is already loaded: then use **Runtime → Restart session** and **Run all**. If it still happens, use **Runtime → Disconnect and delete runtime** and run again from the top. |
| **"Can't find BBC News Train.csv"** | Run the first cell again and choose the file when it asks. |
| A warning about **unauthenticated requests to the HF Hub** | Harmless. It only means downloads aren't logged in to Hugging Face. |
| **"Can't find …bbc-news-summary.zip"** (notebook 04) | Run the cell again and choose the zip you downloaded from Kaggle. |
| Notebook 04 says it's **using extractive summaries instead** | BART didn't load, usually because there's no GPU or not enough memory. Switch to a T4 GPU, then **Runtime → Restart session** and run again. |
| **Web app: "No saved NewsBot"** | Run `python -m app.build_data` once first (see the deployment guide, section 7). |
| **Web app on Windows: "blocked by … policy"** | Usually Windows Smart App Control - see the deployment guide, section 7, Troubleshooting. |
| **"CUDA out of memory"** | Lower `SUMMARIZER_BATCH_SIZE` in `config/settings.py` (e.g. to 4), restart the session and run again. |

## Video demonstrations

TODO: links to short demo videos.
