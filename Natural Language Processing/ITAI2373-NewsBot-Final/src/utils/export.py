"""
Report export - "Export Capabilities: Generate reports and visualizations on demand".
"""

import json
from datetime import datetime

import numpy as np

from config import settings


def _json_default(obj):
    if isinstance(obj, (np.integer, np.floating)):
        return obj.item()
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    return str(obj)


def export_json(results: dict, name: str = "analysis") -> str:
    """Save analysis results to data/results/<name>_<timestamp>.json; returns the path."""
    settings.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = settings.RESULTS_DIR / f"{name}_{datetime.now():%Y%m%d_%H%M%S}.json"
    path.write_text(json.dumps(results, indent=2, default=_json_default), encoding="utf-8")
    return str(path)


def export_markdown_report(results: dict, name: str = "report") -> str:
    """TODO: Turn an insights report into a readable Markdown file (headings,
    bullet insights, links to saved charts)."""
    raise NotImplementedError("TODO: markdown report")
