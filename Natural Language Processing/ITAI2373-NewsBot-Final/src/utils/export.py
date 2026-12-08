"""
Report export - "Export Capabilities: Generate reports and visualizations on demand".

    export_json(results, name)            -> data/results/<name>_<timestamp>.json
    export_markdown_report(report, name)  -> data/results/<name>.md  (readable report)
    export_csv(table, name)               -> data/results/<name>.csv
"""

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from config import settings


def _json_default(obj):
    if isinstance(obj, (np.integer, np.floating)):
        return obj.item()
    if isinstance(obj, np.bool_):
        return bool(obj)
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, (pd.Timestamp, datetime)):
        return obj.isoformat()
    if isinstance(obj, Path):
        return str(obj)
    return str(obj)


def _results_dir(folder=None) -> Path:
    folder = Path(folder or settings.RESULTS_DIR)
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def export_json(results: dict, name: str = "analysis", folder=None) -> str:
    """Save analysis results to data/results/<name>_<timestamp>.json; returns the path."""
    path = _results_dir(folder) / f"{name}_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(results, indent=2, default=_json_default), encoding="utf-8")
    return str(path)


def export_csv(table, name: str = "results", folder=None) -> str:
    """Save a table (DataFrame or list of dicts) to data/results/<name>.csv; returns the path."""
    df = table if isinstance(table, pd.DataFrame) else pd.DataFrame(table)
    path = _results_dir(folder) / f"{name}.csv"
    df.to_csv(path, index=False)
    return str(path)


# ---------------------------------------------------------------------------
# Markdown
# ---------------------------------------------------------------------------
def _cell(value) -> str:
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return ""
    if isinstance(value, float):
        return f"{value:.3f}".rstrip("0").rstrip(".") if abs(value) < 1000 else f"{value:,.0f}"
    if isinstance(value, dict):
        return ", ".join(f"{k}: {_cell(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return ", ".join(_cell(v) for v in value)
    return str(value).replace("|", "\\|").replace("\n", " ")


def _table(rows, columns=None) -> list:
    """Markdown table from a list of dicts."""
    if not rows:
        return []
    columns = columns or list(dict.fromkeys(k for r in rows for k in r))
    lines = ["| " + " | ".join(str(c).replace("_", " ") for c in columns) + " |",
             "|" + "---|" * len(columns)]
    lines += ["| " + " | ".join(_cell(r.get(c)) for c in columns) + " |" for r in rows]
    return lines + [""]


def _key_value_table(d: dict) -> list:
    return _table([{"item": k.replace("_", " "), "value": v} for k, v in d.items()], ["item", "value"])


def _pct(x) -> str:
    return f"{x:.0%}" if isinstance(x, (int, float)) else str(x)


def report_to_markdown(report: dict) -> str:
    """Turn an insights report (NewsBot2System.generate_insights_report) into Markdown.

    Known sections get headings, tables and bullet lists; any other section is
    written as a simple table or list, so nothing is lost.
    """
    lines = [f"# {report.get('title', 'NewsBot 2.0 report')}", ""]
    meta = [f"Generated {report['generated']}" if report.get("generated") else None,
            f"type: {report['report_type']}" if report.get("report_type") else None]
    meta = [m for m in meta if m]
    if meta:
        lines += ["*" + " · ".join(meta) + "*", ""]

    if report.get("note"):
        lines += [f"> {report['note']}", ""]
    done = {"title", "generated", "report_type", "saved_to", "note"}

    if report.get("overview"):
        lines += ["## Overview", ""] + _key_value_table(report["overview"])
        done.add("overview")

    if "insights" in report:
        lines += ["## Key insights", ""]
        lines += [f"- {i}" for i in report["insights"]] or ["- (none)"]
        lines.append("")
        done.add("insights")

    if report.get("categories"):
        rows = [{"category": c, "articles": v["articles"], "share": _pct(v["share"])}
                for c, v in report["categories"].items()]
        lines += ["## Categories", ""] + _table(rows)
        done.add("categories")

    if report.get("sentiment"):
        s = report["sentiment"]
        lines += ["## Sentiment", ""]
        if "average_tone" in s:
            lines.append(f"- Average tone: **{s['average_tone']:+.3f}** (−1 very negative … +1 very positive)")
        if s.get("labels"):
            lines.append("- Articles: " + ", ".join(f"{k} {_pct(v)}" for k, v in s["labels"].items()))
        lines.append("")
        if s.get("by_category"):
            lines += ["**Tone by category**", ""] + _table(
                [{"category": k, "average tone": v} for k, v in s["by_category"].items()])
        if s.get("by_month"):
            lines += ["**Tone by month**", ""] + _table(
                [{"month": k, "average tone": v} for k, v in s["by_month"].items()])
        done.add("sentiment")

    if report.get("topics"):
        rows = [{**t, "share": _pct(t.get("share"))} for t in report["topics"]]
        lines += ["## Topics", "", "Share = articles whose main topic it is.", ""] + _table(rows)
        done.add("topics")

    if report.get("top_entities"):
        lines += ["## Most-mentioned names", ""] + _table(report["top_entities"])
        done.add("top_entities")

    if report.get("batch"):
        b = dict(report["batch"])
        examples = b.pop("examples", None)
        lines += ["## Analyzed batch", ""] + _key_value_table(b)
        if examples:
            lines += ["**First articles**", ""] + _table(examples)
        done.add("batch")

    if report.get("charts"):
        lines += ["## Charts", ""]
        for label, file in report["charts"].items():
            lines += [f"**{label.replace('_', ' ').capitalize()}**", "", f"![{label}]({file})", ""]
        done.add("charts")

    for key, value in report.items():          # anything else
        if key in done or value in (None, {}, []):
            continue
        lines += [f"## {key.replace('_', ' ').capitalize()}", ""]
        if isinstance(value, dict):
            lines += _key_value_table(value)
        elif isinstance(value, list) and value and isinstance(value[0], dict):
            lines += _table(value)
        elif isinstance(value, list):
            lines += [f"- {_cell(v)}" for v in value] + [""]
        else:
            lines += [_cell(value), ""]
    return "\n".join(lines).rstrip() + "\n"


def export_markdown_report(results: dict, name: str = "report", folder=None) -> str:
    """Save an insights report as a readable Markdown file, data/results/<name>.md.

    Headings per section, bullet-point insights, tables, and links to the charts
    saved next to it (data/results/). Returns the path.
    """
    path = _results_dir(folder) / f"{name}.md"
    path.write_text(report_to_markdown(results), encoding="utf-8")
    return str(path)
