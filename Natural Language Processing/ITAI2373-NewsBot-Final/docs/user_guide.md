# NewsBot 2.0 – User Guide

> For people who aren't programmers. You don't need to write any code: open a notebook and press **Run all**, or use the web app. Short [demo videos](#demo-videos) show the web app in action.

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
- **Read Spanish, German and Italian news.** It recognizes the language, translates the article into English, compares how each language covers the news, and points out local names an English reader may not know.
- **Find the same story in different languages** and show how each one tells it.
- **Analyze 100 articles at once** and write a report with charts.
- **Group similar stories** and **spot gaps in the coverage** of a topic (websites, languages or months that never cover it, or coverage that's all positive or all negative).
- **Do all of this in a simple web page,** in Colab or on your own computer.

## Demo videos

Three short screen recordings of the web app, made on a Windows laptop with no GPU. Click a link to open the video on GitHub (or download it).

| Video | Length | What it shows |
|---|---|---|
| [1. Analyze an article](videos/demo_1_analyze.mp4) | 1:49 | The Houston Astros example: category and how sure NewsBot is, tone and emotion, names highlighted in the text, who did what, similar articles and Wikipedia background. Then a Spanish article about OPEC: detected as Spanish, translated, analyzed in English, with names that may need explaining. |
| [2. Chat about the news](videos/demo_2_chat.mp4) | 1:33 | "Show me positive tech news from this week", the follow-ups "What about last month?" and "Only the negative ones", a two-part question, and **New conversation**. |
| [3. Explore the collection](videos/demo_3_explore.mp4) | 1:08 | **Group stories** sorting 2,000 articles into 8 groups, then **Find gaps** for "electric cars". |

For step-by-step help with each screen, see [Using the web app](#using-the-web-app).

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

### Other languages
- **Language:** which language the article is in and how sure NewsBot is. Very short texts, like headlines alone, are marked "not reliable".
- **Translation:** the English version. Everything else (mood, names, topics) is measured on it, so a translation mistake can change a result. Names and idioms are the most common mistakes.
- **May need explaining:** local places, groups and people that English news rarely mentions, sometimes with a short Wikipedia note.
- **Same story in different languages:** articles about the same event in two or three languages, side by side, with each one's mood and the names only it mentions.

### Story groups and coverage gaps
In the web app's **Explore** tab.
- **Story groups:** similar articles grouped together, each with its describing words, example headlines and main subject.
- **Coverage gaps** for a topic, for example "Brexit":
  - big websites that never covered it;
  - languages or months with nothing about it;
  - coverage that's nearly all positive or all negative;
  - names often linked to the topic elsewhere that these articles never mention.

  A gap is a hint to look closer, not proof: with ~2,000 articles, some gaps are just chance.

### Batch report
Notebook 07 analyzes 100 articles at once and writes a report in `data/results/`. It covers:
- how many articles there are, on which subjects, and from when;
- the overall mood and the mood per subject and per month;
- the main topics and the most-mentioned names;
- a few plain-English findings.

## Using the web app

The web app does the same things as the notebooks, in a browser page on your own computer. Nothing is put online, and no GPU is needed.

**Start it**, in either of two ways:
- **In Colab (nothing to install):** open notebook **08** from the README, switch to a T4 GPU and choose **Runtime → Run all**. Choose `BBC News Train.csv` when asked. After ~15–20 minutes the app appears inside the notebook. Only you can see it. Next time it's quicker: at the end of notebook 08, set `DOWNLOAD_BUILD = True` to save the app data as a zip, then upload it next time with `UPLOAD_SAVED_BUILD = True`.
- **On your computer:** follow the one-time setup in the [deployment guide, section 7](deployment_guide.md#7-web-app-bonus). After that, start it with `python -m app.web`, or on Windows double-click `run_app.bat`. Your browser opens http://127.0.0.1:7860.

**Analyze an article**
1. Paste a headline and the article text, or click one of the examples. Spanish, German and Italian articles work too: they're translated to English first, and the translation is shown at the bottom.
2. Choose the extras:
   - **AI summary:** a summary written by BART. On a laptop without a GPU the whole analysis then takes about 1–1½ minutes (only a few seconds in Colab with a GPU). Unticked, you get the article's key sentences instantly.
   - **Emotions:** joy, anger, fear and so on, in about half a second.
   - **Wikipedia background:** a short description of the main names (needs internet).
3. Click **Analyze**. You get the language, the category with how sure NewsBot is (a ⚠️ means "best guess"), the tone, the emotion, the main topics, a summary, the names highlighted in the text, who did what, similar articles from the collection, and names that may need explaining.

**Chat about the news:** type a question, or click an example, and press Enter. It answers about the news collection loaded in the app (by default 2,000 English articles from 2015–2017, with "today" set to 31 Dec 2016). Follow-ups work ("What about last month?"). **New conversation** starts over.

**Explore the collection:**
- **Story groups:** pick how many groups and click **Group stories**.
- **Coverage gaps:** type a topic (or click an example) and click **Find gaps**.

See *Story groups and coverage gaps* above for what the results mean.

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

**Can NewsBot read an article in another language?**
Yes: Spanish, German and Italian. Paste it into the web app, or see notebook 05. It's translated to English first, which takes a few seconds, and the translation is shown so you can check it.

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

## Step-by-step tutorials

The notebooks are the tutorials. Each one explains in plain words what it's about to do, runs it, and ends with an **Analysis** that says what the results mean. Open one from the README's Notebooks table and press **Run all**.

| To learn about | Open |
|---|---|
| The news data: where it comes from, what's in it | **01** Data Exploration |
| Subjects, mood, emotions, unusual weeks, people and connections | **02** Advanced Classification |
| Main topics and how they change over time | **03** Topic Modeling |
| Summaries, search by meaning, added context | **04** Language Models |
| Spanish, German and Italian news; the same story in different languages | **05** Multilingual Analysis |
| Asking questions in plain English | **06** Conversational Interface |
| Everything together: one article, 100 articles, a report, a chat, speed | **07** System Integration |
| The web app in Colab | **08** Web App |
