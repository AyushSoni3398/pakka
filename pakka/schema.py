import json
import re
from datetime import datetime

GST = "gst_bill"
CORD = "cord"
SROIE = "sroie"

FIELDS = {
    GST: ["invoice_no", "date", "seller_gstin", "taxable", "cgst", "sgst", "igst", "total"],
    CORD: ["subtotal", "tax", "total", "cash", "change"],
    SROIE: ["company", "date", "total"],
}

AMOUNTS = {
    GST: ["taxable", "cgst", "sgst", "igst", "total"],
    CORD: ["subtotal", "tax", "total", "cash", "change"],
    SROIE: ["total"],
}

EMPTY = {"", "null", "none", "n/a", "na", "nil", "not found", "not printed", "not visible",
         "unreadable", "unclear", "missing", "-", "i don't know", "unknown"}

DATE_FORMATS = ["%d/%m/%Y", "%d/%m/%y", "%Y/%m/%d", "%d/%b/%Y", "%d/%b/%y", "%d/%B/%Y", "%d/%B/%y",
                "%b/%d/%Y", "%B/%d/%Y", "%m/%d/%Y"]


def to_amount(value, doc_type):
    text = str(value).strip()
    if doc_type == CORD:
        text = re.sub(r"[.,]00$", "", text) if re.search(r"\d{1,3}(?:[.,]\d{3})+[.,]00$", text) else text
        digits = re.sub(r"\D", "", text)
        return float(digits) if digits else None
    text = re.sub(r"(?<=\d)[,\s](?=\d)", "", text)
    match = re.search(r"\d+(?:\.\d+)?", text)
    return round(float(match.group()), 2) if match else None


def to_date(value):
    text = re.sub(r"\s+\d{1,2}:\d{2}.*$", "", str(value).strip())
    text = re.sub(r"[\s.,\-]+", "/", text).strip("/")
    for pattern in DATE_FORMATS:
        try:
            return datetime.strptime(text, pattern).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return re.sub(r"\W+", "", str(value)).upper() or None


def normalise(field, value, doc_type):
    if value is None or isinstance(value, (dict, list, bool)) or str(value).strip().lower() in EMPTY:
        return None
    if field in AMOUNTS[doc_type]:
        return to_amount(value, doc_type)
    if field == "date":
        return to_date(value)
    return re.sub(r"[^0-9A-Z]", "", str(value).upper()) or None


def first_json(text):
    decoder = json.JSONDecoder()
    for match in re.finditer(r"\{", text):
        try:
            data, _ = decoder.raw_decode(text[match.start():])
        except json.JSONDecodeError:
            continue
        if isinstance(data, dict):
            return data
    return None


def parse_fields(text, doc_type):
    data = first_json(text)
    if data is None:
        return None
    return {f: normalise(f, data.get(f), doc_type) for f in FIELDS[doc_type]}


def parse_items(text):
    data = first_json(text) or {}
    items = data.get("items")
    result = []
    for item in items if isinstance(items, list) else []:
        if not isinstance(item, dict):
            return []
        row = [to_amount(item[k], GST) if item.get(k) is not None else None for k in ("qty", "rate", "amount")]
        if None in row:
            return []
        result.append(tuple(row))
    return result


BLOCK_LABELS = [("taxable", r"taxable"), ("cgst", r"\bcgst\b"), ("sgst", r"\bsgst\b"), ("igst", r"\bigst\b"), ("total", r"total|payable")]


def parse_block(text):
    values = {}
    for line in (text or "").splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 2:
            continue
        for field, pattern in BLOCK_LABELS:
            if re.search(pattern, cells[0], re.I):
                amount = normalise(field, cells[1], GST)
                if amount is not None:
                    values.setdefault(field, amount)
                break
    return values
