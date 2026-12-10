"""
NewsBot 2.0 - local web app (Gradio). Runs on your own computer; nothing is put online.

    python -m app.build_data      # once: train + prepare the news collection (see that file)
    python -m app.web             # then open http://127.0.0.1:7860

Tabs:
    Analyze  - paste an article (English, Spanish, German or Italian): language, English
               translation, category, tone, emotion, topics, summary, names, relationships,
               similar articles, background, insights.
    Chat     - ask about the news collection ("Show me positive tech news from this week").
    Explore  - group the collection into similar stories; find gaps in a topic's coverage.
    About    - what's loaded and how fast each part is on this computer.

Works without a GPU. The slow parts are optional: the AI summary (BART, ~10-15 s per
article on a laptop CPU) and translation (~5 s, only for articles not in English).
The first time, the models download (~2.5 GB in total, only once).
"""

import argparse
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

import pandas as pd  # noqa: E402

from config import settings  # noqa: E402

LANGUAGE_NAMES = {"en": "English", "es": "Spanish", "de": "German", "it": "Italian",
                  "fr": "French", "pt": "Portuguese", "nl": "Dutch"}

EXAMPLE_ARTICLES = [
    ["Houston Astros Rally in the Ninth Inning for Dramatic Postseason Victory",
     "The Houston Astros scored three runs with two outs in the bottom of the ninth inning to secure a "
     "5-4 win over the New York Yankees on Tuesday night. Manager Dusty Baker praised Jose Altuve, whose "
     "two-run double tied the game. The series now moves to New York, where the Yankees will try to even it."],
    ["Bank of England raises interest rates for the first time in a decade",
     "The Bank of England has raised interest rates from 0.25% to 0.5%, the first increase in more than "
     "ten years. Governor Mark Carney said the rise was needed to bring inflation back towards the 2% target. "
     "Economists warned that households with variable-rate mortgages will feel the change quickly, while "
     "savers welcomed the news. The pound fell against the dollar after the announcement."],
    ["La OPEP cumplió su promesa de reducir la oferta",
     "Los precios del petróleo suben en los mercados internacionales, después de que la Organización de "
     "Países Exportadores de Petróleo (OPEP) cumpliera en enero con más del 90 por ciento de los recortes "
     "de suministro comprometidos en un acuerdo global. El crudo WTI sube un 1,79 por ciento, hasta 53,95 "
     "dólares el barril en Nueva York, mientras que en Londres el Brent avanza un 1,85 por ciento."],
]

EXAMPLE_QUESTIONS = [
    "What can you do?",
    "Show me positive tech news from this week",
    "What about last month?",
    "Only the negative ones",
    "Who is connected to Angela Merkel?",
    "Summarize news about the refugee crisis",
    "Compare Donald Trump and Hillary Clinton coverage",
    "Is politics more negative than sport?",
]


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def load_bot(folder=None, device=None):
    """The saved NewsBot from app/build_data.py (trained classifier, collection, graph)."""
    from src.newsbot_system import NewsBot2System
    return NewsBot2System.load(folder, device=device)


# ---------------------------------------------------------------------------
# Formatting helpers (plain functions, so they can be tested without a browser)
# ---------------------------------------------------------------------------
def _lang_name(code):
    return LANGUAGE_NAMES.get(code, code or "unknown")


def _overview_md(r) -> str:
    lang = r.get("language") or {}
    code = lang.get("language")
    conf = lang.get("confidence")
    lines = [f"**Language:** {_lang_name(code)}"
             + (f" ({conf:.0%} sure)" if isinstance(conf, (int, float)) else "")
             + (" - analyzed in English translation" if r.get("translation") else "")]
    c = r.get("classification") or {}
    if c:
        lines.append(f"**Category:** {c['category']} ({c['confidence']:.0%} confident)"
                     + (" - ⚠️ low confidence, best guess" if c.get("needs_review") else ""))
    s = r.get("sentiment") or {}
    if s:
        lines.append(f"**Tone:** {s['sentiment_label']} (score {s['compound']:+.2f}, "
                     f"from −1 very negative to +1 very positive)")
    e = r.get("emotions") or {}
    if e.get("dominant_non_neutral"):
        lines.append(f"**Emotion:** {e['dominant_non_neutral']} (most of the text reads as "
                     f"{e.get('dominant_emotion', 'neutral')})")
    topics = r.get("topics") or []
    if topics:
        lines.append("**Topics:** " + ", ".join(f"{t['name']} ({t['share']:.0%})" for t in topics))
    lines.append(f"*Took {r.get('total_seconds', 0):.1f} s*")
    if r.get("errors"):
        lines.append("⚠️ Steps that failed: " + ", ".join(f"{k} ({v})" for k, v in r["errors"].items()))
    return "\n\n".join(lines)


def _summary_md(r) -> str:
    if not r.get("summary"):
        return "*No summary (the article is empty).*"
    method = {"bart": "AI summary (BART)", "extractive": "key sentences from the article"}.get(
        r.get("summary_method"), r.get("summary_method") or "")
    out = []
    if r.get("headline"):
        out.append(f"### {r['headline']}")
    out.append(r["summary"])
    out.append(f"*{method}*")
    return "\n\n".join(out)


def _details_md(r) -> str:
    out = []
    rels = r.get("relationships") or []
    if rels:
        out.append("**Who did what**")
        out += [f"- {x['source']} → *{x['relation']}* → {x['target']}" for x in rels[:6]]
    sim = r.get("similar_articles") or []
    if sim:
        out.append("\n**Similar articles in the collection**")
        out += [f"- {a.get('title', '')} ({a.get('source') or ''}"
                + (f", {pd.Timestamp(a['date']):%Y-%m-%d}" if a.get("date") is not None
                   and pd.notna(a.get("date")) else "")
                + f"; match {a['score']:.2f})" for a in sim]
    ctx = r.get("cultural_context") or {}
    if ctx.get("needs_context"):
        out.append("\n**May need explaining to English readers**")
        kinds = {"GPE": "place", "LOC": "place", "FAC": "place", "NORP": "group", "ORG": "organization",
                 "PERSON": "person"}
        explanations = ctx.get("explanations") or {}
        for n in ctx["needs_context"][:6]:
            expl = f": {explanations[n['name']][:200]}…" if n["name"] in explanations else ""
            seen = n.get("english_articles")
            where = f", in {seen} English article{'s' if seen != 1 else ''}" if seen is not None else ""
            out.append(f"- **{n['name']}** ({kinds.get(n.get('label'), n.get('label', ''))}{where}){expl}")
    enh = r.get("enhancement") or {}
    backgrounds = [e for e in (enh.get("entities") or []) if e.get("wikipedia")]
    if backgrounds:
        out.append("\n**Background (Wikipedia)**")
        out += [f"- **{e['name']}**: {e['wikipedia'][:300]}…" for e in backgrounds[:3]]
    return "\n".join(out) or "*Nothing extra found.*"


def _insights_md(r) -> str:
    return "\n".join(f"- {i}" for i in r.get("insights") or []) or "*No insights.*"


def _highlighted(r):
    """Names marked in the (English) text, for gr.HighlightedText."""
    if r.get("translation"):
        text = f"{r['translation']['title']}. {r['translation']['text']}".strip(" .")
    else:
        text = r.get("_full_text", "")
    ents = [e for e in (r.get("entities") or [])
            if e.get("label") in settings.KEY_ENTITY_LABELS or e.get("label") in ("DATE", "MONEY", "NORP")]
    return {"text": text, "entities": [{"entity": e["label"], "start": e["start"], "end": e["end"]}
                                       for e in ents if e.get("end", 0) <= len(text)]}


def analyze(bot, title, content, ai_summary=False, emotions=True, background=False):
    """Run one article and return everything the Analyze tab shows."""
    title, content = (title or "").strip(), (content or "").strip()
    if not content:
        empty = "*Paste an article first.*"
        return empty, {}, "", {"text": "", "entities": []}, "", "", ""
    summarizer = bot.summarizer
    use_bart = bool(ai_summary) and summarizer is not None
    if summarizer is not None:
        summarizer.use_transformer = use_bart
    try:
        r = bot.analyze_article(title, content, emotions=emotions, enhance=background)
    finally:
        if summarizer is not None:
            summarizer.use_transformer = True
    r["_full_text"] = f"{title}. {content}".strip(" .")
    probs = (r.get("classification") or {}).get("probabilities") or {}
    translation = ""
    if r.get("translation"):
        translation = f"{r['translation']['title']}\n\n{r['translation']['text']}"
    return (_overview_md(r), {k: float(v) for k, v in probs.items()}, _summary_md(r), _highlighted(r),
            _details_md(r), _insights_md(r), translation)


def chat(bot, message, history):
    """Answer one chat message; returns the updated history (list of role/content dicts)."""
    history = list(history or [])
    message = (message or "").strip()
    if not message:
        return history, ""
    answer = bot.process_query(message)
    history += [{"role": "user", "content": message}, {"role": "assistant", "content": answer}]
    return history, ""


def new_conversation(bot):
    if bot.query_processor is not None:
        bot.query_processor.context.reset()
    return [], ""


EXAMPLE_TOPICS = ["Brexit", "refugees", "electric cars", "the Olympics", "climate change"]


def story_groups(bot, n_groups=8):
    """Similar stories grouped together (for the Explore tab), as a table."""
    if bot.search_engine is None or bot.search_engine.doc_embeddings is None:
        return pd.DataFrame({"message": ["No news collection loaded."]})
    table = bot.search_engine.cluster_similar_content(int(n_groups), n_words=5, n_examples=3)
    out = pd.DataFrame({
        "articles": table["articles"],
        "described by": table["words"],
        "example headlines": table["examples"].apply(lambda xs: " | ".join(xs)),
    })
    if "main_category" in table.columns:
        out["main subject"] = table["main_category"] + " (" + (table["category_share"] * 100).round().astype(int).astype(str) + "%)"
    if "avg_tone" in table.columns:
        out["tone"] = table["avg_tone"]
    return out


def coverage_gaps(bot, topic) -> str:
    """Gaps in the coverage of a topic (for the Explore tab), as Markdown."""
    topic = (topic or "").strip()
    if not topic:
        return "*Type a topic first.*"
    if bot.enhancer is None or bot.articles is None:
        return "*No news collection loaded.*"
    gaps = bot.enhancer.detect_information_gaps(bot.articles, topic)
    info = getattr(bot.enhancer, "last_gaps", {}) or {}
    head = f'**"{topic}"**: {info.get("articles", 0)} articles in the collection'
    if info.get("sources_covering") is not None:
        head += f' from {info["sources_covering"]} websites'
    return head + ".\n\n" + "\n".join(f"- {g}" for g in gaps) + \
        "\n\n*A gap is a hint to look closer, not proof - in a sample this size, some are chance.*"


def about_md(bot) -> str:
    info = getattr(bot, "info", {}) or {}
    lines = ["### What's loaded"]
    if bot.articles is not None:
        span = f", {info['from']} to {info['to']}" if info.get("from") else ""
        lines.append(f"- **News collection:** {len(bot.articles):,} articles{span}"
                     + (f"; \"today\" for the chat is **{info['reference_date']}**"
                        if info.get("reference_date") else ""))
        if "category" in bot.articles.columns:
            counts = bot.articles["category"].value_counts()
            lines.append("- **Categories** (predicted): " + ", ".join(f"{k} {v}" for k, v in counts.items()))
    if bot.graph is not None:
        lines.append(f"- **Knowledge graph:** {bot.graph.number_of_nodes():,} names")
    if info.get("classifier"):
        lines.append(f"- **Classifier:** {info['classifier']}, trained on BBC News "
                     "(Business, Entertainment, Politics, Sport, Tech)")
    if info.get("topics"):
        lines.append(f"- **Topics:** {', '.join(info['topics'])}")
    if info.get("saved_at"):
        lines.append(f"- Built {info['saved_at']}")
    try:
        import torch
        device = "GPU" if torch.cuda.is_available() else "CPU (no GPU)"
    except ImportError:
        device = "CPU"
    lines += ["", "### Speed on this computer", f"Running on: **{device}**.",
              "- Category, tone, topics, names, search: well under a second.",
              "- AI summary (BART): ~10-15 s per article on a laptop CPU (~1 s on a GPU). "
              "Unticked, the summary uses the article's key sentences (instant).",
              "- Translation (Spanish/German/Italian articles): ~5 s on a laptop CPU.",
              "- The first time a model is used it downloads once (BART 1.6 GB, translation 300 MB, "
              "emotions 330 MB, search 90 MB).",
              "", "### Limits",
              "- Categories are BBC's five; many news stories fit none of them, so low-confidence "
              "results are flagged.",
              "- The chat only knows the articles in the collection above (2015-2017 news by default)."]
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# The page
# ---------------------------------------------------------------------------
def build_ui(bot):
    import inspect

    import gradio as gr

    chatbot_kwargs = {"height": "70vh", "label": "NewsBot"}  # about 70% of the window height
    if "type" in inspect.signature(gr.Chatbot.__init__).parameters:
        chatbot_kwargs["type"] = "messages"     # Gradio 4/5; Gradio 6 uses messages anyway

    with gr.Blocks(title="NewsBot 2.0") as page:
        gr.Markdown("# 📰 NewsBot 2.0\nAnalyze a news article, or chat about a collection of news. "
                    "Runs on this computer.")
        with gr.Tab("Analyze an article"):
            with gr.Row():
                with gr.Column(scale=1):
                    title = gr.Textbox(label="Headline", placeholder="Article headline")
                    content = gr.Textbox(label="Article text", lines=12,
                                         placeholder="Paste the article (English, Spanish, German or Italian)")
                    with gr.Row():
                        ai_summary = gr.Checkbox(label="AI summary (BART, slower on a CPU)", value=False)
                        emotions = gr.Checkbox(label="Emotions", value=True)
                        background = gr.Checkbox(label="Wikipedia background (needs internet)", value=False)
                    run = gr.Button("Analyze", variant="primary")
                    gr.Examples(EXAMPLE_ARTICLES, inputs=[title, content])
                with gr.Column(scale=1):
                    overview = gr.Markdown()
                    probs = gr.Label(label="Category probabilities", num_top_classes=5)
                    summary = gr.Markdown()
            with gr.Row():
                names = gr.HighlightedText(label="Names in the article", combine_adjacent=True)
            with gr.Row():
                details = gr.Markdown()
                insights = gr.Markdown()
            translation = gr.Textbox(label="English translation (articles in other languages)", lines=6)
            run.click(lambda t, c, a, e, b: analyze(bot, t, c, a, e, b),
                      inputs=[title, content, ai_summary, emotions, background],
                      outputs=[overview, probs, summary, names, details, insights, translation])

        with gr.Tab("Chat about the news"):
            chatbox = gr.Chatbot(**chatbot_kwargs)
            with gr.Row():
                message = gr.Textbox(placeholder='e.g. "Show me positive tech news from this week"',
                                     show_label=False, scale=5)
                send = gr.Button("Send", variant="primary", scale=1)
                reset = gr.Button("New conversation", scale=1)
            gr.Examples([[q] for q in EXAMPLE_QUESTIONS], inputs=[message])
            send.click(lambda m, h: chat(bot, m, h), inputs=[message, chatbox], outputs=[chatbox, message])
            message.submit(lambda m, h: chat(bot, m, h), inputs=[message, chatbox], outputs=[chatbox, message])
            reset.click(lambda: new_conversation(bot), outputs=[chatbox, message])

        with gr.Tab("Explore the collection"):
            gr.Markdown("### Story groups\nSimilar articles grouped by meaning, with the words that "
                        "describe each group and its closest headlines.")
            with gr.Row():
                n_groups = gr.Slider(3, 15, value=8, step=1, label="Number of groups")
                group_btn = gr.Button("Group stories", variant="primary")
            groups = gr.Dataframe(wrap=True)
            group_btn.click(lambda n: story_groups(bot, n), inputs=[n_groups], outputs=[groups])
            gr.Markdown("### Coverage gaps\nWhat is missing from the coverage of a topic: websites, "
                        "languages or months without it, one-sided tone, names it never mentions.")
            with gr.Row():
                topic = gr.Textbox(label="Topic", placeholder="e.g. Brexit", scale=4)
                gap_btn = gr.Button("Find gaps", variant="primary", scale=1)
            gr.Examples([[t] for t in EXAMPLE_TOPICS], inputs=[topic])
            gaps_out = gr.Markdown()
            gap_btn.click(lambda t: coverage_gaps(bot, t), inputs=[topic], outputs=[gaps_out])
            topic.submit(lambda t: coverage_gaps(bot, t), inputs=[topic], outputs=[gaps_out])

        with gr.Tab("About"):
            gr.Markdown(about_md(bot))
    return page


def main(argv=None):
    parser = argparse.ArgumentParser(description="NewsBot 2.0 local web app")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--folder", default=None, help="saved NewsBot (default data/models/newsbot_app)")
    parser.add_argument("--cpu", action="store_true", help="use the CPU even if there is a GPU")
    parser.add_argument("--no-browser", action="store_true", help="don't open a browser tab")
    args = parser.parse_args(argv)

    start = time.time()
    print("Loading NewsBot...")
    try:
        bot = load_bot(args.folder, device="cpu" if args.cpu else None)
    except FileNotFoundError as err:
        sys.exit(f"{err}\nFirst run:  python -m app.build_data")
    print(f"Ready in {time.time() - start:.0f}s - opening http://127.0.0.1:{args.port}  (Ctrl+C to stop)")
    build_ui(bot).launch(server_name="127.0.0.1", server_port=args.port, share=False,
                         inbrowser=not args.no_browser)


if __name__ == "__main__":
    main()
