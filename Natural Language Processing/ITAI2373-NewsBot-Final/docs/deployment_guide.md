# NewsBot 2.0 – Installation and Deployment Guide

## 1. Requirements

- Python 3.10 or newer
- About 4 GB free disk space for the language models (downloaded on first use)
- Internet access to Hugging Face (CC-News data and models) and Kaggle (BBC data)
- A GPU is optional. Notebook 02's emotion step, and later summaries and translation, run much faster with one.

## 2. Google Colab (easiest)

1. Open a notebook from the README's **Notebooks** table with its **Open in Colab** badge.
2. Pick the runtime (**Runtime → Change runtime type**):

   | Notebook | Runtime |
   |---|---|
   | 01 Data Exploration | CPU |
   | 02 Classification, sentiment, emotions, entities | **T4 GPU** (emotion model) |
   | 03 Topic Modeling | CPU |
   | 04 Language Models | **T4 GPU** |
   | 05 Multilingual | **T4 GPU** |
   | 06–07 | TODO |

3. Run the first cell. It clones the repo, installs `requirements.txt`, downloads the spaCy English model, and asks you to choose `BBC News Train.csv` from your computer.
4. **Runtime → Run all.**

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

`requirements.txt` includes `torch` and `transformers` (about 2–3 GB on Windows).

## 4. Data

- **BBC News:** download `BBC News Train.csv` from https://www.kaggle.com/competitions/learn-ai-bbc/data and put it in `data/raw/`. It's not in the repo (Kaggle rules); `.gitignore` keeps it out.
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

Expected: **33 passed, 2 skipped**. In Colab: `!python -m pytest -q` after the setup cell.

## 7. Web app (bonus)

TODO: how to start the app locally and the live URL (Hugging Face Spaces / Render / PythonAnywhere).
