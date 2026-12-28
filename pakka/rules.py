import re
from itertools import product

from .schema import AMOUNTS, CORD, GST, plain_digits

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


def amounts_ok(values, doc_type, round_off=None, charges=0):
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
        gap = abs(balance_gap(values) - charges)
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
    match = re.search(r"(?:round(?:ed|ing)?[\s-]*off|पूर्णांकन)[^0-9.\n]{0,12}?(\d*\.\d+)", plain_digits(text), re.I)
    return float(match.group(1)) if match else None


TAX_LABELS = {"cgst": r"\bCGST\b|CENTRAL TAX", "sgst": r"\bSGST\b|STATE TAX|\bUTGST\b", "igst": r"\bIGST\b|INTEGRATED TAX"}
TAXABLE_LABEL = r"TAXABLE(?!\s+(?:PERSON|SUPPL))|ASSESSABLE|SUB\W?TOTAL|BEFORE TAX|कर\s*योग्य"


def printed_labels_only(values, text):
    """Drop a tax or a taxable value whose label is nowhere on the page."""
    page = (text or "").upper()
    if len(re.findall(r"\d", page)) < 20:
        return values
    absent = {f for f, label in TAX_LABELS.items() if not re.search(label, page)}
    if absent == {"cgst"} or absent == {"sgst"}:
        absent = set()
    if len(absent) == 3 and not re.search(TAXABLE_LABEL, page):
        absent.add("taxable")
    return {f: None if f in absent else v for f, v in values.items()}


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


def items_ok(items, taxable, before=()):
    """Do the item rows give the taxable value, after any printed discount or freight line?"""
    if not items or taxable is None:
        return None
    if any(abs(q * r - a) > TOLERANCE for q, r, a in items):
        return False
    rows = sum(a for _, _, a in items)
    if abs(rows - taxable) <= TOLERANCE:
        return True
    lines = [abs(x) for x in before if abs(abs(x) - rows) > TOLERANCE]
    return 0 < len(lines) <= 3 and any(
        abs(rows + sum(s * x for s, x in zip(signs, lines)) - taxable) <= PAISE for signs in product((1, -1), repeat=len(lines)))


ONES = {w: i for i, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen "
                                   "sixteen seventeen eighteen nineteen".split())}
TENS = {w: i * 10 for i, w in enumerate("zero ten twenty thirty forty fifty sixty seventy eighty ninety".split())} | {"fourty": 40}
SIZES = {"crore": 10**7, "crores": 10**7, "lakh": 10**5, "lakhs": 10**5, "lac": 10**5, "lacs": 10**5, "thousand": 1000}


def words_to_number(text):
    total = part = 0
    words = re.findall(r"[a-z]+", text.lower())
    if not any(w in ONES or w in TENS for w in words):
        return None
    for word in words:
        if word in ONES or word in TENS:
            part += ONES.get(word, TENS.get(word))
        elif word == "hundred":
            part = (part or 1) * 100
        elif word in SIZES:
            total, part = total + (part or 1) * SIZES[word], 0
        elif word not in ("and", "rupee", "rupees", "rs", "inr", "only"):
            return None
    return total + part


def amount_in_words(text):
    """The amount written out as "Rupees ... only", or None if it is not printed or not readable."""
    match = re.search(r"(?:rupees|rs\.?|inr)\s*[:.]?\s*((?:[a-z]+[\s,-]+){1,30}?)only\b", (text or "").replace("*", " "), re.I)
    if not match:
        return None
    phrase = match.group(1).lower()
    paise = re.search(r"\b(?:and|rupees)\s+((?:paise\s+)?[a-z\s-]+?(?:\s+paise)?)\s*$", phrase) if "paise" in phrase else None
    if "paise" in phrase and not paise:
        return None
    whole = words_to_number(phrase[:paise.start()] if paise else phrase)
    small = words_to_number(paise.group(1).replace("paise", " ")) if paise else 0
    return None if whole is None or small is None else round(whole + small / 100, 2)


BUYER_WORDS = r"bill(?:ed)?\s*to|ship(?:ped)?\s*to|buyer|customer|consignee|recipient|receiver|ग्राहक|क्रेता|प्राप्तकर्ता"
SELLER_WORDS = r"sold\s*by|seller|supplier|from\b|vendor|विक्रेता|tax invoice|bill of supply"


def gstins_on_page(text):
    """Every valid GSTIN on the page, with True if it stands under a buyer heading each time it is printed."""
    page, found = text or "", {}
    last = lambda words, above: max((m.start() for m in re.finditer(words, above, re.I)), default=-1)
    for match in re.finditer(r"(?=(?<![0-9A-Za-z])((?:[0-9A-Za-z][ \t-]?){14}[0-9A-Za-z])(?![0-9A-Za-z]))", page):
        value = settle_gstin(re.sub(r"[ \t-]", "", match.group(1)).upper())
        if gstin_ok(value):
            above = page[:match.start()]
            found.setdefault(value, []).append(last(BUYER_WORDS, above) > last(SELLER_WORDS, above))
    return {value: all(under) for value, under in found.items()}


def in_buyer_block(gstin, text):
    return gstins_on_page(text).get(gstin, False)


def same_gstin(a, b):
    """Could these be two readings of one GSTIN? Two different shops share few characters in the same place."""
    return bool(a and b) and sum(x == y for x, y in zip(a, b)) >= 10


def seller_gstin_on_page(text):
    """The one valid GSTIN that is not the buyer's, when the page also shows a buyer's GSTIN."""
    found = gstins_on_page(text)
    sellers = [value for value, buyer in found.items() if not buyer]
    return sellers[0] if len(sellers) == 1 and len(found) > 1 else None


def outside_financial_year(date, invoice_no):
    """True if the bill number carries a year such as 26-27 and the date is not between April 2026 and March 2027."""
    match = re.search(r"(?<!\d)(?:20)?(\d\d)\s?[-/]\s?(?:20)?(\d\d)(?!\d)", plain_digits(str(invoice_no or "")))
    if not match or not re.fullmatch(r"\d{4}-\d\d-\d\d", date or "") or (int(match.group(1)) + 1) % 100 != int(match.group(2)):
        return False
    start = 2000 + int(match.group(1))
    return not f"{start}-04-01" <= date <= f"{start + 1}-03-31"


def consistent_choice(readings, doc_type, round_off=None, charges=0):
    fields = AMOUNTS[doc_type]
    options = []
    for f in fields:
        seen = {r[f] for r in readings if r.get(f) is not None}
        options.append(sorted(seen) or [None])
    if all(len(o) == 1 for o in options):
        return None
    valid = [dict(zip(fields, combo)) for combo in product(*options)
             if amounts_ok(dict(zip(fields, combo)), doc_type, round_off, charges)]
    return valid[0] if len(valid) == 1 else None
