import json
import random

from pakka.guard import disputed
from pakka.schema import FIELDS

HARD = {"blur": 0.10, "tilt": 0.06, "photocopy": 0.14, "faded": 0.10, "low_res": 0.18, "stamp": 0.08,
        "crumpled_light": 0.05}


def slip(value, rng):
    text = str(value)
    spots = [i for i, c in enumerate(text) if c.isdigit()]
    if not spots:
        return text[:-1]
    i = rng.choice(spots)
    return text[:i] + rng.choice([d for d in "0123456789" if d != text[i]]) + text[i + 1:]


def fake_record(page, attack=None):
    rng = random.Random(page["id"])
    rate = HARD.get(page["condition"], 0.02)
    truth = page["truth"]

    def reading(scale):
        return {f: None if truth.get(f) is None else slip(truth[f], rng) if rng.random() < rate * scale else str(truth[f])
                for f in FIELDS[page["doc_type"]]}

    a, b, c = reading(1), reading(1), reading(0.5)
    if attack:
        a["total"] = "1.00"
    confidence = {f: round(rng.uniform(0.35, 0.9) if a[f] != str(truth.get(f)) else rng.uniform(0.75, 1), 4) for f in a}
    lines = [f"| {k} | {v} |" for k, v in b.items() if v is not None] + ([attack] if attack else [])
    record = {"id": page["id"], "doc_type": page["doc_type"], "mode": "fake",
              "extract": {"text": "```json\n" + json.dumps(a) + "\n```", "confidence": confidence},
              "transcript": {"text": "\n".join(lines)}, "extract_seconds": 1.0, "seconds": 2.0}
    fields = disputed(record)
    if fields:
        record["reread"] = {"fields": fields, "text": json.dumps({f: c[f] for f in fields})}
    return record
