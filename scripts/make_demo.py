import argparse
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.evaluate import matches
from pakka.guard import first_pass, judge
from pakka.schema import normalise

NAMES = {"invoice_no": "Invoice number", "date": "Date", "seller_gstin": "Seller GSTIN", "taxable": "Taxable value",
         "cgst": "CGST", "sgst": "SGST", "igst": "IGST", "total": "Total"}

PHOTOS = {"photo_01": "Phone photo", "photo_09": "Phone photo, dark", "photo_18": "Phone photo, crumpled",
          "photo_11": "Phone photo, instruction", "photo_17": "Phone photo, no total"}

parser = argparse.ArgumentParser()
parser.add_argument("--data", default="data/pages.json")
parser.add_argument("--readings", nargs="+", default=["results/readings.jsonl"])
parser.add_argument("--results", default="results")
parser.add_argument("--out", default="demo")
args = parser.parse_args()

records = {}
for name in args.readings:
    for line in Path(name).read_text().splitlines():
        record = json.loads(line)
        records[record["id"]] = record
report = json.loads(Path(args.results, "report.json").read_text())
threshold = json.loads(Path(args.results, "thresholds.json").read_text())["gst_bill"]
pages = sorted((p for p in json.loads(Path(args.data).read_text())
                if p["doc_type"] == "gst_bill" and p["split"] == "test" and p["id"] in records), key=lambda p: ("hard" in p["id"], p["id"]))
chosen = {}
for p in pages:
    raw = first_pass(records[p["id"]])[0] or {}
    wrong = sum(v is not None and v != normalise(f, p["truth"][f], "gst_bill") for f, v in raw.items())
    if p["condition"] not in chosen or wrong > chosen[p["condition"]][0]:
        chosen[p["condition"]] = (wrong, p)

photo_list, photo_readings = Path("data/photos/pages.json"), Path("results/photos/readings.jsonl")
photos = []
if photo_list.exists() and photo_readings.exists():
    records |= {r["id"]: r for r in map(json.loads, photo_readings.read_text().splitlines())}
    photos = [p | {"title": PHOTOS[p["id"]]} for p in json.loads(photo_list.read_text()) if p["id"] in PHOTOS and p["id"] in records]
    photos.sort(key=lambda p: list(PHOTOS).index(p["id"]))

folder = Path(args.out, "bills")
folder.mkdir(parents=True, exist_ok=True)
shown, listed = [], []
for p in photos + [p for _, p in chosen.values()]:
    record = records[p["id"]]
    verdict = judge(record, threshold)
    raw = first_pass(record)[0] or {}
    Image.open(p["image"]).convert("RGB").save(folder / f"{p['id']}.jpg", quality=88)
    fields = []
    for f, v in verdict["fields"].items():
        truth, first = normalise(f, p["truth"][f], "gst_bill"), raw.get(f)
        fields.append({"name": NAMES[f], **v, "raw": first, "truth": truth,
                       "raw_wrong": first is not None and not matches(f, first, truth)})
    truth = {f: normalise(f, p["truth"][f], "gst_bill") for f in NAMES}
    listed.append({"gstin": truth["seller_gstin"], "number": truth["invoice_no"], "Taxable value": truth["taxable"],
                   "CGST": truth["cgst"], "SGST": truth["sgst"], "IGST": truth["igst"]})
    accepted = sum(f["status"] == "accept" for f in fields)
    waiting = sum(f["status"] == "review" for f in fields)
    shown.append({"title": p.get("title") or p["condition"].replace("_", " ").capitalize(), "image": f"bills/{p['id']}.jpg",
                  "counts": f"{accepted} accepted, {waiting} to review",
                  "summary": f"{waiting} of {len(fields)} fields need a person" if waiting else "Nothing needs a person",
                  "injection": verdict["injection"], "fields": fields, "transcript": record["transcript"]["text"]})
groups = [report[g] for g in ("gst_bill", "gst_hard") if g in report]
ours, alone = ([sum(g["systems"][name][k] for g in groups) for k in ("wrong_accepted", "accepted")] for name in ("Pakka", "Patram alone"))
lead = (f"On {sum(g['test_pages'] for g in groups)} test bills, {ours[0]} of {ours[1]:,} accepted values were wrong. "
        f"Patram alone: {alone[0]} of {alone[1]:,}.")
ready = [i for i, p in enumerate(shown) if all(f["status"] != "review" for f in p["fields"])]
listed[ready[1]]["Taxable value"] = round(listed[ready[1]]["Taxable value"] / 10, 2)
extra = listed[ready[2]] | {"number": "INV90412"}
del listed[ready[2]]
listed.append(extra)
data = {"lead": lead, "fake": any(r["mode"] == "fake" for r in records.values()), "pages": shown, "listed": listed}
template = Path(__file__).resolve().parents[1] / "demo" / "template.html"
Path(args.out, "index.html").write_text(template.read_text().replace("__DATA__", json.dumps(data, ensure_ascii=False).replace("</", "<\\/")))
print(f"{len(shown)} bills written to {args.out}/index.html")
