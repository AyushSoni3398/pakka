import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.evaluate import matches
from pakka.guard import first_pass, judge
from pakka.schema import normalise

parser = argparse.ArgumentParser(description="Print the readings and the verdict for saved pages.")
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--readings", default="results/readings.jsonl")
parser.add_argument("--split", default="dev")
parser.add_argument("--ids", nargs="*")
parser.add_argument("--full", action="store_true", help="also print what Patram wrote")
args = parser.parse_args()

records = {r["id"]: r for r in map(json.loads, Path(args.readings).read_text().splitlines())}
limits = json.loads(Path("results/thresholds.json").read_text())
for page in json.loads(Path(args.data).read_text()):
    record, kind = records.get(page["id"]), page["doc_type"]
    if record is None or page["split"] != args.split or (args.ids and page["id"] not in args.ids):
        continue
    raw, verdict = first_pass(record)[0] or {}, judge(record, limits[kind])
    print(f"## {page['id']} {page['condition']} {page['layout']}" + (f" | instruction: {verdict['injection']}" if verdict["injection"] else ""))
    for f, v in verdict["fields"].items():
        truth = normalise(f, page["truth"].get(f), kind)
        read, final = matches(f, raw.get(f), truth), matches(f, v["value"], truth)
        if v["status"] == "accept" and final and read:
            continue
        if truth is None and v["value"] is None and read:
            continue
        mark = "WRONG ACCEPTED" if v["status"] == "accept" and not final else v["status"]
        print(f"  {f}: {mark} | truth {truth} | read {raw.get(f)} | final {v['value']} | {'; '.join(v['reasons'])}")
    if args.full:
        print("  extract:", record["extract"]["text"])
        print("  block:", record.get("amounts_block"))
        print("  closer:", (record.get("reread") or {}).get("text"))
        print("  notes:", record.get("reader_notes"))
        print("  page:", record["transcript"]["text"])
