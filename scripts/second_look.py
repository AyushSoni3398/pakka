import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.guard import disputed
from pakka.reader import Patram, load_page, look_closer

parser = argparse.ArgumentParser(description="Run any close-up readings that saved records are missing.")
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--readings", default="results/readings.jsonl")
parser.add_argument("--mode", choices=["fp16", "bf16", "4bit"], default="fp16")
args = parser.parse_args()

images = {p["id"]: p["image"] for p in json.loads(Path(args.data).read_text())}
path = Path(args.readings)
records = [json.loads(line) for line in path.read_text().splitlines()]
todo = [r for r in records if set(disputed(r)) - set((r.get("reread") or {}).get("fields", []))]
print(f"{len(todo)} of {len(records)} pages need another look", flush=True)
if todo:
    model = Patram(args.mode, token=os.environ.get("HF_TOKEN"))
for i, record in enumerate(todo, 1):
    start = time.time()
    look_closer(model, load_page(images[record["id"]]), record)
    record["seconds"] = round(record["seconds"] + time.time() - start, 2)
    draft = path.with_suffix(".tmp")
    draft.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records))
    draft.replace(path)
    print(f"{i}/{len(todo)} {record['id']} {time.time() - start:.1f}s", flush=True)
