import argparse
import json
import os
import sys
from pathlib import Path

import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.reader import Patram, read_page

parser = argparse.ArgumentParser()
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--out", default="results/readings.jsonl")
parser.add_argument("--mode", choices=["fp16", "bf16", "4bit"], default="fp16")
parser.add_argument("--device", type=int, default=0)
parser.add_argument("--shard", type=int, default=0)
parser.add_argument("--shards", type=int, default=1)
parser.add_argument("--limit", type=int)
args = parser.parse_args()

out = Path(args.out)
out.parent.mkdir(parents=True, exist_ok=True)
done = {json.loads(line)["id"] for line in out.open()} if out.exists() else set()
pages = json.loads(Path(args.data).read_text())
pages = [p for i, p in enumerate(pages) if i % args.shards == args.shard and p["id"] not in done][:args.limit]
model = Patram(args.mode, args.device, os.environ.get("HF_TOKEN"))
with out.open("a") as sink:
    for i, page in enumerate(pages, 1):
        try:
            record = read_page(model, page["image"], page["doc_type"], page["id"])
        except RuntimeError as error:
            print(f"[{args.shard}] {i}/{len(pages)} {page['id']} failed: {str(error)[:150]}", flush=True)
            torch.cuda.empty_cache()
            continue
        record["mode"] = args.mode
        sink.write(json.dumps(record, ensure_ascii=False) + "\n")
        sink.flush()
        print(f"[{args.shard}] {i}/{len(pages)} {page['id']} {record['seconds']}s", flush=True)
