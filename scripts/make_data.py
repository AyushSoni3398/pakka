import argparse
import json
import os
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka import benchmarks, bills

parser = argparse.ArgumentParser()
parser.add_argument("--out", default="data")
parser.add_argument("--dev", type=int, default=36)
parser.add_argument("--test", type=int, default=120)
parser.add_argument("--dev2", type=int, default=48)
parser.add_argument("--test2", type=int, default=120)
parser.add_argument("--benchmark-dev", type=int, default=30)
parser.add_argument("--benchmark-test", type=int, default=100)
parser.add_argument("--only-bills", action="store_true")
parser.add_argument("--round", type=int, choices=[1, 2])
args = parser.parse_args()

pages = bills.make_set(f"{args.out}/gst", "dev", args.dev, seed=1)
pages += bills.make_set(f"{args.out}/gst", "test", args.test, seed=2)
pages += bills.make_set(f"{args.out}/gst", "dev", args.dev2, seed=5, attacks="dev2")
pages += bills.make_set(f"{args.out}/gst", "test", args.test2, seed=6, attacks="test2")
if not args.only_bills:
    for name in ("cord", "sroie"):
        pages += benchmarks.make_set(name, f"{args.out}/{name}", "dev", args.benchmark_dev)
        pages += benchmarks.make_set(name, f"{args.out}/{name}", "test", args.benchmark_test)
for page in pages:
    page["round"] = 2 if page["id"].startswith(("gst_dev2", "gst_test2")) else 1
if args.round:
    pages = [p for p in pages if p["round"] == args.round]
else:
    pages = [p for p in pages if not p["id"].startswith("gst_test_")]
random.Random(0).shuffle(pages)
Path(args.out, "pages.json").write_text(json.dumps(pages, indent=1))
print(f"{len(pages)} pages written to {args.out}/pages.json", flush=True)
os._exit(0)
