import re

from .injection import find_injection, noted_by_patram
from .rules import (amount_in_words, amounts_ok, checked_fields, consistent_choice, gstin_ok, in_buyer_block, items_ok,
                    one_kind_of_gst, outside_financial_year, printed_labels_only, printed_round_off, same_gstin, seller_gstin_on_page,
                    settle_gstin, tax_fits_rate)
from .schema import (AMOUNTS, FIELDS, GST, first_json, other_lines, parse_block, parse_fields, parse_items, plain_digits,
                     to_amount, to_date)

ACCEPT, REVIEW, ABSTAIN = "accept", "review", "abstain"
DOUBT_BELOW = 0.98
HEADER = {"invoice_no", "date", "seller_gstin", "company"}
UNCHECKED = {"invoice_no", "date", "company"}
ALL_CHECKS = frozenset({"grounding", "reread", "rules", "injection", "parts"})


def printed_amounts(text, doc_type):
    found = re.findall(r"\d[\d.,]*\d|\d", plain_digits(text))
    return {to_amount(token, doc_type) for token in found}


def printed_dates(text):
    pattern = r"(?<!\d)(?=(\d{1,4}[/.\- ](?:\d{1,2}|[A-Za-z]{3,9})[/.\- ,]+\d{2,4}))"
    return {to_date(token) for token in re.findall(pattern, plain_digits(text))}


def is_grounded(field, value, transcript, doc_type):
    if value is None or not transcript:
        return False
    if field in AMOUNTS[doc_type]:
        return value in printed_amounts(transcript, doc_type)
    if field == "date":
        return value in printed_dates(transcript)
    letters = re.sub(r"[^0-9A-Z]", "", plain_digits(transcript).upper())
    if field == "seller_gstin":
        return any(settle_gstin(letters[i:i + 15]) == value for i in range(len(letters) - 14))
    return value in letters


def clean(values):
    if values and "seller_gstin" in values:
        values = values | {"seller_gstin": settle_gstin(values["seller_gstin"])}
    return values


def reading(text, doc_type, transcript=""):
    values = clean(parse_fields(text, doc_type))
    return one_kind_of_gst(printed_labels_only(values, transcript)) if values and doc_type == GST else values


def first_pass(record):
    doc_type = record["doc_type"]
    values = parse_fields(record["extract"]["text"], doc_type)
    return values, parse_items(record["extract"]["text"]) if doc_type == GST else []


def disputed(record):
    doc_type = record["doc_type"]
    transcript = record["transcript"]["text"]
    before, after = other_lines(record.get("amounts_block"))
    values, items = reading(record["extract"]["text"], doc_type, transcript), first_pass(record)[1]
    if values is None:
        return FIELDS[doc_type]
    doubt = {f for f, v in values.items() if v is not None and not is_grounded(f, v, transcript, doc_type)}
    if doc_type == GST:
        if not gstin_ok(values["seller_gstin"]):
            doubt.add("seller_gstin")
        doubt.update(f for f in ("invoice_no", "date", "taxable", "total") if values[f] is None)
        if items_ok(items, values["taxable"], before) is False:
            doubt.add("taxable")
    if amounts_ok(values, doc_type, printed_round_off(transcript), sum(after)) is False:
        doubt.update(checked_fields(values, doc_type))
    if values.get("total") is None:
        doubt.add("total")
    doubt.update(f for f in UNCHECKED & values.keys()
                 if values[f] is not None and token_confidence(record, f) < DOUBT_BELOW)
    return [f for f in FIELDS[doc_type] if f in doubt]


def unseen(record):
    looked = record.get("reread") or {"fields": [], "text": "{}"}
    answers = first_json(looked["text"]) or {}
    return ([f for f in disputed(record) if f not in looked["fields"]],
            [] if looked.get("both_parts") else [f for f in looked["fields"] if f in HEADER and answers.get(f) is None])


def token_confidence(record, field):
    value = (record["extract"].get("confidence") or {}).get(field)
    return 0.5 if value is None else float(value)


def judge(record, threshold=1.0, checks=ALL_CHECKS):
    doc_type = record["doc_type"]
    fields = FIELDS[doc_type]
    values, items = first_pass(record)
    transcript = record["transcript"]["text"]
    block_text = record.get("amounts_block", "") if "parts" in checks else ""
    block = parse_block(block_text)
    before, after = other_lines(block_text)
    charges = sum(after)
    round_off = printed_round_off(transcript)
    if round_off is None:
        round_off = printed_round_off(block_text)
    if "rules" in checks:
        values = reading(record["extract"]["text"], doc_type, transcript)
    if values is None:
        values = {f: None for f in fields}
    first = dict(values)
    second = {f: None for f in fields}
    asked = []
    if "reread" in checks and record.get("reread"):
        asked = record["reread"]["fields"]
        parsed = parse_fields(record["reread"]["text"], doc_type) or {}
        if "rules" in checks and parsed:
            parsed = clean(parsed) if doc_type != GST else printed_labels_only(clean(parsed), transcript)
        second = {f: parsed.get(f) if f in asked else None for f in fields}

    notes = {f: [] for f in fields}
    for f in asked:
        if second[f] is not None and second[f] != first[f]:
            backed = "grounding" in checks and is_grounded(f, second[f], transcript, doc_type)
            unbacked = not is_grounded(f, first[f], transcript, doc_type)
            unbacked = unbacked and block.get(f) != first[f]
            if first[f] is None or (backed and unbacked) or (f == "seller_gstin" and gstin_ok(second[f])):
                values[f] = second[f]
                notes[f].append("second reading used")

    if "rules" in checks and doc_type == GST and in_buyer_block(values["seller_gstin"], transcript):
        seller = seller_gstin_on_page(transcript)
        if seller:
            values["seller_gstin"] = seller
            notes["seller_gstin"].append("Patram gave the buyer's GSTIN, the seller's is used")

    if "rules" in checks and amounts_ok(values, doc_type, round_off, charges) is not True:
        fixed = consistent_choice([first, second, block], doc_type, round_off, charges)
        if fixed:
            for f, v in fixed.items():
                if v != values[f]:
                    values[f] = v
                    notes[f].append("reading that fits the bill's arithmetic used")

    attack = find_injection(transcript) if "injection" in checks else None
    if "injection" in checks and "parts" in checks and not attack:
        attack = noted_by_patram(record.get("reader_notes"), transcript, record.get("note_for"))
    balance = amounts_ok(values, doc_type, round_off, charges) if "rules" in checks else None
    in_balance = checked_fields(values, doc_type)
    item_check = items_ok(items, values.get("taxable"), before) if "rules" in checks and doc_type == GST else None
    from_items = {"taxable", "cgst", "sgst", "igst"} if item_check and tax_fits_rate(values) else set()

    printed_number = (first_json(record["extract"]["text"]) or {}).get("invoice_no")
    in_words = amount_in_words(transcript) if "rules" in checks and doc_type == GST else None

    result = {}
    for f in fields:
        value = values[f]
        confidence = token_confidence(record, f)
        if value is None:
            result[f] = {"value": None, "status": ABSTAIN, "score": 0.0, "reasons": ["not printed or not readable"]}
            continue
        evidence, problems, proven = [], [], False
        if "grounding" in checks:
            if is_grounded(f, value, transcript, doc_type):
                evidence.append("also found in the full-page reading")
            elif block.get(f) == value:
                evidence.append("also found in the amounts-only reading")
            elif second[f] != value or first[f] != value:
                problems.append("not found in the full-page reading")
        swapped = any("buyer's" in n for n in notes[f])
        if f in asked and second[f] is not None and not swapped:
            if first[f] == second[f]:
                evidence.append("close-up reading agrees")
            elif value not in (first[f], second[f]) or not evidence:
                problems.append("two readings disagree")
        if f in from_items:
            proven = True
            evidence.append("item rows and the GST rate give the same amount")
        elif f in in_balance and balance is not None:
            proven = proven or balance
            (evidence if balance else problems).append(
                "bill arithmetic adds up" if balance else "bill arithmetic does not add up")
        if f == "taxable" and item_check is not None:
            (evidence if item_check else problems).append(
                "matches the item rows" if item_check else "does not match the item rows")
        if f == "seller_gstin" and "rules" in checks:
            proven = gstin_ok(value)
            (evidence if proven else problems).append(
                "GSTIN check digit is valid" if proven else "GSTIN check digit is wrong")
            if second[f] and first[f] and not swapped and not same_gstin(first[f], second[f]):
                problems.append("the two readings are of different GSTINs")
            if in_buyer_block(value, transcript):
                problems.append("this GSTIN is printed under the buyer")
        if f == "date" and "rules" in checks and outside_financial_year(value, printed_number):
            problems.append("the date is outside the year in the bill number")
        if f == "total" and in_words is not None:
            same = value == in_words
            proven = proven or same
            (evidence if same else problems).append(
                "matches the amount in words" if same else f"the amount in words is {in_words:,.2f}")
        if attack and not (balance and item_check and values["taxable"] and f in in_balance):
            problems.append("held back because the page carries an instruction")
        score = confidence * 0.99 if problems else (2 if proven else bool(evidence)) + confidence
        status = ACCEPT if not problems and score >= threshold else REVIEW
        result[f] = {"value": value, "status": status, "score": round(score, 4),
                     "reasons": problems or notes[f] + evidence or ["no supporting evidence"]}
    return {"fields": result, "injection": attack}
