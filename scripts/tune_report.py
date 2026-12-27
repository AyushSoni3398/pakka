import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.evaluate import ALL_CHECKS, choose_threshold, group_of, rows_for, summary

parser = argparse.ArgumentParser(description="Score the tuning pages only. Never prints anything about test pages.")
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--readings", default="results/readings.jsonl")
args = parser.parse_args()

pages = [p for p in json.loads(Path(args.data).read_text()) if p["split"] == "dev" and p["doc_type"] == "gst_bill"]
records = {r["id"]: r for r in map(json.loads, Path(args.readings).read_text().splitlines())}
limit = choose_threshold(rows_for(pages, records, ALL_CHECKS))
print(f"threshold {limit}")
for group in ("gst_bill", "gst_hard"):
    s = summary(rows_for([p for p in pages if group_of(p) == group], records, ALL_CHECKS, limit))
    print(f"{group}: {s['accepted_share']:.1%} accepted, {s['wrong_accepted']} of {s['accepted']} wrong")
print("wrong values with no failed check, highest score first:")
wrong = [r for r in rows_for(pages, records, ALL_CHECKS, limit) if r["value"] is not None and not r["correct"] and r["score"] > 1]
for r in sorted(wrong, key=lambda r: -r["score"]):
    print(f"  {r['page']} {r['condition']} {r['field']}: truth {r['truth']}, value {r['value']}, score {r['score']}{' ACCEPTED' if r['accepted'] else ''}")
