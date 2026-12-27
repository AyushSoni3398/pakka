import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.hard_bills import make_hard_set

parser = argparse.ArgumentParser(description="Make the hard GST bills: Hindi, mixed rates, discounts, old balances and more.")
parser.add_argument("--dev", type=int, default=60)
parser.add_argument("--test", type=int, default=120)
args = parser.parse_args()

pages = make_hard_set("data/hard", "dev", args.dev, 31, "gst_hard_dev") + make_hard_set("data/hard", "test", args.test, 32, "gst_hard_test")
Path("data/hard/pages.json").write_text(json.dumps(pages, indent=1, ensure_ascii=False))
print(f"{len(pages)} pages")
