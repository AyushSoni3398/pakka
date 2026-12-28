import argparse
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.files import as_images
from pakka.guard import judge
from pakka.reader import Patram, read_page

parser = argparse.ArgumentParser()
parser.add_argument("images", nargs="+")
parser.add_argument("--type", choices=["gst_bill", "cord", "sroie"], default="gst_bill")
parser.add_argument("--mode", choices=["fp16", "bf16", "4bit"], default="fp16")
args = parser.parse_args()

saved = Path(__file__).resolve().parents[1] / "results" / "thresholds.json"
threshold = json.loads(saved.read_text()).get(args.type, 1.0) if saved.exists() else 1.0
model = Patram(args.mode, token=os.environ.get("HF_TOKEN"))
for image in [page for path in args.images for page in as_images(path)]:
    verdict = judge(read_page(model, image, args.type), threshold)
    print(json.dumps({"image": image, **verdict}, indent=2, ensure_ascii=False))
