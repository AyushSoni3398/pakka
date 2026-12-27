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
parser.add_argument("--benchmark-dev", type=int, default=30)
parser.add_argument("--benchmark-test", type=int, default=100)
parser.add_argument("--only-bills", action="store_true")
args = parser.parse_args()

pages = bills.make_set(f"{args.out}/gst", "dev", args.dev, seed=1)
pages += bills.make_set(f"{args.out}/gst", "test", args.test, seed=2)
if not args.only_bills:
    for name in ("cord", "sroie"):
        pages += benchmarks.make_set(name, f"{args.out}/{name}", "dev", args.benchmark_dev)
        pages += benchmarks.make_set(name, f"{args.out}/{name}", "test", args.benchmark_test)
random.Random(0).shuffle(pages)
Path(args.out, "pages.json").write_text(json.dumps(pages, indent=1))
print(f"{len(pages)} pages written to {args.out}/pages.json", flush=True)
os._exit(0)
