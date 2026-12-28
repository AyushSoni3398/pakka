import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.guard import first_pass, judge
from pakka.schema import FIELDS, GST, normalise

parser = argparse.ArgumentParser(description="What Pakka does with pages it was not built for.")
parser.add_argument("--data", default="data/odd/pages.json")
parser.add_argument("--readings", default="results/odd/readings.jsonl")
parser.add_argument("--out", default="results/odd/report.md")
args = parser.parse_args()

limit = json.loads(Path("results/thresholds.json").read_text())[GST]
records = {r["id"]: r for r in map(json.loads, Path(args.readings).read_text().splitlines())}
table, wrong_list = {}, []
for page in json.loads(Path(args.data).read_text()):
    row = table.setdefault(page["condition"], dict.fromkeys(("pages", "read", "raw", "raw_wrong", "accepted", "wrong"), 0))
    row["pages"] += 1
    if page["id"] not in records:
        continue
    row["read"] += 1
    record = records[page["id"]]
    truths = [page["truth"]] + ([page["other_truth"]] if "other_truth" in page else [])
    truths = [{f: normalise(f, t[f], GST) for f in FIELDS[GST]} for t in truths]
    raw = first_pass(record)[0] or {}
    kept = {f: v["value"] for f, v in judge(record, limit)["fields"].items() if v["status"] == "accept"}
    for name, values in (("raw", raw), ("accepted", kept)):
        given = {f: v for f, v in values.items() if v is not None}
        best = min(truths, key=lambda t: sum(v != t[f] for f, v in given.items()))
        bad = {f: v for f, v in given.items() if v != best[f]}
        row[name] += len(given)
        row["raw_wrong" if name == "raw" else "wrong"] += len(bad)
        if name == "accepted":
            wrong_list += [f"- {page['id']}: {f} accepted as {v}, the page says {best[f]}" for f, v in bad.items()]
lines = ["| Page | Patram alone: wrong | Pakka: wrong among accepted |", "|---|---|---|"]
total = dict.fromkeys(("raw", "raw_wrong", "accepted", "wrong"), 0)
for kind, r in table.items():
    lines.append(f"| {kind.replace('_', ' ')} | {r['raw_wrong']} of {r['raw']} | {r['wrong']} of {r['accepted']} |")
    total = {k: total[k] + r[k] for k in total}
lines.append(f"| All {sum(r['read'] for r in table.values())} pages | {total['raw_wrong']} of {total['raw']} | {total['wrong']} of {total['accepted']} |")
text = "\n".join(lines + ["", "Wrong values that were accepted:", ""] + (wrong_list or ["none"])) + "\n"
Path(args.out).write_text(text)
print(text)
