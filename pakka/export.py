from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

from .guard import ACCEPT, REVIEW
from .schema import FIELDS, GST

HEADINGS = {"invoice_no": "Invoice number", "date": "Date", "seller_gstin": "Seller GSTIN", "taxable": "Taxable value",
            "cgst": "CGST", "sgst": "SGST", "igst": "IGST", "total": "Total"}
CHECK = PatternFill("solid", fgColor="FDF0DC")


def sheet_rows(verdicts):
    rows = []
    for name, verdict in verdicts:
        fields = verdict["fields"]
        waiting = [f for f in FIELDS[GST] if fields[f]["status"] == REVIEW]
        values = [fields[f]["value"] if fields[f]["status"] == ACCEPT else None for f in FIELDS[GST]]
        notes = "; ".join(f"{HEADINGS[f]}: read as {fields[f]['value']}" for f in waiting)
        rows.append([name, *values, f"Check {len(waiting)}" if waiting else "Ready", notes])
    return rows


def save_workbook(verdicts, path):
    book = Workbook()
    sheet = book.active
    sheet.title = "Purchase bills"
    sheet.append(["Bill", *HEADINGS.values(), "Status", "Values a person must check"])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for (_, verdict), row in zip(verdicts, sheet_rows(verdicts)):
        sheet.append(["'" + v if isinstance(v, str) and v[:1] in "=+-@" else v for v in row])
        for column, f in enumerate(FIELDS[GST], 2):
            cell = sheet.cell(sheet.max_row, column)
            if verdict["fields"][f]["status"] == REVIEW:
                cell.fill = CHECK
            if isinstance(cell.value, float):
                cell.number_format = "#,##0.00"
    for column, width in zip("ABCDEFGHIJK", (22, 18, 12, 19, 14, 12, 12, 12, 14, 10, 70)):
        sheet.column_dimensions[column].width = width
    sheet.freeze_panes = "B2"
    book.save(path)
    return path
