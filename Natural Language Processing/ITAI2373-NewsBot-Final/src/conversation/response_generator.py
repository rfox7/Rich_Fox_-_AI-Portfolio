"""
Response generation - NEW for the final project.

Course module: 12. Turns NewsBot results into a clear, friendly answer.
One template per intent; every template says plainly when nothing was found and
suggests what to try instead.
"""

HELP_TEXT = (
    "I can help you explore the news. Try:\n"
    "- \"Show me positive tech news from this week\"\n"
    "- \"Summarize politics articles from last month\"\n"
    "- \"How has the tone of business news changed?\"\n"
    "- \"Compare coverage of Apple and Google\"\n"
    "- \"Who is connected to Microsoft?\"\n"
    "Follow-ups work too: \"What about last month?\", \"Only the negative ones\". "
    "You can ask two things at once: \"Summarize tech news and compare it with business\"."
)

TIMEFRAME_WORDS = {"today": "today", "yesterday": "yesterday", "week": "this week",
                   "last_week": "last week", "month": "this month", "last_month": "last month",
                   "year": "this year", "last_year": "last year", "recent": "recently"}


def _pct(x) -> str:
    return f"{x:.0%}"


def _tone(x) -> str:
    return f"{x:+.2f}"


def describe(entities: dict, results: dict = None, noun: str = "articles") -> str:
    """'positive Tech articles about climate mentioning Apple from this week (Dec 25 - 31, 2016)'"""
    entities = entities or {}
    parts = []
    if entities.get("sentiment") and not entities.get("sentiments"):
        parts.append(entities["sentiment"])
    if entities.get("category") and not entities.get("categories"):
        parts.append(entities["category"])
    elif entities.get("categories"):
        parts.append(" and ".join(entities["categories"]))
    parts.append(noun)
    if entities.get("topic"):
        parts.append(f"about \"{entities['topic']}\"")
    if entities.get("names"):
        parts.append("mentioning " + " and ".join(entities["names"]))
    label = (results or {}).get("time_label")
    if label:
        parts.append(f"from {label}" if not label.startswith(("this", "last", "today", "yesterday", "the last"))
                     else label)
    elif entities.get("timeframe"):
        parts.append(TIMEFRAME_WORDS.get(entities["timeframe"], entities["timeframe"]))
    return " ".join(parts)


def _article_line(a: dict, show_match: bool = False) -> str:
    bits = [b for b in (a.get("source"), a.get("date"), a.get("category")) if b]
    extra = f", match {a['match']:.2f}" if show_match and a.get("match", 1) < 1 else ""
    return f"\"{a['title']}\" ({', '.join(bits)}; tone {_tone(a['tone'])}{extra})"


def _suggest(entities: dict, results: dict) -> str:
    """What to try when nothing was found."""
    tips = []
    if results.get("no_dates"):
        tips.append("these articles have no dates, so leave out the time period")
    elif entities.get("timeframe"):
        tips.append("a longer time period (e.g. \"this year\")")
    if entities.get("sentiment"):
        tips.append("without the positive/negative filter")
    if entities.get("names"):
        tips.append("a different spelling or the full name")
    if entities.get("topic"):
        tips.append("broader words for the topic")
    if entities.get("category"):
        tips.append("another category")
    if not tips:
        tips.append("different words, or type \"help\" for examples")
    return "Try " + "; or ".join(tips[:3]) + "."


class ResponseGenerator:
    """Builds the text reply for each intent."""

    def generate_response(self, results, intent: str, entities: dict) -> str:
        """One template per intent, filled with the results.

        Example for search: "I found 4 positive Tech articles from this week. Top match: ..."
        Always says when nothing was found and suggests another query.
        """
        results = results or {}
        entities = entities or {}
        action = results.get("action", intent)
        if action == "help":
            return self.help_message()
        if action == "error":
            return ("Sorry, something went wrong while answering that "
                    f"({results.get('message', 'unknown error')}). Try rephrasing, or type \"help\".")
        handler = getattr(self, f"_{action}", None)
        if handler is None:
            return self.help_message()
        return handler(results, entities)

    # ------------------------------------------------------------------
    def _search(self, r, e):
        n = r.get("count", 0)
        what = describe(e, r)
        if n == 0:
            return f"I couldn't find any {what}. {_suggest(e, r)}"
        lines = [f"I found {n:,} {what}." if n > 1 else f"I found 1 article: {what}."]
        arts = r.get("articles", [])
        if arts:
            lines.append("Top match: " + _article_line(arts[0], show_match=True))
            if len(arts) > 1:
                lines.append("Also:")
                lines += [f"  - {_article_line(a)}" for a in arts[1:]]
        return "\n".join(lines)

    def _summarize(self, r, e):
        n = r.get("count", 0)
        what = describe(e, r)
        if n == 0 or not r.get("summary"):
            return f"There are no {what} to summarize. {_suggest(e, r)}"
        how = "an AI summary" if r.get("summary_method") == "bart" else "a summary (key sentences)"
        used = r.get("used", n)
        lines = [f"Here's {how} of the top {used} of {n:,} {what}:" if n > used
                 else f"Here's {how} of {n} {what}:",
                 r["summary"],
                 "Based on: " + "; ".join(f"\"{a['title']}\"" for a in r.get("articles", []))]
        return "\n".join(lines)

    def _analyze(self, r, e):
        n = r.get("count", 0)
        what = describe(e, r)
        if n == 0:
            return f"There are no {what} to analyze. {_suggest(e, r)}"
        mood = ("positive" if r["avg_tone"] >= 0.05 else "negative" if r["avg_tone"] <= -0.05
                else "neutral")
        lines = [f"Tone of {n:,} {what}: {mood} on average ({_tone(r['avg_tone'])}) - "
                 f"{_pct(r['positive'])} positive, {_pct(r['neutral'])} neutral, "
                 f"{_pct(r['negative'])} negative."]
        if r.get("top_emotion"):
            lines.append(f"Most common emotion (apart from neutral): {r['top_emotion']}.")
        periods = r.get("by_period") or []
        if len(periods) >= 2:
            low = min(periods, key=lambda p: p["avg_tone"])
            high = max(periods, key=lambda p: p["avg_tone"])
            first, last = periods[0], periods[-1]
            change = last["avg_tone"] - first["avg_tone"]
            trend = "rose" if change > 0.03 else "fell" if change < -0.03 else "stayed about the same"
            unit = r.get("period_unit", "month")
            lines.append(f"By {unit}: tone {trend} ({_tone(first['avg_tone'])} in {first['period']} -> "
                         f"{_tone(last['avg_tone'])} in {last['period']}); lowest {low['period']} "
                         f"({_tone(low['avg_tone'])}), highest {high['period']} ({_tone(high['avg_tone'])}).")
        if n > 1:
            lines.append("Most positive: " + _article_line(r["most_positive"]))
            lines.append("Most negative: " + _article_line(r["most_negative"]))
        return "\n".join(lines)

    def _compare(self, r, e):
        sides = r.get("sides") or []
        if not sides:
            return ("To compare, name two things - for example \"Compare tech and business\", "
                    "\"Apple vs Google\" or \"this month vs last month\".")
        lines = [f"Comparing by {r.get('dimension') or 'group'}:"]
        for s in sides:
            if not s.get("count"):
                lines.append(f"- {s['label']}: no articles found.")
                continue
            line = (f"- {s['label']}: {s['count']:,} articles, average tone {_tone(s['avg_tone'])}, "
                    f"{_pct(s['positive'])} positive / {_pct(s['negative'])} negative")
            if s.get("top"):
                line += f". Example: \"{s['top']['title']}\""
            lines.append(line)
        with_data = [s for s in sides if s.get("count")]
        if len(with_data) >= 2:
            most = max(with_data, key=lambda s: s["avg_tone"])
            least = min(with_data, key=lambda s: s["avg_tone"])
            bigger = max(with_data, key=lambda s: s["count"])
            if round(most["avg_tone"], 2) == round(least["avg_tone"], 2):
                lines.append(f"They have the same average tone ({_tone(most['avg_tone'])}).")
            else:
                lines.append(f"{most['label']} is the most positive ({_tone(most['avg_tone'])}) and "
                             f"{least['label']} the least ({_tone(least['avg_tone'])}).")
            counts = sorted(s["count"] for s in with_data)
            if counts[-1] != counts[-2]:
                lines.append(f"{bigger['label']} has the most coverage.")
        elif len(with_data) < len(sides):
            lines.append(_suggest(e, r))
        return "\n".join(lines)

    def _explain(self, r, e):
        name = r.get("name")
        if not name:
            return "Who or what would you like to know about? For example: \"Who is connected to Apple?\""
        n = r.get("count", 0)
        if n == 0 and not r.get("graph_name"):
            return f"I couldn't find {name} in these articles. {_suggest(e, r)}"
        lines = []
        if n:
            line = f"{name} appears in {n:,} article{'s' if n > 1 else ''}"
            if r.get("main_category"):
                line += f", mostly {r['main_category']} ({_pct(r['main_category_share'])})"
            line += f". The tone of that coverage is {_tone(r['avg_tone'])} on average."
            lines.append(line)
        conn = r.get("connection")
        if conn:
            steps = " -> ".join(conn["path"])
            rels = [rel for s in conn["steps"] for rel in s["relations"]]
            lines.append(f"Connection: {steps}" + (f" ({', '.join(rels[:3])})" if rels else "")
                         + f", {conn['hops']} step{'s' if conn['hops'] > 1 else ''}.")
        if r.get("often_with"):
            people = []
            for o in r["often_with"]:
                rel = f" - {', '.join(o['relations'])}" if o["relations"] else ""
                people.append(f"{o['name']} ({o['articles']} article{'s' if o['articles'] != 1 else ''}{rel})")
            lines.append("Often mentioned with: " + "; ".join(people) + ".")
        if r.get("example"):
            lines.append("Example: " + _article_line(r["example"]))
        return "\n".join(lines)

    @staticmethod
    def help_message() -> str:
        """Message shown for the "help" intent or when a query isn't understood."""
        return HELP_TEXT
