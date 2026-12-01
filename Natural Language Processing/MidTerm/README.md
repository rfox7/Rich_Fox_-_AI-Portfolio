# NLP Midterm: NewsBot Intelligence System (starter notebook)

**Course:** ITAI 2373, Natural Language Processing | **Project:** Midterm (team project)

---

## What this folder holds

| File | What it is |
|---|---|
| `Midterm_NewsBot_Intelligence_System_student.ipynb` | The course's starter notebook for the midterm, as handed out |

## The finished project

The completed NewsBot project, built with Sergio Sanchez, has its own folder:
**[ITAI2373-NewsBot-Midterm](../../ITAI2373-NewsBot-Midterm/README.md)**

It has the finished notebook, the dataset link, run instructions, results (95.1% test accuracy with an SVM classifier),
a Gradio web app, a video demo, and our reflection journals.

## Problem → approach → results (summary)

- **Problem:** read a news article and quickly tell what it is about, its tone, and the key facts in it.
- **Approach:** text cleaning, TF-IDF features, classifiers (Naive Bayes, Logistic Regression, SVM), sentiment analysis, and
  named-entity recognition with spaCy, combined into one `NewsBotIntelligenceSystem` class.
- **Results:** 95.1% test accuracy on the BBC News dataset (5 categories), plus tone and entity extraction for any new article.

## How to run the starter notebook

1. Install the packages listed in [`../../ITAI2373-NewsBot-Midterm/requirements.txt`](../../ITAI2373-NewsBot-Midterm/requirements.txt).
2. **Data:** download `BBC News Train.csv` from the [Kaggle BBC News competition](https://www.kaggle.com/competitions/learn-ai-bbc/data)
   (a copy is also in the finished project folder) and put it next to the notebook.
3. Open the notebook in Jupyter or Google Colab and run the cells in order, filling in the exercises.

---

*[← Back to Natural Language Processing](../README.md) | [← Back to Portfolio Home](../../README.md)*
