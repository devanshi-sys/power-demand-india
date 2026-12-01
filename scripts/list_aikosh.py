"""List the AIKOSH 'Peak Demand and Peak Met - <Month YYYY>' dataset pages that exist.
Public pages only, one request per second. Writes data/raw/aikosh/datasets.csv."""
import csv, time, requests
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/130 Safari/537.36"}
MONTHS = ["january","february","march","april","may","june","july","august","september","october","november","december"]
BASE = "https://aikosh.indiaai.gov.in/home/datasets/details/{}.html"
rows = []
for year in range(2016, 2027):
    for mi, m in enumerate(MONTHS, 1):
        if (year, mi) < (2016, 4) or (year, mi) > (2026, 11):
            continue
        found = None
        for suffix in ["", "_1", "_2"]:
            slug = f"{m}_{year}_peak_demand_and_peak_met{suffix}"
            html = requests.get(BASE.format(slug), headers=UA, timeout=30).text
            time.sleep(1)
            title = html.split("<title>", 1)[1].split("<", 1)[0] if "<title>" in html else ""
            if title and "No data found" not in title:
                found = (slug, title.strip()); break
        rows.append(dict(year=year, month=mi, slug=found[0] if found else "", title=found[1] if found else "",
                         url=BASE.format(found[0]) if found else ""))
        print(year, mi, found[1] if found else "-", flush=True)
with open(ROOT / "data/raw/aikosh/datasets.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("found", sum(bool(r["slug"]) for r in rows), "of", len(rows))
