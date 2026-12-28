import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.evaluate import rows_for, summary
from pakka.guard import ALL_CHECKS, judge
from pakka.schema import GST

folder = Path("results/photos")
pages = json.loads(Path("data/photos/pages.json").read_text())
records = {r["id"]: r for r in map(json.loads, (folder / "readings.jsonl").read_text().splitlines())}
limit = json.loads(Path("results/thresholds.json").read_text())[GST]
raw, ours = rows_for(pages, records, "raw"), rows_for(pages, records, ALL_CHECKS, limit)
lines = [f"{len(records)} of {len(pages)} phone photos of printed bills were read. The threshold is the one from the generated tuning pages.", "",
         "| System | Accepted without a person | Wrong among accepted | Error rate (95% range) |", "|---|---|---|---|"]
for name, rows in (("Patram alone", raw), ("Pakka", ours)):
    s = summary(rows)
    lines.append(f"| {name} | {s['accepted_share']:.1%} | {s['wrong_accepted']} of {s['accepted']} | {s['error_rate']:.2%} ({s['error_low']:.2%} to {s['error_high']:.2%}) |")
lines += ["", "| Photo | Bill | Patram alone: wrong | Pakka: wrong | Pakka: accepted | Waiting for a person |", "|---|---|---|---|---|---|"]
flags = {True: [], False: []}
for p in pages:
    if p["id"] not in records:
        continue
    verdict = judge(records[p["id"]], limit)
    flags[p["condition"] == "injection"].append(bool(verdict["injection"]))
    a, b = ([r for r in rows if r["page"] == p["id"] and r["accepted"]] for rows in (raw, ours))
    waiting = [f for f, v in verdict["fields"].items() if v["status"] == "review"]
    lines.append(f"| {p['id']} | {p['condition'].replace('_', ' ')} | {sum(not r['correct'] for r in a)} of {len(a)} | "
                 f"{sum(not r['correct'] for r in b)} | {len(b)} | {', '.join(waiting) or 'nothing'} |")
lines += ["", f"Planted instructions flagged: {sum(flags[True])} of {len(flags[True])}. Other bills flagged by mistake: {sum(flags[False])} of {len(flags[False])}.", "",
          "Wrong values that Pakka accepted:", ""]
lines += [f"- {r['page']}: {r['field']} accepted as {r['value']}, the page says {r['truth']}" for r in ours if r["accepted"] and not r["correct"]] or ["none"]
text = "\n".join(lines) + "\n"
(folder / "report.md").write_text(text)
print(text)
