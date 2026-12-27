import re
from itertools import product

from .schema import AMOUNTS, CORD, GST

CHARS = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
GSTIN = re.compile(r"\d{2}[A-Z]{5}\d{4}[A-Z][1-9A-Z]Z[0-9A-Z]")
TOLERANCE = 1.0
PAISE = 0.05
GST_RATES = (0.25, 3, 5, 12, 18, 28, 40)


def gstin_check_char(first14):
    total = 0
    for i, ch in enumerate(first14):
        value = CHARS.index(ch) * (1 if i % 2 == 0 else 2)
        total += value // 36 + value % 36
    return CHARS[(36 - total % 36) % 36]


def gstin_ok(value):
    return bool(value and GSTIN.fullmatch(value) and gstin_check_char(value[:14]) == value[14])


TO_DIGIT = str.maketrans("OQDILZSB", "00011258")
TO_LETTER = str.maketrans("01258", "OIZSB")


def settle_gstin(value):
    if not value or len(value) != 15 or gstin_ok(value):
        return value
    body = (value[:2].translate(TO_DIGIT) + value[2:7].translate(TO_LETTER) + value[7:11].translate(TO_DIGIT)
            + value[11].translate(TO_LETTER) + value[12] + "Z")
    if not re.fullmatch(r"[0-9A-Z]{14}", body):
        return value
    check = gstin_check_char(body)
    same_shape = check == value[14] or {check, value[14]} in ({"0", "O"}, {"1", "I"}, {"5", "S"}, {"8", "B"}, {"2", "Z"})
    fixed = body + check
    return fixed if same_shape and gstin_ok(fixed) else value


def one_kind_of_gst(values):
    if None in (values.get("cgst"), values.get("sgst"), values.get("igst")):
        return values
    options = [values | {"igst": None}, values | {"cgst": None, "sgst": None}]
    valid = [o for o in options if amounts_ok(o, GST)]
    return valid[0] if len(valid) == 1 else values


def balance_gap(values):
    taxes = [values.get(k) or 0 for k in ("cgst", "sgst", "igst")]
    return values["total"] - values["taxable"] - sum(taxes)


def amounts_ok(values, doc_type, round_off=None):
    if doc_type == GST:
        cgst, sgst, igst = (values.get(k) for k in ("cgst", "sgst", "igst"))
        if values.get("taxable") is None or values.get("total") is None:
            return None
        if (cgst is None) != (sgst is None):
            return False
        if cgst is None and igst is None:
            return None
        if cgst is not None and abs(cgst - sgst) > 0.02:
            return False
        gap = abs(balance_gap(values))
        if gap <= PAISE or (round_off is not None and abs(gap - abs(round_off)) <= PAISE):
            return True
        return None if gap <= TOLERANCE and values["total"] == round(values["total"]) else False
    if doc_type == CORD:
        total, cash, change = (values.get(k) for k in ("total", "cash", "change"))
        if None in (total, cash, change):
            return None
        return abs(cash - change - total) <= TOLERANCE
    return None


def printed_round_off(text):
    match = re.search(r"round(?:ed|ing)?[\s-]*off[^0-9.\n]{0,12}?(\d*\.\d+)", text or "", re.I)
    return float(match.group(1)) if match else None


def printed_taxes_only(values, text):
    labels = set(re.findall(r"\b(CGST|SGST|IGST)\b", (text or "").upper()))
    if labels == {"IGST"}:
        return values | {"cgst": None, "sgst": None}
    if labels and "IGST" not in labels:
        return values | {"igst": None}
    return values


def tax_fits_rate(values):
    taxable, cgst, sgst, igst = (values.get(k) for k in ("taxable", "cgst", "sgst", "igst"))
    if not taxable:
        return False
    if igst is not None and cgst is None and sgst is None:
        return any(abs(taxable * r / 100 - igst) <= 0.02 for r in GST_RATES)
    if igst is None and cgst is not None and sgst is not None:
        return any(max(abs(taxable * r / 200 - cgst), abs(taxable * r / 200 - sgst)) <= 0.02 for r in GST_RATES)
    return False


def checked_fields(values, doc_type):
    if doc_type == GST:
        return [f for f in AMOUNTS[GST] if values.get(f) is not None]
    if doc_type == CORD:
        return ["total", "cash", "change"]
    return []


def items_ok(items, taxable):
    if not items or taxable is None:
        return None
    if any(abs(q * r - a) > TOLERANCE for q, r, a in items):
        return False
    return abs(sum(a for _, _, a in items) - taxable) <= TOLERANCE


def consistent_choice(readings, doc_type, round_off=None):
    fields = AMOUNTS[doc_type]
    options = []
    for f in fields:
        seen = {r[f] for r in readings if r.get(f) is not None}
        options.append(sorted(seen) or [None])
    if all(len(o) == 1 for o in options):
        return None
    valid = [dict(zip(fields, combo)) for combo in product(*options)
             if amounts_ok(dict(zip(fields, combo)), doc_type, round_off)]
    return valid[0] if len(valid) == 1 else None
