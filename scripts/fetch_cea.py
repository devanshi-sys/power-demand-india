"""Download CEA 'Power Supply Position - Peak' monthly PDFs (Jan 2013 .. Oct 2026).

The link list (data/raw/cea_psp_peak_links.csv) was read from CEA's public archive page
(cea.nic.in > Reports > Power Supply Position - Peak > Archive > All Months).
One file at a time with a pause; already-downloaded files are skipped.

Run:  .venv/Scripts/python scripts/fetch_cea.py
"""
import csv
import time
from datetime import datetime
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "raw" / "cea_peak"
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    rows = list(csv.DictReader(open(ROOT / "data" / "raw" / "cea_psp_peak_links.csv", encoding="utf-8-sig")))
    bad, missing = [], []
    for r in rows:
        month = datetime.strptime(r["month"], "%b-%Y")
        path = OUT / f"cea_peak_{month:%Y_%m}.pdf"
        listed_kb = float(r["size"].strip("() KB").replace(",", "") or 0)
        if not listed_kb:  # the archive lists the month but has no file for it
            missing.append(r["month"])
            print(f"{r['month']}  no file in CEA archive (MISSING)", flush=True)
            continue
        if not path.exists():
            resp = requests.get(r["url"], headers=UA, timeout=120)
            resp.raise_for_status()
            path.write_bytes(resp.content)
            time.sleep(2)
        data = path.read_bytes()
        ok = data[:5] == b"%PDF-" and abs(len(data) / 1024 - listed_kb) <= max(2.0, 0.02 * listed_kb)
        if not ok:
            bad.append((r["month"], len(data), listed_kb))
        print(f"{r['month']}  {len(data) / 1024:8.1f} KB  listed {listed_kb:8.2f} KB  {'ok' if ok else 'CHECK'}", flush=True)
    print(f"\n{len(rows) - len(bad) - len(missing)}/{len(rows)} files ok; missing in CEA archive: {missing}"
          + (f"; check: {bad}" if bad else ""))


if __name__ == "__main__":
    main()
