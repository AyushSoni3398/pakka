import difflib
import math

from .guard import ACCEPT, ALL_CHECKS, judge, first_pass, token_confidence
from .schema import FIELDS, GST, normalise

TARGET_ERROR = {GST: 0.005}
USUAL_TARGET = 0.01


def matches(field, value, truth):
    if field == "company" and value and truth:
        return difflib.SequenceMatcher(None, value, truth).ratio() >= 0.9
    return value == truth


def rows_for(pages, records, system, threshold=1.0):
    rows = []
    for page in pages:
        record = records.get(page["id"])
        if record is None:
            continue
        doc_type = page["doc_type"]
        if system in ("raw", "confidence"):
            values = first_pass(record)[0] or {f: None for f in FIELDS[doc_type]}
            verdict = {f: {"value": v, "score": -1 if v is None else token_confidence(record, f)} for f, v in values.items()}
        else:
            verdict = judge(record, checks=system)["fields"]
        for f in FIELDS[doc_type]:
            truth = normalise(f, page["truth"].get(f), doc_type)
            if truth is None and doc_type != GST:
                continue
            value, score = verdict[f]["value"], verdict[f]["score"]
            answered = value is not None
            limit = 0 if system == "raw" else threshold
            rows.append({"page": page["id"], "doc_type": doc_type, "condition": page["condition"], "field": f,
                         "truth": truth, "value": value, "score": score, "correct": matches(f, value, truth),
                         "accepted": answered and score >= limit})
    return rows


def wilson(bad, n):
    if not n:
        return 0.0, 1.0
    z, p = 1.96, bad / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    spread = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return max(0.0, centre - spread), min(1.0, centre + spread)


def summary(rows):
    printed = [r for r in rows if r["truth"] is not None]
    accepted = [r for r in rows if r["accepted"]]
    wrong = sum(not r["correct"] for r in accepted)
    low, high = wilson(wrong, len(accepted))
    return {"fields": len(rows), "printed": len(printed), "accepted": len(accepted), "wrong_accepted": wrong,
            "accepted_share": len([r for r in accepted if r["truth"] is not None]) / max(len(printed), 1),
            "error_rate": wrong / max(len(accepted), 1), "error_low": low, "error_high": high,
            "read_accuracy": sum(r["correct"] for r in printed) / max(len(printed), 1)}


def choose_threshold(rows):
    scores = sorted({r["score"] for r in rows if r["value"] is not None})
    target = TARGET_ERROR.get(rows[0]["doc_type"], USUAL_TARGET) if rows else USUAL_TARGET
    floor = 1.0 if any(s >= 1 for s in scores) else 0.0
    best = None
    for limit in [s for s in scores if s >= floor]:
        kept = [r for r in rows if r["value"] is not None and r["score"] >= limit]
        wrong = sum(not r["correct"] for r in kept)
        if wrong / len(kept) <= target:
            return limit
        candidate = (wrong / len(kept), limit)
        best = min(best, candidate) if best else candidate
    return best[1] if best else 1.0


def curve(rows):
    printed = sum(r["truth"] is not None for r in rows)
    ranked = sorted((r for r in rows if r["value"] is not None), key=lambda r: -r["score"])
    points, wrong, good = [], 0, 0
    for i, r in enumerate(ranked):
        wrong += not r["correct"]
        good += r["truth"] is not None
        if i + 1 == len(ranked) or ranked[i + 1]["score"] != r["score"]:
            points.append((good / printed, wrong / (i + 1)))
    return points


SYSTEMS = {
    "Patram alone": "raw",
    "Patram + its own confidence": "confidence",
    "Pakka": ALL_CHECKS,
    "Pakka without full-page check": ALL_CHECKS - {"grounding"},
    "Pakka without close-up reading": ALL_CHECKS - {"reread"},
    "Pakka without bill rules": ALL_CHECKS - {"rules"},
    "Pakka without OCR 3.0 part readings": ALL_CHECKS - {"parts"},
    "Pakka without injection check": ALL_CHECKS - {"injection"},
}


GROUPS = ["gst_bill", "gst_hard", "cord", "sroie"]


def group_of(page):
    return page.get("group", page["doc_type"])


def evaluate(pages, records):
    """One threshold per document type, set on its tuning pages. Each group of test pages is scored on its own."""
    pages = [p for p in pages if p["id"] in records]
    report, details = {}, {}
    for group in GROUPS:
        test = [p for p in pages if group_of(p) == group and p["split"] == "test"]
        if not test:
            continue
        dev = [p for p in pages if p["doc_type"] == test[0]["doc_type"] and p["split"] == "dev"]
        report[group] = {"doc_type": test[0]["doc_type"], "dev_pages": len(dev), "test_pages": len(test), "systems": {}}
        for name, system in SYSTEMS.items():
            limit = 0.0 if system == "raw" else choose_threshold(rows_for(dev, records, system)) if dev else 1.0
            rows = rows_for(test, records, system, limit)
            report[group]["systems"][name] = {"threshold": limit, **summary(rows)}
            details[group, name] = rows
    return report, details
