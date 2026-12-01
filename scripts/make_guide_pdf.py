"""Render a Markdown report to a styled PDF next to it (default: reports/project_guide_ste.md).

Uses the `markdown` package for HTML and headless Chrome to print the PDF.
Run:  .venv/Scripts/python scripts/make_guide_pdf.py [path/to/report.md]
"""
import re
import subprocess
import sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[1]
SRC = (ROOT / sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "reports" / "project_guide_ste.md"
HTML, PDF = SRC.with_suffix(".html"), SRC.with_suffix(".pdf")
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

# pipeline stages: (name, what, output, done?)
STAGES = [("1. Get", "CEA PDFs + weather", "raw files", True), ("2. Parse", "read PDF tables", "rows", True),
          ("3. Clean", "names, shortage", "clean table", True), ("4. Check", "11 quality checks", "11 of 11 pass", True),
          ("5. Features", "weather per month", "5,591 rows", True), ("6. Forecast", "models, backtest", "MAPE 5.7%", True),
          ("7. Present", "dashboard, memo", "betadoc", True)]
PIPELINE = '<div class="flow">' + '<div class="arrow">&rarr;</div>'.join(
    f'<div class="stage{"" if done else " open"}"><b>{n}</b><span>{w}</span><em>{o} · {"done" if done else "to do"}</em></div>'
    for n, w, o, done in STAGES) + "</div>"

CSS = """
@page { size: A4; margin: 16mm 15mm 18mm; }
body { font-family: "Segoe UI", Arial, sans-serif; color: #1e293b; font-size: 10.2pt; line-height: 1.5; }
h1 { font-size: 20pt; color: #0f172a; border-bottom: 3px solid #2563eb; padding-bottom: 6px; margin: 0 0 4px; }
h2 { font-size: 13.5pt; color: #1d4ed8; margin: 20px 0 6px; border-bottom: 1px solid #e2e8f0; padding-bottom: 3px; break-after: avoid; }
h3 { font-size: 11pt; color: #0f172a; margin: 14px 0 4px; break-after: avoid; }
p { margin: 5px 0; }
table { border-collapse: collapse; width: 100%; margin: 6px 0 10px; font-size: 9.2pt; }
tr { break-inside: avoid; }
th { background: #eff6ff; color: #1e3a8a; text-align: left; padding: 5px 7px; border: 1px solid #cbd5e1; }
td { padding: 4px 7px; border: 1px solid #e2e8f0; vertical-align: top; }
tr:nth-child(even) td { background: #f8fafc; }
td:first-child { font-weight: 600; }
code { background: #f1f5f9; padding: 0 3px; border-radius: 3px; font-size: 8.8pt; }
ol, ul { margin: 4px 0 8px; padding-left: 22px; } li { margin: 2px 0; }
.badge { display: inline-block; padding: 1px 7px; border-radius: 9px; font-size: 8.4pt; font-weight: 600; }
.done { background: #dcfce7; color: #166534; } .part { background: #fef9c3; color: #854d0e; } .todo { background: #fee2e2; color: #991b1b; }
.caution { border-left: 4px solid #d97706; background: #fffbeb; padding: 6px 10px; margin: 8px 0; }
.flow { display: flex; gap: 3px; margin: 10px 0 12px; break-inside: avoid; }
.stage { flex: 1; border: 1.5px solid #2563eb; border-radius: 7px; padding: 6px 3px; text-align: center; background: #eff6ff;
         font-size: 8.2pt; display: flex; flex-direction: column; gap: 2px; }
.stage b { color: #1e3a8a; } .stage em { color: #475569; font-style: normal; font-size: 7.8pt; }
.stage.open { border-style: dashed; border-color: #dc2626; background: #fef2f2; } .stage.open b { color: #991b1b; }
.arrow { align-self: center; color: #2563eb; font-weight: 700; }
.meta { color: #64748b; font-size: 9pt; }
"""


def badge(m: re.Match) -> str:
    text = m.group(1)
    cls = "done" if text == "Done" else "todo" if text.startswith("To do") else "part"
    return f'<td><span class="badge {cls}">{text}</span></td></tr>'


def main() -> None:
    body = markdown.markdown(SRC.read_text(encoding="utf-8"), extensions=["tables"])
    body = re.sub(r"<td>((?:Done|To do|Partly done)[^<]*)</td>\s*</tr>", badge, body)
    body = re.sub(r"<p>(CAUTION:.*?)</p>", r'<div class="caution">\1</div>', body)
    body = body.replace("<p>Date: ", '<p class="meta">Date: ', 1)
    body = re.sub(r"(<h2>\d+\. Pipeline</h2>\s*<p>.*?</p>)",
                  lambda m: '<div style="break-inside: avoid">' + m.group(1) + PIPELINE + "</div>", body, flags=re.S)
    title = re.search(r"<h1>(.*?)</h1>", body)
    title = re.sub(r"<.*?>", "", title.group(1)) if title else SRC.stem
    HTML.write_text(f'<!doctype html><html><head><meta charset="utf-8"><title>{title}</title>'
                    f"<style>{CSS}</style></head><body>{body}</body></html>", encoding="utf-8")
    subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
                    f"--print-to-pdf={PDF}", HTML.as_uri()], check=True, capture_output=True)
    print(f"Wrote {PDF.relative_to(ROOT)} ({PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
