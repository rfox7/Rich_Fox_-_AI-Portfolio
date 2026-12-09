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
   | 08 Web App | **T4 GPU** recommended; CPU works (~15–20 min first time, mostly loading CC-News; a few minutes with an uploaded build) |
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

Expected: **142 passed**. In Colab: `!python -m pytest -q` after the setup cell.

## 7. Web app (bonus)

The web app (Gradio) can be started in two ways. Neither puts anything online.

### Option A: in Colab (notebook 08)
1. Open `notebooks/08_Web_App.ipynb` from the README badge. Choose **Runtime → Change runtime type → T4 GPU**; a CPU works too, but the AI summary is slower.
2. At the top, choose how to get the app data:
   - default: build it in the session (~15–20 min, mostly loading CC-News);
   - `COLLECTION = "bbc"`: no download, ~3–5 min, but no dates for the chat;
   - `UPLOAD_SAVED_BUILD = True`: upload a `newsbot_app.zip` you saved earlier, a few minutes.
3. **Runtime → Run all**, and choose `BBC News Train.csv` when asked.
4. The app appears in the output of section 2, through Colab's private connection (`share=False`, no public link). It runs until the session ends. To stop it earlier, uncomment the cell in section 4.
5. Optional: `DOWNLOAD_BUILD = True` downloads the app data as `newsbot_app.zip`. Upload it next time in Colab, or unzip it into `data/models/` on your computer to skip the build there.

### Option B: on your own computer
Runs at http://127.0.0.1:7860. No GPU needed.

**What you need:** Python 3.10–3.12, about 6 GB of free disk space (the libraries plus ~2.5 GB of models, downloaded once) and 8 GB of RAM (16 GB is more comfortable).

**1. Install (once).** Windows, in a terminal (PowerShell or Command Prompt):
```
cd "C:\Rich_Fox_-_AI-Portfolio\Natural Language Processing\ITAI2373-NewsBot-Final"
py -3.12 -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m spacy download en_core_web_sm
```
On macOS/Linux: `python3 -m venv .venv`, `source .venv/bin/activate`, then the same two install lines. Put `BBC News Train.csv` in `data/raw/`.

**2. Build the app data (once, ~15–25 min on a laptop).**
```
python -m app.build_data
```
This trains the classifier and topic model on BBC News. It then loads 2,000 English CC-News articles (2015–2017) for the chat, scores and encodes them, builds the knowledge graph, and saves everything to `data/models/newsbot_app/` (git ignores this folder).
- Faster, no download: `python -m app.build_data --collection bbc` (~3–5 min). The chat then answers about the BBC articles, which have no dates, so questions like "this week" don't apply.
- Smaller: `--articles 1000`.
- Or build it in Colab (GPU): run `!python -m app.build_data` after the setup cell, then `!cd data/models && zip -r /content/newsbot_app.zip newsbot_app`. Download the zip and unzip it into `data/models/` on your computer.

**3. Start the app.**
```
python -m app.web
```
Your browser opens http://127.0.0.1:7860 (if it doesn't, open that address yourself). Startup takes ~20–40 s. Stop the app with Ctrl+C. On Windows you can instead **double-click `run_app.bat`**: it uses `.venv`, builds the app data the first time, then starts the app.

Options: `--port 8000`, `--cpu` (ignore a GPU), `--no-browser`, `--folder` (another saved build).

**Speed without a GPU** (estimated for a typical laptop; notebook 07 measured Colab's 2-core CPU):

| | Time |
|---|---|
| Category, tone, topics, names, similar articles, chat answers | under 1 s |
| Emotions | ~0.5 s (first use downloads 330 MB) |
| Translation (Spanish/German/Italian articles) | ~4–8 s (first use downloads 300 MB per language) |
| AI summary (BART) - optional tick box | ~8–15 s (first use downloads 1.6 GB) |
| Summary without the tick box (key sentences) | instant |

**Troubleshooting**
- *"No saved NewsBot in data/models/newsbot_app"*: run step 2 first.
- *"BBC training data not found"*: put `BBC News Train.csv` in `data/raw/`.
- *Port already in use*: `python -m app.web --port 7861`.
- *Windows: "blocked by your organization's Device Guard policy" or "DLL load failed … An Application Control policy has blocked this file"*: on a personal Windows 11 PC this is usually **Smart App Control**. It blocks unsigned files that Python packages contain (pip.exe, SciPy, PyTorch).
  - Check it in **Windows Security → App & browser control → Smart App Control settings**. Turning it off fixes this, but Windows only lets you turn it back on by resetting Windows. Defender antivirus keeps running.
  - If it's already off, a connected work or school account may be applying the policy (**Settings → Accounts → Access work or school**). On a work PC, ask IT rather than changing anything.
  - `python -m pip install …` works where the `pip.exe` launcher is blocked.
- *Python 3.13/3.14 only*: install 3.12 alongside it (`py install 3.12`, then `py -3.12 -m venv .venv`). Some libraries may not have ready-made Windows packages for the newest Python yet.
- *A warning about symlinks on Windows* (from the model download cache) is harmless. The models just take a little more disk space.
