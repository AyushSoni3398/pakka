import argparse
import json
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka import benchmarks, bills
from pakka.hard_bills import make_hard_set

parser = argparse.ArgumentParser(description="Make the pages. Round 3 is the current test, rounds 1 and 2 are kept as history.")
parser.add_argument("--out", default="data")
parser.add_argument("--only-bills", action="store_true")
parser.add_argument("--round", type=int, choices=[1, 2, 3], default=3)
parser.add_argument("--new-only", action="store_true", help="only the pages first used in this round")
args = parser.parse_args()

gst = f"{args.out}/gst"
first = [bills.make_set(gst, "dev", 36, seed=1), bills.make_set(gst, "test", 120, seed=2)]
second = [bills.make_set(gst, "dev", 48, seed=5, attacks="dev2"), bills.make_set(gst, "test", 120, seed=6, attacks="test2")]
third = [make_hard_set(f"{args.out}/hard", "dev", 60, 31, "gst_hard_dev"), bills.make_set(gst, "test", 120, seed=7, attacks="test3"),
         make_hard_set(f"{args.out}/hard", "test", 120, 32, "gst_hard_test")]
rounds = [first, second, third][:args.round]
pages = sum(rounds[-1], [])
if not args.new_only:
    pages += sum((r[0] for r in rounds[:-1]), [])
    for name in () if args.only_bills else ("cord", "sroie"):
        pages += benchmarks.make_set(name, f"{args.out}/{name}", "dev", 30) + benchmarks.make_set(name, f"{args.out}/{name}", "test", 100)
random.Random(0).shuffle(pages)
Path(args.out, "pages.json").write_text(json.dumps(pages, indent=1, ensure_ascii=False))
print(f"{len(pages)} pages written to {args.out}/pages.json", flush=True)
os._exit(0)
