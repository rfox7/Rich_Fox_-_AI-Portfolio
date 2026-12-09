# NewsBot 2.0 – Executive Summary

**For:** managers deciding whether to pilot an in-house news analysis tool\
**From:** Team SanchezFox (Sergio Sanchez & Richard Fox) · ITAI 2373 Final Project · Houston City College · December 2026

---

## At a glance

- **What it is:** NewsBot 2.0 reads news articles and tells you, in seconds, what each one is about, its tone, who and what it mentions, and a short summary. It works in English, Spanish, German and Italian, and answers plain-English questions like *"Show me negative business news from last week."*
- **The problem it solves:** people who follow the news for a living spend hours a day reading and sorting articles by hand. Commercial monitoring services do this, but they typically cost **$10,000–$25,000+ a year**.
- **What it saves:** for a team that reviews **100 articles a day**, we estimate **about 900 staff hours a year** (≈ $46,000 in staff time), against roughly $9,700 to set up and run it in year one. That pays back in **about 2½ months**.
- **What it is not:** it isn't a full replacement for Meltwater or Cision. It has no live feed of every news source, no TV, radio or social media, and no journalist contact database.
- **Recommendation:** run a **4-week pilot** with one team, using its real news feed, and measure the hours saved before deciding anything bigger.

---

## 1. The problem

Teams in communications, marketing, research and risk all need to know what the news is saying: about their company, competitors, markets and countries. Today that usually means one of two things.

- **Reading by hand.** An average news article in our data is about 390 words. Adults read non-fiction at about 238 words per minute [1], so one article takes ~1.7 minutes to read, plus time to note what it's about and whether it's good or bad news. At 100 articles a day, that's **over 4 hours of someone's day**.
- **Buying a monitoring service.** These are powerful but expensive, they're sold on annual contracts, and they still leave the reading and judgment to people.

Measurement is a real workload: 45% of PR professionals say media measurement and reporting is a major part of their job [2].

## 2. What NewsBot does

Everything below was built and tested on real news: 1,440 BBC articles and about 8,000 articles from CC-News, a public collection of 2015–2017 news websites in four languages.

| It can… | How well it worked in testing |
|---|---|
| **Sort articles by subject** (Business, Entertainment, Politics, Sport, Tech), and flag ones it's unsure about for a person to check | 95% correct on BBC test articles |
| **Read the tone and emotion** of an article and track mood over time | Found the most negative weeks of 2015–2017, and they matched real events (e.g. the Sept 2016 New York bombings week) |
| **Pick out people, companies and places**, and how they're connected | 5,500+ names and 3,100+ relationships from 2,000 articles |
| **Summarize** an article or a group of articles | Scores in line with published results for the summary model we used |
| **Search by meaning**, not just keywords | "People losing their jobs" finds layoff stories that keyword search misses |
| **Handle Spanish, German and Italian** news: detect the language, translate, compare coverage, and point out local names an English reader may not know | Language detected correctly for 99.9% of articles |
| **Find the same story in different languages** and show how each one tells it | Matched 8 real shared stories (e.g. the failed coup in Turkey) out of 8,000 articles in 28 seconds |
| **Answer questions in plain English**, including follow-ups ("What about last month?") | Understood about 9 in 10 new questions |
| **Analyze 100 articles at once** and write a report with charts | 100 articles in about 2 minutes, with 0 failures |
| **Spot gaps in coverage**: websites, languages or months that never cover a topic, or coverage that's all positive or all negative | Tested on sample data |

People use it through a **simple web page** with four tabs: Analyze, Chat, Explore and About. It runs on a normal laptop (no special hardware) or in Google Colab. **It can run entirely on your own computer, so articles never leave the building.**

## 3. Who would use it

| Team | What they'd use it for |
|---|---|
| **Communications / PR** | A morning briefing: what was said about us and competitors overnight, the tone, and the stories that need a response |
| **Marketing and competitive intelligence** | Track competitors' coverage and topics over time; spot rising themes early |
| **Leadership** | A one-page weekly summary of the news that matters to the business, with trends instead of a pile of links |
| **Risk and compliance** | Watch for negative news about partners, suppliers or regions, including in Spanish, German and Italian |
| **International teams** | Read foreign-language coverage in English and see what's local context |
| **Researchers and analysts** | Search an archive by meaning; group stories; compare how different outlets or countries cover the same event |

## 4. Estimated time and cost savings

**How we estimated it.** These are estimates built from public figures and our own test timings, not results from a real workplace. The pilot is how to check them.

| Assumption | Value | Source |
|---|---|---|
| Average article length | 393 words | Our CC-News sample |
| Reading speed | 238 words per minute | Brysbaert, 2019 [1] |
| Time to note an article's subject, tone and names by hand | +1 minute per article | Our assumption |
| Reading a NewsBot summary instead | ~50 words ≈ 13 seconds | Our summaries (about 3 sentences) |
| Articles a person still reads in full (flagged or important) | 1 in 10 | Our assumption |
| Cost of an hour of staff time | $51.34, i.e. $35.94 median PR-specialist pay [3] + benefits (wages are ~70% of total employee cost [4]) | BLS |
| Working days per year | 250 | |
| Setup (connect a news feed, adjust categories, train staff) | 80 hours at $75/hour = $6,000 | Our assumption |
| Upkeep | 4 hours a month at $75/hour = $3,600 a year | Our assumption |
| Computing | $120 a year (Google Colab Pro, $9.99 a month [5]), or $0 on an existing laptop | Google |

**Results for three team sizes:**

| Articles reviewed per day | Hours a day by hand | Hours a day with NewsBot | Hours saved per year | Value of time saved | Year-1 cost | Year-1 net | Payback |
|---|---|---|---|---|---|---|---|
| 25 (one person, light monitoring) | 1.1 | 0.2 | ~230 | ~$11,600 | $9,720 | ~$1,900 | ~10 months |
| **100 (typical team briefing)** | **4.4** | **0.8** | **~900** | **~$46,600** | **$9,720** | **~$36,800** | **~2½ months** |
| 300 (several brands or regions) | 13.3 | 2.4 | ~2,700 | ~$139,700 | $9,720 | ~$129,900 | < 1 month |

From year two, running costs drop to about **$3,700 a year** (upkeep + computing).

**What the numbers leave out:**

- **Not counted (upside):** faster reaction to bad news, and reading foreign-language coverage without a translator.
- **Not counted (cost):** the time to set up a news feed if the team doesn't already have one.
- **Biggest uncertainty:** how many articles people still want to read in full. If it's 1 in 4 instead of 1 in 10, the savings for 100 articles a day fall to about $38,000 a year, still well above the cost.

## 5. How it compares to existing tools

| | Google Alerts | Feedly (AI plans) | Cision | Meltwater | **NewsBot 2.0** |
|---|---|---|---|---|---|
| **Typical price** | Free | Pro+ $99/yr per person; market-intelligence plans from $1,600/month [6] | Median ~$12,600/yr [7] | Starter from $10,000/yr, Pro from $25,000/yr, Enterprise from $130,000/yr (median ~$25,800) [8] | **~$3,700/yr to run** after ~$6,000 setup |
| **Finds the news for you** | Yes (links by email) | Yes (feeds you choose) | Yes, very broad (online, print, broadcast, social) | Yes, very broad (online, print, broadcast, social) | **No.** Needs a news feed (RSS, a news API or files) |
| **Subject, tone, names** | No | Partly (AI topics, summaries) | Yes | Yes | **Yes** (plus emotions and relationships) |
| **Summaries** | No | Yes | Yes | Yes | **Yes** |
| **Ask questions in plain English** | No | Yes (AI assistant) | Partly | Yes (AI assistant) | **Yes** |
| **Spanish / German / Italian** | Yes (alerts per language) | Yes | Yes | Yes | **Yes**, translated to English, with cultural notes |
| **Journalist contacts, press releases** | No | No | **Yes** | **Yes** | No |
| **Runs on your own computer; you can change it** | No | No | No | No | **Yes** (data stays in-house) |
| **Support and contract** | None | Vendor | Annual contract, vendor support | Annual contract (auto-renews), vendor support | In-house; no vendor support |

**Where NewsBot fits:**

- **Instead of a paid service:** for teams that need analysis of news they can already collect (a set of websites, feeds or a news API), and that don't need broadcast and social monitoring or a journalist database.
- **Alongside a paid service:** as a low-cost, private analysis layer on top of what that service collects, with custom categories, private data and plain-English questions.
- **Not a fit:** teams that need full media coverage (TV, radio, social), PR distribution or vendor support should keep a commercial service.

## 6. Risks and limits

- **Categories were learned from BBC news (2004–2005).** On newer, broader news, it flagged about 3 in 4 articles as "not sure". The flag works as intended, but to be useful day to day it **needs retraining on the team's own categories** (part of the setup estimate).
- **Tone, emotion and names work in English.** Other languages are translated first, so translation mistakes (names, idioms) can carry through.
- **Summaries can occasionally state things the article doesn't say.** Anything important should be checked against the article.
- **It's a student project, not a supported product.** Someone in-house needs to own it: about 4 hours a month in our estimate.
- **Sentiment describes word choice, not truth or fairness.** It shouldn't be used on its own to judge a source or a person.

## 7. Recommendation and next steps

1. **Pilot for 4 weeks** with one team that already reviews 50+ articles a day.
2. **Connect their real news feed** (RSS feeds or a news API) and **retrain the categories** on a few hundred of their own labelled articles.
3. **Measure:** time spent on the daily review before and during the pilot, and how often staff disagree with NewsBot's category or tone.
4. **Decide:** keep it in-house, use it next to an existing service, or stop. Even with half the estimated savings, the 100-articles-a-day case pays for itself within the first year.

---

**More detail:** the technical documentation (`FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf`) has the full test results. The code, notebooks and user guide are at github.com/rfox7/Rich_Fox_-_AI-Portfolio (folder *Natural Language Processing/ITAI2373-NewsBot-Final*).

### Sources

1. Brysbaert, M. (2019). *How many words do we read per minute? A review and meta-analysis of reading rate.* Journal of Memory and Language, 109. Average silent reading of English non-fiction: 238 words per minute.
2. Muck Rack, *State of PR 2026* (via PRSA, July 2026): 45% cite media measurement and reporting as a major part of their work. https://prsay.prsa.org/2026/07/15/long-hours-fewer-reporter-responses-ai-optimization-2026-state-of-pr/
3. U.S. Bureau of Labor Statistics, *Occupational Outlook Handbook: Public Relations Specialists*: 2025 median pay $74,750 a year, $35.94 an hour. https://www.bls.gov/ooh/media-and-communication/public-relations-specialists.htm
4. U.S. Bureau of Labor Statistics, *Employer Costs for Employee Compensation, June 2026*: wages and salaries were 70.0% of private-industry employer costs. https://www.bls.gov/news.release/ecec.nr0.htm
5. Colab Pro $9.99 a month (Android Authority, 2026). https://androidauthority.com/google-ai-plans-premium-colab-benefits-3715703
6. Feedly pricing as reported by G2 and Readless (2026): Pro+ $8.25 a month billed annually; Enterprise from $1,600 a month. https://www.g2.com/products/feedly-news-reader/pricing · https://www.readless.app/blog/feedly-pro-pricing-vs-readless-2026
7. Prezly, *Cision pricing* (citing Vendr: median annual cost $12,625 across 107 purchases). https://prezly.com/academy/cision-pricing
8. Syncly, *Meltwater Pricing 2026* (Meltwater's published starting prices; Vendr median $25,800 across 126 purchases). https://syncly.app/blog/meltwater-pricing
