# Deployment Instructions

The project PDF asks for this file in the portfolio repo. Full steps are in [deployment_guide.md](deployment_guide.md).

**Quick start (Colab)**
1. Click an **Open in Colab** badge in the README's Notebooks table.
2. For notebooks 02, 04 and 06, choose **Runtime → Change runtime type → T4 GPU**.
3. Run the first cell and choose `BBC News Train.csv` when asked (from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data)).
4. **Runtime → Run all.** Notebook 04 also asks for the [BBC News Summary zip](https://www.kaggle.com/datasets/pariza/bbc-news-summary).

**Quick start (your computer)**
1. `pip install -r requirements.txt`
2. `python -m spacy download en_core_web_sm`
3. Put `BBC News Train.csv` in `data/raw/`
4. `pytest` (expect 88 passed, 2 skipped), then open the notebooks

**Web app (bonus):** TODO - live URL and how to run it locally.
