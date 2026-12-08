# NewsBot 2.0 – Installation and Deployment Guide

## 1. Requirements

- Python 3.10 or newer
- About 4 GB free disk space for the language models (downloaded on first use)
- Internet access to Hugging Face (CC-News data and models) and Kaggle (BBC data)
- A GPU is optional. Notebook 02's emotion step, notebook 04's BART summaries, and later translation run much faster with one.

## 2. Google Colab (easiest)

1. Open a notebook from the README's **Notebooks** table with its **Open in Colab** badge.
2. Pick the runtime (**Runtime → Change runtime type**):

   | Notebook | Runtime |
   |---|---|
   | 01 Data Exploration | CPU |
   | 02 Classification, sentiment, emotions, entities | **T4 GPU** (emotion model) |
   | 03 Topic Modeling | CPU (about 15–20 min, mostly loading CC-News) |
   | 04 Language Models | **T4 GPU** (BART summaries, embeddings) |
   | 05 Multilingual | **T4 GPU** (translation; ~40–55 min in a fresh session: loading 4 languages of CC-News took 28–43 min, translation and scoring ~8 min; ~10 min on a rerun in the same runtime. The first cell now pulls the latest code when the runtime is still connected, and asks for a session restart if old code is already loaded) |
   | 06 Conversational Interface | **T4 GPU** (summaries, search vectors) |
   | 07 System Integration | **T4 GPU** (~35–45 min fresh: ~10 min loading English + Spanish CC-News, ~10 min for the CPU timings) |

3. Run the first cell. It clones the repo, installs `requirements.txt`, downloads the spaCy English model, and asks you to choose `BBC News Train.csv` from your computer.
4. **Runtime → Run all.**

Notebook 04 also asks for the BBC News Summary zip (see Data below).

**After pushing new code:** Colab keeps the copy it cloned. Either use **Runtime → Disconnect and delete runtime**, or run `!git -C /content/repo pull` and then **Runtime → Restart session**.

## 3. Your own computer

```bash
git clone https://github.com/rfox7/Rich_Fox_-_AI-Portfolio.git
cd "Rich_Fox_-_AI-Portfolio/Natural Language Processing/ITAI2373-NewsBot-Final"
python -m venv .venv
.venv\Scripts\activate          # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

If you open the notebooks in VS Code or Jupyter without the steps above, install into the notebook's own Python from a cell, then restart the kernel:

```python
%pip install -r ../requirements.txt
import sys
!{sys.executable} -m spacy download en_core_web_sm
```

`requirements.txt` includes `torch` and `transformers` (about 2–3 GB on Windows). The code works with Transformers v4 and v5. v5 removed `pipeline("summarization")`, so BART is loaded with `AutoModelForSeq2SeqLM` instead.

## 4. Data

- **BBC News:** download `BBC News Train.csv` from https://www.kaggle.com/competitions/learn-ai-bbc/data and put it in `data/raw/`. It's not in the repo (Kaggle rules); `.gitignore` keeps it out.
- **BBC News Summary** (notebook 04 only): download the zip from https://www.kaggle.com/datasets/pariza/bbc-news-summary and save it as `data/raw/bbc-news-summary.zip` (or choose it when notebook 04 asks). Also git-ignored.
- **CNN/DailyMail** (notebook 04 only): nothing to download by hand. `load_cnn_dailymail()` fetches the test split (one parquet file) from Hugging Face.
- **Models** (notebook 04): `facebook/bart-large-cnn` (~1.6 GB) and `all-MiniLM-L6-v2` (~90 MB) download on first use. Search vectors are saved to `data/processed/embeddings_*.npz`.
- **CC-News:** nothing to download by hand. `load_ccnews_dataset()` downloads a sample from Hugging Face the first time and saves it in `data/processed/` (also git-ignored).

## 5. API keys (optional)

Nothing in the current version needs a key. A Hugging Face token (`HF_TOKEN`) only removes the "unauthenticated requests" warning and speeds up downloads. If you add one:
- **Colab:** the key icon (Secrets) → add `HF_TOKEN` → turn on Notebook access.
- **Locally:** set it as an environment variable, or copy `config/api_keys_template.txt` to `.env`.

Never put a real key in a notebook or any file in the repo.

## 6. Check the install

```bash
pytest
```

Expected: **134 passed**. In Colab: `!python -m pytest -q` after the setup cell.

## 7. Web app (bonus)

TODO: how to start the app locally and the live URL (Hugging Face Spaces / Render / PythonAnywhere).
