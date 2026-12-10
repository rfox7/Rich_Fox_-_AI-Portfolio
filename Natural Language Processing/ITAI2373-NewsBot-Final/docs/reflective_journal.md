# Reflective Journal: NewsBot Intelligence System 2.0

*Markdown version of [`FP_ReflectiveJournal_RichFox_SanchezFox_ITAI2373.pdf`](../reports/FP_ReflectiveJournal_RichFox_SanchezFox_ITAI2373.pdf).*

ITAI 2373 Final Project · Group SanchezFox · Sergio Sanchez & Richard Fox · Houston City College · December 2026

## Where we started

Our midterm NewsBot could sort BBC articles into five categories and score their tone. For the final we wanted it to read real, dated news in more than one language, explain what it found, and answer questions in plain English. We split the work by module, tracked every task in a shared project plan, and each wrote the part of this journal about our own work. The last section we wrote together.

## Richard Fox

*Written by Rich*

### What I worked on

I set up the project from our midterm code and the GitHub repo. I upgraded the classifier, added sentiment over time, emotions and unusual-week detection, and built the relationship extraction and knowledge graph (notebook 02). I also did the summaries and search (notebook 04), the question-answering chat (notebook 06), and the web app that runs on a laptop or in Colab (notebook 08).

### Challenges and how I solved them

- **A good test score didn't carry over.** The classifier scores 95% on BBC, but on CC-News 78% of articles came back as unsure, because crime, lifestyle and local stories don't fit BBC's five categories. Instead of hiding that, I made the "needs review" flag part of the output, so a person checks the articles the model isn't sure about.

- **Names are messy.** "United States" showed up under four spellings, and looking up "Fox" on Wikipedia returned the animal instead of the politician Liam Fox. I added a name cleanup step and checked the top names by hand until the counts made sense.

- **The scores disagreed about summaries.** ROUGE said simple sentence picking beat BART on BBC, but BART won on CNN/DailyMail. Digging in, I found BBC's reference summaries are copied sentences while CNN's are written by people. The scores depend on what you compare against.

- **The chat had very little to learn from.** I wrote about 20 example questions per kind of question. It got 89.6% of new test questions right, but cross-validation was only 55%, which showed how much it depends on wording. A keyword fallback helped, and I stopped ordinary words like "Tech" and "WHO" from being treated as names.

- **Getting the app running on my own laptop.** Python 3.14 was too new for some packages, and Windows Smart App Control blocked parts of SciPy. Installing Python 3.12 and turning Smart App Control off fixed it. Without a GPU a full analysis took about 93 seconds, which is why the AI summary is a checkbox you can turn off.

- **Git conflicts.** Saving notebooks from Colab while also committing from my PC left conflict markers that broke notebook 05 on GitHub. Now we use one route to commit.

### What I learned

After years of database and reporting work, I expected the models to be the hard part. They weren't. Most of the effort went into the same things as any data project: checking the input, cleaning names and dates, and reading the actual results, not just the scores. Several bugs only showed up when I read a summary or a chat answer and saw it was wrong. I also learned a lot about Hugging Face models and how much a GPU matters for them.

## Sergio Sanchez

*Written by Sergio*

### What I worked on

I chose and loaded our second dataset and finished notebook 01. I also did topic modeling (notebook 03), the multilingual module with language detection, translation and cross-language comparison (notebook 05), and the system integration, batch analysis, insights report and speed tests (notebook 07). I also built the slides.

### Challenges and how I solved them

- **The BBC data couldn't do half the project.** It has no dates, it's all lowercase and it's English only. I picked multilingual CC-News from Hugging Face instead. French had to be dropped because there was no usable copy, and some articles had impossible dates like 1945 and 2053. I kept only the 16 months all four languages share and took the same number of articles from each month.

- **Fake trends.** My topic chart showed cars jumping to 54% of March 2017 coverage. It turned out to be one website posting car-industry press releases. I learned to check who is behind a spike before calling it a trend.

- **Choosing the number of topics.** Coherence scores were almost flat from 5 to 15 topics on BBC. I used 5 to compare against the real categories, and NMF found all five on its own. For CC-News the scores had a clear peak at 12.

- **Translation errors.** MarianMT sometimes repeated itself ("the district office of the district office..."), dropped sentences in German, and some Spanish pages had garbled accents. Translating in smaller chunks, retrying sentence by sentence and repairing the accents fixed it. Spanish BLEU went from 39.8 to 58.0 and German from 24.6 to 45.4.

- **Putting it all together.** The modules were built separately, so connecting them in NewsBot2System exposed small mismatches: mixed date formats, a crash when an article had no category, and a report that counted seconds per article wrong. I wrapped each step so one failure is recorded instead of stopping the batch. The final run did 100 articles in 123 seconds with zero failures.

- **Timing on a CPU.** Summarizing 100 articles on a CPU would have taken about 45 minutes, so I timed a few articles and scaled up. That showed the GPU is 20–25 times faster for summaries and translation.

### What I learned

Real data is never as clean as a class dataset. The most interesting result for me was matching the same story across languages: Carrie Fisher's death was a warm tribute in English and a plain, negative death report in German. That also taught me to be careful with conclusions. Spanish news looked the most negative, but that came from which stories were in our sample, not from how shared stories were told.

## Together

### Working as a team

Splitting by module let us work at the same time, and the shared task sheet kept us honest about what was done. The hard part was the hand-offs: a change in one module could break another, so we ran every notebook top to bottom in a fresh Colab session before calling it finished, and we reviewed each other's results. The 147 unit tests helped catch those breaks early.

### Using AI tools

As the course allows, we used Claude as a coding assistant to help draft and debug code and tests and to edit our write-ups. It sped up the routine parts, but it was not always right, so we ran every notebook and checked every number ourselves. That habit of checking turned out to be one of the most useful things we practiced.

### What we would do differently

- **Start with the right data.** Picking a dataset with dates, labels and several languages at the start would have saved a lot of rework.

- **Plan around the GPU.** Long GPU runs in Colab are easy to lose when a session ends. We'd schedule them earlier and save results so we don't have to rerun them.

- **Train a stronger classifier.** BBC's five categories don't cover real news. Next time we'd add categories like crime and lifestyle and try a fine-tuned BERT model.

- **Write docs and record demos as we go.** Leaving the documentation, slides and demo videos to the last week made the end of the project more stressful than it needed to be.
