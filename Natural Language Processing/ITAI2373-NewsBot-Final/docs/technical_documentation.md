# NewsBot 2.0 – Technical Documentation

> Source for `FP_TechnicalDoc_[SubmitterName]_[GroupName]_ITAI2373.pdf`.
> Required sections: architecture, API reference, installation guide, configuration manual.

## 1. Architecture Overview

TODO: diagram of how data flows through the system.

```
Article / question
      │
      ▼
data_processing ──► analysis (classifier, sentiment, NER, topics)
      │                 │
      ▼                 ▼
multilingual ──► language_models (summaries, search, enhancement)
      │                 │
      └──────► NewsBot2System ◄── conversation (intents, queries, responses)
                        │
                        ▼
                utils (charts, evaluation, export)
```

| Component | File | Course module | Purpose |
|---|---|---|---|
| Text preprocessing | `src/data_processing/text_preprocessor.py` | 2 | Clean and normalize text |
| Features | `src/data_processing/feature_extractor.py` | 3 | TF-IDF + sentiment + length features |
| Classifier | `src/analysis/classifier.py` | 7 | Category, confidence, explanation |
| Sentiment | `src/analysis/sentiment_analyzer.py` | 6 | Tone and tone over time |
| NER | `src/analysis/ner_extractor.py` | 5, 8 | Entities and relationships |
| Topics | `src/analysis/topic_modeler.py` | 9 | LDA/NMF topics and trends |
| Summaries | `src/language_models/summarizer.py` | 10 | TODO |
| Search | `src/language_models/embeddings.py` | 10 | TODO |
| Multilingual | `src/multilingual/` | 11 | TODO |
| Conversation | `src/conversation/` | 12 | TODO |

## 2. Design Decisions

TODO: why each model/library was chosen (e.g. VADER vs transformer sentiment, LDA vs NMF, BART vs extractive summaries).

## 3. Installation Guide

See [deployment_guide.md](deployment_guide.md).

## 4. Configuration Manual

All settings are in `config/settings.py`. TODO: table of the settings people are most likely to change (number of topics, confidence threshold, model names, languages).

## 5. API Reference

See [api_reference.md](api_reference.md).

## 6. Evaluation Results

TODO: metrics for every component, with charts.

## 7. Limitations and Ethics

TODO: bias in training data, translation errors, sentiment on news, privacy.
