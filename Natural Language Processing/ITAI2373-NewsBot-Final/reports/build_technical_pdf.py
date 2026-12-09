"""
Build reports/FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf from
docs/technical_documentation.md + docs/api_reference.md (appendix).

    python reports/build_technical_pdf.py

Needs pandoc and Playwright (pip install playwright; playwright install chromium,
or an installed Chrome). Links to other repo files point to GitHub in the PDF.
"""
import re, subprocess, datetime
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
GH = "https://github.com/rfox7/Rich_Fox_-_AI-Portfolio/blob/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final/"
OUT = ROOT / "reports" / "FP_TechnicalDoc_RichFox_SanchezFox_ITAI2373.pdf"

def fix_links(md, base):
    # relative links -> GitHub; links between the two included docs -> in-PDF anchors
    def sub(m):
        text, url = m.group(1), m.group(2)
        if re.match(r"(https?:|mailto:|#)", url):
            return m.group(0)
        if url.startswith("api_reference.md"):
            return f"[{text}](#appendix-a)"
        if url.startswith("technical_documentation.md"):
            return f"[{text}](#top)"
        target = (base / url).resolve().relative_to(ROOT).as_posix().replace(" ", "%20")
        return f"[{text}]({GH}{target})"
    return re.sub(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)", sub, md)

tech = (ROOT / "docs/technical_documentation.md").read_text(encoding="utf-8")
api = (ROOT / "docs/api_reference.md").read_text(encoding="utf-8")
tech = fix_links(tech, ROOT / "docs")
api = fix_links(api, ROOT / "docs")
# drop the doc titles (the cover has the title); the API reference becomes the appendix
tech = re.sub(r"^# .*\n", "", tech, count=1)
tech = re.sub(r"^> Also submitted as.*\n(> .*\n)*", "", tech, count=1, flags=re.M)
api = re.sub(r"^# .*\n", "# Appendix A – API Reference {#appendix-a}\n", api, count=1)
# API sections become level-2 under the appendix
api = re.sub(r"^(## .*)$", r"\1 {.unlisted}", api, flags=re.M)
d = datetime.date.today()
today = f"{d:%B} {d.day}, {d.year}"
cover = f"""---
title: "NewsBot Intelligence System 2.0"
subtitle: "Technical Documentation"
author:
  - "ITAI 2373 – Natural Language Processing · Final Project"
  - "Team SanchezFox: Sergio Sanchez & Richard Fox"
date: "Houston City College · {today}"
abstract: "Code and notebooks: [github.com/rfox7/Rich_Fox_-_AI-Portfolio](https://github.com/rfox7/Rich_Fox_-_AI-Portfolio/tree/main/Natural%20Language%20Processing/ITAI2373-NewsBot-Final) (folder *Natural Language Processing/ITAI2373-NewsBot-Final*). Appendix A is the API reference."
---

"""
def list_blank_lines(text):
    """pandoc needs a blank line before a list (GitHub doesn't): add one outside code blocks."""
    out, code = [], False
    for line in text.split("\n"):
        if line.startswith("```"):
            code = not code
        is_item = bool(re.match(r"\s*([-*]|\d+\.)\s", line))
        if (not code and is_item and out and out[-1].strip()
                and not re.match(r"\s*([-*]|\d+\.)\s", out[-1]) and not out[-1].startswith(("|", "    ", "  "))):
            out.append("")
        out.append(line)
    return "\n".join(out)

tech, api = list_blank_lines(tech), list_blank_lines(api)
md = cover + tech + "\n\n<div class=\"page-break\"></div>\n\n" + api
import tempfile
WORK = Path(tempfile.mkdtemp())
src = WORK / "doc.md"; src.write_text(md, encoding="utf-8")
css = WORK / "style.css"
css.write_text("""

html { font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif; font-size: 10pt; line-height: 1.4; color: #1a1a1a; }
body { max-width: none; margin: 0; padding: 0; }
header#title-block-header { text-align: center; padding-top: 2.6in; page-break-after: always; }
p.author { font-size: 11.5pt; margin: 4px 0; } p.date { font-size: 11pt; color: #444; margin-top: 10px; }
div.abstract { margin: 0.5in auto 0; max-width: 5.6in; font-size: 9.5pt; color: #444; text-align: center; }
div.abstract-title { display: none; }
h1.title { font-size: 28pt; margin-bottom: 0.1in; color: #13315c; }
p.subtitle { font-size: 16pt; color: #444; margin-top: 0; }
.cover-meta { text-align: center; font-size: 11pt; page-break-after: always; margin-top: 0.3in; }
.cover-meta a { word-break: break-all; }
nav#TOC { page-break-after: always; }
nav#TOC::before { content: "Contents"; font-size: 16pt; font-weight: bold; color: #13315c; display: block; margin-bottom: 8px; }
nav#TOC ul { list-style: none; padding-left: 1.1em; margin: 0; }
nav#TOC > ul { padding-left: 0; }
nav#TOC li { margin: 2px 0; }
nav#TOC a { color: #1a1a1a; text-decoration: none; }
h1 { font-size: 17pt; color: #13315c; border-bottom: 2px solid #13315c; padding-bottom: 3px; margin-top: 18px; }
h2 { font-size: 13.5pt; color: #13315c; margin-top: 16px; page-break-after: avoid; }
h3 { font-size: 11.5pt; color: #333; margin-top: 12px; page-break-after: avoid; }
h1, h2, h3 { break-after: avoid; }
a { color: #1f5fa8; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 8.3pt; table-layout: auto; }
th, td { border: 1px solid #c9ced6; padding: 3px 5px; vertical-align: top; text-align: left; overflow-wrap: break-word; word-break: normal; hyphens: auto; }
th { background: #e8eef6; }
tr { page-break-inside: avoid; }
code { font-family: "DejaVu Sans Mono", monospace; font-size: 8.4pt; background: #f2f4f7; padding: 0 2px; border-radius: 2px; overflow-wrap: anywhere; }
pre { background: #f6f8fa; border: 1px solid #dde2e8; padding: 6px 8px; font-size: 7.8pt; line-height: 1.25; white-space: pre; overflow: hidden; page-break-inside: avoid; }
pre code { background: none; padding: 0; font-size: inherit; overflow-wrap: normal; }
blockquote { border-left: 3px solid #c9ced6; margin: 6px 0; padding: 2px 10px; color: #444; }
ul, ol { margin: 4px 0 6px; padding-left: 1.4em; }
li { margin: 1px 0; }
hr { border: none; border-top: 1px solid #dde2e8; margin: 12px 0; }
.page-break { page-break-after: always; }
""")
html = WORK / "doc.html"
subprocess.run(["pandoc", str(src), "-f", "markdown+pipe_tables+raw_html-implicit_figures", "-t", "html5",
                "-s", "--toc", "--toc-depth=3", "--columns=100000", "--css", str(css), "--embed-resources",
                "--metadata", "lang=en", "--metadata", "pagetitle=NewsBot 2.0 Technical Documentation",
                "-o", str(html)], check=True)
OUT.parent.mkdir(exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    import shutil
    chrome = shutil.which("google-chrome") or shutil.which("chromium")
    browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
    page = browser.new_page()
    page.goto(html.as_uri(), wait_until="load")
    page.pdf(path=str(OUT), format="Letter", print_background=True, display_header_footer=True,
             header_template="<span></span>",
             footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#666;">'
                             'NewsBot 2.0 – Technical Documentation · <span class="pageNumber"></span> / '
                             '<span class="totalPages"></span></div>',
             margin={"top": "0.6in", "bottom": "0.7in", "left": "0.6in", "right": "0.6in"})
    browser.close()
print(OUT, OUT.stat().st_size)
