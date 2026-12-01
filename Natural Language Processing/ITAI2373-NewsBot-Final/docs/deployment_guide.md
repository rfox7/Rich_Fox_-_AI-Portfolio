# NewsBot 2.0 – Installation and Deployment Guide

## 1. Requirements

- Python 3.10 or newer
- About 4 GB free disk space for the language models (downloaded on first use)
- A GPU is optional; summaries and translation run faster with one (Colab: Runtime → Change runtime type → T4 GPU)

## 2. Install

```bash
git clone <your-portfolio-repo-url>
cd "<repo>/Natural Language Processing/ITAI2373-NewsBot-Final"
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

## 3. Add the data

Download `BBC News Train.csv` from https://www.kaggle.com/competitions/learn-ai-bbc/data and put it in `data/raw/`.

## 4. API keys (optional)

Copy the lines from `config/api_keys_template.txt` into a `.env` file or set them as environment variables. Never commit real keys.

## 5. Check the install

```bash
pytest
```

## 6. Run in Google Colab

Open a notebook from `notebooks/`, set `REPO_URL` in the first cell, and click **Runtime → Run all**.

## 7. Web app (bonus)

TODO: how to start the app locally and the live URL (Hugging Face Spaces / Render / PythonAnywhere).
