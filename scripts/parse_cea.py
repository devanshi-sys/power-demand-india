"""Extract the state table from every CEA 'Power Supply Position - Peak' PDF.

Each data row in the PDF text is:  <Hindi name> / <English name>  followed by 8 numbers:
  this month:   peak demand (MW), peak met (MW), surplus(+)/deficit(-) (MW), %
  FY to date:   peak demand (MW), peak met (MW), surplus/deficit (MW), %
The printed sign of the surplus/deficit changed over the years (2013: shortage negative;
2026: shortage positive), so the clean layer recomputes shortage = demand - met and only uses
the printed value as a cross-check.

Output: data/processed/cea_peak_rows.parquet (one row per entity per month, names as printed).
Run:    .venv/Scripts/python scripts/parse_cea.py
"""
import re
from datetime import date
from pathlib import Path

import pandas as pd
import pymupdf

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data" / "raw" / "cea_peak"
OUT = ROOT / "data" / "processed"

NUM = re.compile(r"^-?\(?-?[\d,]+(\.\d+)?\)?$")
COLS = ["demand_mw", "met_mw", "printed_gap_mw", "printed_gap_pct",
        "fy_demand_mw", "fy_met_mw", "fy_printed_gap_mw", "fy_printed_gap_pct"]


def to_num(tok: str) -> float:
    tok = tok.replace(",", "").replace("(", "-").replace(")", "").replace("--", "-")
    return float(tok)


def english_name(lines: list[str], i: int) -> tuple[str | None, int]:
    """If line i (possibly joined with i+1) is a 'Hindi / English' label, return (English, next index)."""
    line = lines[i].strip()
    if "/" not in line:
        return None, i + 1
    tail = line.rsplit("/", 1)[1].strip()
    nxt = i + 1
    if not tail and nxt < len(lines):          # label wrapped: 'Hindi /' then 'English' on the next line
        tail, nxt = lines[nxt].strip(), nxt + 1
    # English name wrapped mid-way ('Dadra &' / 'Nagar Haveli'): join text lines until the numbers start
    while (nxt < len(lines) and len(tail) < 60 and "/" not in lines[nxt]
           and re.search(r"[A-Za-z]", lines[nxt]) and not NUM.match(lines[nxt].strip())):
        tail, nxt = f"{tail} {lines[nxt].strip()}", nxt + 1
    if not re.search(r"[A-Za-z]{2}", tail) or NUM.match(tail):
        return None, i + 1
    return tail, nxt


def parse_pdf(path: Path) -> list[dict]:
    year, month = map(int, path.stem.split("_")[-2:])
    text = "\n".join(page.get_text() for page in pymupdf.open(path))
    lines = [l for l in text.splitlines() if l.strip()]
    rows, i = [], 0
    while i < len(lines):
        name, j = english_name(lines, i)
        if name:
            # 8 numbers normally; April reports have only 4 (FY to date = the month itself)
            for width in (8, 4):
                nums = [l.strip() for l in lines[j:j + width]]
                if len(nums) == width and all(NUM.match(n) for n in nums):
                    vals = [to_num(v) for v in nums]
                    if width == 4:
                        vals += vals
                    rows.append(dict(month=date(year, month, 1), name_raw=name, layout=width,
                                     **dict(zip(COLS, vals)), file=path.name))
                    i = j + width
                    break
            else:
                i += 1
            continue
        i += 1
    return rows


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    files = sorted(SRC.glob("cea_peak_*.pdf"))
    all_rows, counts = [], []
    for f in files:
        rows = parse_pdf(f)
        counts.append((f.stem, len(rows)))
        all_rows += rows
    df = pd.DataFrame(all_rows)
    df.to_parquet(OUT / "cea_peak_rows.parquet", index=False)
    c = pd.Series(dict(counts))
    print(f"{len(files)} PDFs -> {len(df):,} rows; rows per file: min {c.min()} ({c.idxmin()}), "
          f"max {c.max()} ({c.idxmax()}), median {c.median():.0f}")
    print(f"{df.name_raw.nunique()} distinct printed names")


if __name__ == "__main__":
    main()
