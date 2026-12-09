# Deployment Instructions

The project PDF asks for this file in the portfolio repo. Full steps are in [deployment_guide.md](deployment_guide.md).

**Quick start (Colab)**
1. Click an **Open in Colab** badge in the README's Notebooks table.
2. For notebooks 02, 04, 05, 06 and 07, choose **Runtime → Change runtime type → T4 GPU**.
3. Run the first cell and choose `BBC News Train.csv` when asked (from [Kaggle](https://www.kaggle.com/competitions/learn-ai-bbc/data)).
4. **Runtime → Run all.** Notebook 04 also asks for the [BBC News Summary zip](https://www.kaggle.com/datasets/pariza/bbc-news-summary).

**Quick start (your computer)**
1. `pip install -r requirements.txt`
2. `python -m spacy download en_core_web_sm`
3. Put `BBC News Train.csv` in `data/raw/`
4. `pytest` (expect 142 passed), then open the notebooks

**Web app (bonus):** in Colab, open notebook 08 and choose **Run all**: the app appears inside the notebook, visible only to you. Or on your computer (no GPU needed), after the quick start above:
1. `python -m app.build_data` once (~15–25 min; saves to `data/models/newsbot_app/`)
2. `python -m app.web`, then open http://127.0.0.1:7860. On Windows you can double-click `run_app.bat` instead.

Details, speeds and troubleshooting: [deployment_guide.md, section 7](deployment_guide.md#7-web-app-bonus).
