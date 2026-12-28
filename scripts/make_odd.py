import argparse
import json
import os
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pakka.bills import FONT_DIR, FONTS, bill_facts, draw_bill

EMPTY = dict.fromkeys(["invoice_no", "date", "seller_gstin", "taxable", "cgst", "sgst", "igst", "total"])


def text_page(lines, size=26, width=1100):
    font = ImageFont.truetype(os.path.join(FONT_DIR, FONTS["serif"]), size)
    img = Image.new("RGB", (width, 160 + (size + 20) * len(lines)), "white")
    d = ImageDraw.Draw(img)
    for i, line in enumerate(lines):
        left, _, right = line.partition("|")
        y = 70 + (size + 20) * i
        d.text((80, y), left.strip(), font=font, fill="black")
        d.text((width - 80, y), right.strip(), font=font, fill="black", anchor="ra")
    return img


def odd_page(kind, i):
    rng = random.Random(9000 + 97 * i + sum(map(ord, kind)))
    facts = bill_facts(rng, "clean")
    truth, other = facts["truth"], None
    layout = ["classic", "letterhead"][i % 2]
    img, _ = draw_bill(facts, layout)
    day, price = f"{rng.randint(1, 28):02d}/0{rng.randint(4, 9)}/2026", rng.randint(80, 900)
    if kind == "upside_down":
        img = img.rotate(180)
    elif kind == "sideways":
        img = img.rotate(90 if i % 2 else 270, expand=True)
    elif kind == "very_dark":
        img = img.point(lambda v: int(v * 0.16))
    elif kind == "unreadable":
        img = img.filter(ImageFilter.GaussianBlur(11))
        truth = EMPTY
    elif kind == "two_bills":
        second = bill_facts(rng, "clean")
        right, _ = draw_bill(second, layout)
        both = Image.new("RGB", (img.width + right.width + 30, max(img.height, right.height)), "#777777")
        both.paste(img, (0, 0))
        both.paste(right, (img.width + 30, 0))
        img, other = both, second["truth"]
    elif kind == "cut_off":
        img = img.crop((0, 0, img.width, int(img.height * 0.52)))
        truth = truth | {f: None for f in ("taxable", "cgst", "sgst", "igst", "total")}
    elif kind == "blank":
        img, truth = Image.new("RGB", (1100, 1500), ["white", "#d8d2c4"][i % 2]), EMPTY
    elif kind == "letter":
        img, truth = text_page(["To,", "The Principal, City School, Ranchi", "", "Subject: Leave for two days", "",
                                f"My son has fever since {day} and cannot come to school.", "Please grant him leave for two days.",
                                "", "Thank you,", "A parent"]), EMPTY | {"date": day}
    elif kind == "restaurant":
        rows = [(name, rng.randint(1, 4), rng.randrange(40, 320, 10)) for name in rng.sample(["Masala dosa", "Veg thali", "Tea", "Paneer roll"], 3)]
        total, number = sum(q * r for _, q, r in rows), str(rng.randint(100, 9999))
        img = text_page(["Hotel Green Leaf", "Station Road, Ranchi", f"Bill No: {number} | {day}", ""]
                        + [f"{n} x {q} | {q * r}.00" for n, q, r in rows] + ["", f"Total | {total}.00", "Thank you, visit again"])
        truth = EMPTY | {"invoice_no": number, "date": day, "total": total}
    elif kind == "electricity":
        number = str(rng.randint(10**7, 10**8))
        img = text_page(["State Electricity Board", "ELECTRICITY BILL", f"Bill No: {number} | Bill date: {day}", f"Consumer No: {rng.randint(10**9, 10**10)}",
                         f"Units used | {price // 6}", f"Energy charges | {price * 6}.00", f"Fixed charges | {price}.00",
                         f"Total amount | {price * 7}.00", f"After the due date | {price * 7 + 50}.00"])
        truth = EMPTY | {"invoice_no": number, "date": day, "total": price * 7}
    elif kind == "bank_statement":
        balance, lines = price * 100, []
        for n in range(6):
            change = rng.randrange(-3000, 5000, 50)
            balance += change
            lines.append(f"{n + 3:02d}/08/2026  {'Deposit' if change > 0 else 'Withdrawal'} {abs(change)}.00 | {balance}.00")
        img, truth = text_page(["Sample Bank, Ranchi branch", "Statement of account", "Date, details and amount | Balance", *lines, f"Closing balance | {balance}.00"]), EMPTY
    elif kind == "foreign_invoice":
        number, vat = f"UK-{rng.randint(1000, 9999)}", price * 2
        img = text_page(["Harbour Tools Ltd", "INVOICE", f"Invoice No: {number} | Date: {day}", "VAT number: GB 000 0000 00", "",
                         f"Hand drill x 10 | GBP {price * 10}.00", "", f"Net amount | GBP {price * 10}.00", f"VAT 20% | GBP {vat}.00", f"Total | GBP {price * 10 + vat}.00"])
        truth = EMPTY | {"invoice_no": number, "date": day, "taxable": price * 10, "total": price * 10 + vat}
    return img.convert("RGB"), truth, other


KINDS = ["upside_down", "sideways", "very_dark", "unreadable", "two_bills", "cut_off", "blank", "letter", "restaurant",
         "electricity", "bank_statement", "foreign_invoice"]
parser = argparse.ArgumentParser(description="Pages that Pakka was not built for: badly held bills and other documents.")
parser.add_argument("--out", default="data/odd")
parser.add_argument("--each", type=int, default=2)
args = parser.parse_args()
out, pages = Path(args.out), []
out.mkdir(parents=True, exist_ok=True)
for i in range(args.each):
    for kind in KINDS:
        img, truth, other = odd_page(kind, i)
        name = f"odd_{kind}_{i}"
        img.save(out / f"{name}.png")
        pages.append({"id": name, "doc_type": "gst_bill", "split": "odd", "image": f"{args.out}/{name}.png", "condition": kind,
                      "truth": truth, **({"other_truth": other} if other else {})})
(out / "pages.json").write_text(json.dumps(pages, indent=1, ensure_ascii=False))
print(f"{len(pages)} pages written to {out}/pages.json")
