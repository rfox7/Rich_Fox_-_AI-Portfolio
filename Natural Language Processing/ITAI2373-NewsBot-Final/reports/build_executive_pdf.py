"""
Build reports/FP_ExecutiveSummary_RichFox_SanchezFox_ITAI2373.pdf from
reports/executive_summary.md.

    python reports/build_executive_pdf.py

Needs pandoc and Playwright (pip install playwright; playwright install chromium,
or an installed Chrome).
"""
import shutil
import subprocess
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "executive_summary.md"
OUT = HERE / "FP_ExecutiveSummary_RichFox_SanchezFox_ITAI2373.pdf"

CSS = """
html { font-family: "DejaVu Sans", "Liberation Sans", Arial, sans-serif; font-size: 10pt; line-height: 1.42; color: #1a1a1a; }
body { margin: 0; padding: 0; max-width: none; }
h1 { font-size: 21pt; color: #13315c; margin: 0 0 4px; }
h2 { font-size: 13.5pt; color: #13315c; border-bottom: 2px solid #13315c; padding-bottom: 2px; margin-top: 16px; break-after: avoid; }
h3 { font-size: 11pt; color: #13315c; margin-top: 14px; break-after: avoid; }
p { margin: 5px 0; }
a { color: #1f5fa8; overflow-wrap: anywhere; }
hr { border: none; border-top: 1px solid #c9ced6; margin: 10px 0; }
ul, ol { margin: 4px 0 6px; padding-left: 1.35em; }
li { margin: 2px 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 8.6pt; }
th, td { border: 1px solid #c9ced6; padding: 3px 5px; vertical-align: top; text-align: left; overflow-wrap: break-word; }
th { background: #e8eef6; }
tr { break-inside: avoid; }
table { break-inside: avoid; }
h3#sources + ol { font-size: 8pt; color: #444; padding-left: 1.6em; }
h3#sources + ol li { margin: 1px 0; }
tbody tr:has(strong:first-child) td { }
h2#at-a-glance + ul { background: #f2f6fb; border: 1px solid #c9d6e8; border-radius: 4px; padding: 8px 10px 8px 26px; }
section.footnotes { font-size: 8pt; color: #444; }
section.footnotes hr { display: none; }
section.footnotes ol { padding-left: 1.4em; }
a.footnote-ref sup, sup { font-size: 7pt; }
"""


def main():
    work = Path(tempfile.mkdtemp())
    css = work / "style.css"
    css.write_text(CSS, encoding="utf-8")
    html = work / "summary.html"
    subprocess.run(["pandoc", str(SRC), "-f", "markdown+pipe_tables+autolink_bare_uris", "-t", "html5", "-s",
                    "--columns=100000", "--css", str(css), "--embed-resources",
                    "--metadata", "pagetitle=NewsBot 2.0 – Executive Summary", "--metadata", "lang=en",
                    "-o", str(html)], check=True)

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        chrome = shutil.which("google-chrome") or shutil.which("chromium")
        browser = p.chromium.launch(executable_path=chrome, args=["--no-sandbox"]) if chrome else p.chromium.launch()
        page = browser.new_page()
        page.goto(html.as_uri(), wait_until="load")
        page.pdf(path=str(OUT), format="Letter", print_background=True, display_header_footer=True,
                 header_template="<span></span>",
                 footer_template='<div style="font-size:8px;width:100%;text-align:center;color:#666;">'
                                 'NewsBot 2.0 – Executive Summary · Team SanchezFox · '
                                 '<span class="pageNumber"></span> / <span class="totalPages"></span></div>',
                 margin={"top": "0.6in", "bottom": "0.7in", "left": "0.65in", "right": "0.65in"})
        browser.close()
    print(OUT, OUT.stat().st_size)


if __name__ == "__main__":
    main()
