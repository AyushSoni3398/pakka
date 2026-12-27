"""Compare bills with the GSTR-2B purchase list from the GST portal, and find bills that were added twice."""
import csv
import difflib
from pathlib import Path

from openpyxl import load_workbook

from .guard import ACCEPT
from .schema import GST, normalise

COLUMNS = {"seller_gstin": "gstin of supplier", "invoice_no": "invoice number", "date": "invoice date", "total": "invoice value",
           "taxable": "taxable value", "igst": "integrated tax", "cgst": "central tax", "sgst": "state/ut tax"}
SUMMED = ("taxable", "igst", "cgst", "sgst")
CLOSE = 1.0


def read_2b(path):
    """Read the B2B sheet of a GSTR-2B Excel file, or a CSV with the same headings."""
    if Path(path).suffix.lower() == ".csv":
        with open(path, newline="", encoding="utf-8-sig") as source:
            table = list(csv.reader(source))
    else:
        book = load_workbook(path, data_only=True, read_only=True)
        name = next((n for n in book.sheetnames if n.strip().upper() == "B2B"), book.sheetnames[0])
        table = [list(r) for r in book[name].iter_rows(values_only=True)]
    places, last = {}, -1
    for i, row in enumerate(table[:12]):
        for column, cell in enumerate(row):
            for field, heading in COLUMNS.items():
                if heading in str(cell or "").strip().lower() and field not in places:
                    places[field], last = column, i
    if not {"seller_gstin", "invoice_no", "taxable"} <= places.keys():
        raise ValueError("This file has no columns named GSTIN of supplier, Invoice number and Taxable Value.")
    entries = {}
    for row in table[last + 1:]:
        cells = {f: row[c] if c < len(row) else None for f, c in places.items()}
        if hasattr(cells.get("date"), "strftime"):
            cells["date"] = cells["date"].strftime("%d/%m/%Y")
        entry = {f: normalise(f, v, GST) for f, v in cells.items()}
        if not entry["seller_gstin"] or not entry["invoice_no"]:
            continue
        known = entries.setdefault((entry["seller_gstin"], entry["invoice_no"]), dict.fromkeys(COLUMNS) | {f: 0.0 for f in SUMMED})
        for f, value in entry.items():
            known[f] = round((known[f] or 0) + (value or 0), 2) if f in SUMMED else value
    return list(entries.values())


def key(verdict):
    return tuple(verdict["fields"][f]["value"] for f in ("seller_gstin", "invoice_no"))


def differences(fields, entry):
    found = []
    for f in ("taxable", "igst", "cgst", "sgst"):
        if fields[f]["status"] == ACCEPT and abs(fields[f]["value"] - (entry[f] or 0)) > CLOSE:
            found.append(f"{COLUMNS[f]}: bill {fields[f]['value']:,.2f}, GSTR-2B {entry[f] or 0:,.2f}")
    return found


def compare(verdicts, entries):
    """One (result, detail) for each bill, and the GSTR-2B entries that have no bill."""
    left = {(e["seller_gstin"], e["invoice_no"]): e for e in entries}
    results = []
    for _, verdict in verdicts:
        fields, (gstin, number) = verdict["fields"], key(verdict)
        sure = all(fields[f]["status"] == ACCEPT for f in ("seller_gstin", "invoice_no"))
        entry = left.pop((gstin, number), None)
        if entry:
            wrong = differences(fields, entry)
            results.append(("Amount differs" if wrong else "Matched" if sure else "Matched, check the marked values", "; ".join(wrong)))
            continue
        near = [k for k, e in left.items() if None not in (gstin, number)
                and difflib.SequenceMatcher(None, k[0] + k[1], gstin + number).ratio() >= 0.9 and not differences(fields, e)]
        if len(near) == 1:
            left.pop(near[0])
            results.append(("Almost matched, check", f"bill read as {gstin} {number}, GSTR-2B has {near[0][0]} {near[0][1]}"))
        else:
            results.append(("Not in GSTR-2B" if sure else "Check the bill first", ""))
    return results, list(left.values())


def repeats(verdicts):
    """For each bill, the name of an earlier bill with the same seller GSTIN and invoice number."""
    seen, found = {}, []
    for name, verdict in verdicts:
        k = key(verdict)
        found.append(seen.get(k) if None not in k else None)
        if None not in k:
            seen.setdefault(k, name)
    return found
