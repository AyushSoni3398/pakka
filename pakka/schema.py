import json
import re
import unicodedata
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


def plain_digits(text):
    """Digits of any Indian script become 0 to 9, so that १२५ and 125 are the same number."""
    return re.sub(r"[^\W\D_0-9]", lambda m: str(unicodedata.decimal(m.group(), m.group())), text or "")


def to_amount(value, doc_type):
    text = plain_digits(str(value)).strip()
    if doc_type == CORD:
        text = re.sub(r"[.,]00$", "", text) if re.search(r"\d{1,3}(?:[.,]\d{3})+[.,]00$", text) else text
        digits = re.sub(r"\D", "", text)
        return float(digits) if digits else None
    text = re.sub(r"(?<=\d)[,\s](?=\d)", "", text)
    match = re.search(r"\d+(?:\.\d+)?", text)
    return round(float(match.group()), 2) if match else None


def to_date(value):
    text = re.sub(r"\s+\d{1,2}:\d{2}.*$", "", plain_digits(str(value)).strip())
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
    return re.sub(r"[^0-9A-Z]", "", plain_digits(str(value)).upper()) or None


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


BLOCK_LABELS = [("taxable", r"taxable|assessable|कर\s*योग्य"), ("cgst", r"\bcgst\b|central tax"), ("sgst", r"\bsgst\b|state tax"),
                ("igst", r"\bigst\b|integrated tax"), ("round_off", r"round|पूर्णांक"), ("sub_total", r"sub\W{0,2}total|gross"),
                ("total", r"total|payable|कुल|देय")]


def block_rows(text):
    """The printed lines of the amounts block, in order, as (field or None, label, signed amount)."""
    rows = []
    for line in plain_digits(text).splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != 2 or not re.search(r"\d", cells[1]):
            continue
        amount = to_amount(cells[1], GST)
        if amount is None:
            continue
        field = next((f for f, pattern in BLOCK_LABELS if re.search(pattern, cells[0], re.I)), None)
        rows.append((field, cells[0], -amount if re.match(r"[(\s₹]*[-−–(]", cells[1]) else amount))
    return rows


def parse_block(text):
    values, rows = {}, block_rows(text)
    for field in AMOUNTS[GST]:
        found = [(label, amount) for f, label, amount in rows if f == field]
        if field in ("cgst", "sgst", "igst") and len(found) > 1:
            found = [row for row in found if re.search(r"total", row[0], re.I)]
        if found:
            values[field] = abs(found[0][1])
    return values


def other_lines(text):
    """Printed lines before the taxable value, and printed charges between the taxes and the total."""
    rows = block_rows(text)
    start = next((i for i, r in enumerate(rows) if r[0] == "taxable"), None)
    taxes = [i for i, r in enumerate(rows) if r[0] in ("cgst", "sgst", "igst")]
    end = next((i for i, r in enumerate(rows) if r[0] == "total" and taxes and i > taxes[-1]), None)
    before = [a for _, _, a in rows[:start]] if start else []
    after = [a for f, _, a in rows[taxes[-1] + 1:end] if f is None] if end else []
    return before, after
