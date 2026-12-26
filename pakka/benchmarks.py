import json
import os


def first(value):
    return first(value[0]) if isinstance(value, list) and value else (None if isinstance(value, list) else value)


def pick(section, key):
    section = first(section)
    return first(section.get(key)) if isinstance(section, dict) else None


def cord_truth(row):
    parse = json.loads(row["ground_truth"])["gt_parse"]
    return {"subtotal": pick(parse.get("sub_total"), "subtotal_price"), "tax": pick(parse.get("sub_total"), "tax_price"),
            "total": pick(parse.get("total"), "total_price"), "cash": pick(parse.get("total"), "cashprice"),
            "change": pick(parse.get("total"), "changeprice")}


def sroie_truth(row):
    return {k: row["entities"].get(k) for k in ("company", "date", "total")}


SOURCES = {
    "cord": ("naver-clova-ix/cord-v2", {"dev": "validation", "test": "test"}, cord_truth),
    "sroie": ("jsdnrs/ICDAR2019-SROIE", {"dev": "train", "test": "test"}, sroie_truth),
}


def make_set(name, folder, split, count):
    from datasets import load_dataset

    source, splits, truth = SOURCES[name]
    os.makedirs(folder, exist_ok=True)
    pages = []
    for i, row in enumerate(load_dataset(source, split=splits[split], streaming=True)):
        if i >= count:
            break
        page_id = f"{name}_{split}_{i:03d}"
        path = os.path.join(folder, f"{page_id}.jpg")
        row["image"].convert("RGB").save(path, quality=95)
        pages.append({"id": page_id, "doc_type": name, "split": split, "image": path,
                      "condition": "real scan", "layout": "receipt", "truth": truth(row)})
    return pages
