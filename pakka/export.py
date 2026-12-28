from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .guard import ACCEPT, REVIEW
from .match import compare, repeats
from .schema import FIELDS, GST

HEADINGS = {"invoice_no": "Invoice number", "date": "Date", "seller_gstin": "Seller GSTIN", "taxable": "Taxable value",
            "cgst": "CGST", "sgst": "SGST", "igst": "IGST", "total": "Total"}
CHECK = PatternFill("solid", fgColor="FDF0DC")


def sheet_rows(verdicts):
    rows = []
    for (name, verdict), earlier in zip(verdicts, repeats(verdicts)):
        fields = verdict["fields"]
        waiting = [f for f in FIELDS[GST] if fields[f]["status"] == REVIEW]
        values = [fields[f]["value"] if fields[f]["status"] == ACCEPT else None for f in FIELDS[GST]]
        notes = "; ".join(f"{HEADINGS[f]}: read as {fields[f]['value']}" for f in waiting)
        status = f"Check {len(waiting)}" if waiting else "Ready"
        if earlier:
            status, notes = "Repeated bill", f"Same GSTIN and invoice number as {earlier}" + (f"; {notes}" if notes else "")
        rows.append([name, *values, status, notes])
    return rows


def safe(value):
    return "'" + value if isinstance(value, str) and value.startswith(("=", "+", "-", "@")) else value


def save_workbook(verdicts, path, entries=None):
    book = Workbook()
    sheet = book.active
    sheet.title = "Purchase bills"
    sheet.append(["Bill", *HEADINGS.values(), "Status", "Values a person must check"])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for (_, verdict), row in zip(verdicts, sheet_rows(verdicts)):
        sheet.append([safe(v) for v in row])
        for column, f in enumerate(FIELDS[GST], 2):
            cell = sheet.cell(sheet.max_row, column)
            if verdict["fields"][f]["status"] == REVIEW:
                cell.fill = CHECK
            if isinstance(cell.value, float):
                cell.number_format = "#,##0.00"
    for column, width in zip("ABCDEFGHIJK", (22, 18, 12, 19, 14, 12, 12, 12, 14, 10, 70)):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "B2"
    if entries is not None:
        results, missing = compare(verdicts, entries)
        second = book.create_sheet("GSTR-2B check")
        second.append(["Bill", "Seller GSTIN", "Invoice number", "Result", "Detail"])
        for (name, verdict), (result, detail) in zip(verdicts, results):
            second.append([safe(v) for v in (name, verdict["fields"]["seller_gstin"]["value"], verdict["fields"]["invoice_no"]["value"],
                                             result, detail)])
        for e in missing:
            second.append(["", e["seller_gstin"], safe(e["invoice_no"]), "In GSTR-2B, no bill here", f"taxable value {e['taxable']:,.2f}"])
        for cell in second[1]:
            cell.font = Font(bold=True)
        for column, width in zip("ABCDE", (22, 19, 18, 30, 80)):
            second.column_dimensions[column].width = width
        second.freeze_panes = "A2"
    book.save(path)
    return path
