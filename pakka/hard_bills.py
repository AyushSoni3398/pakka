import os
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .bills import BUYERS, FOOTERS, FONT_DIR, FONTS, GOODS, SHOPS, damage, fake_gstin

OWN_FONTS = Path(__file__).parent / "fonts"
KINDS = ["hindi", "hindi_digits", "mixed_rates", "discount", "freight", "old_balance", "buyer_first",
         "amount_in_words", "handwritten", "bill_of_supply", "many_items", "charge_after_tax"]
HINDI_SHOPS = ["शर्मा किराना स्टोर", "गुप्ता इलेक्ट्रिकल्स", "बिरसा हार्डवेयर मार्ट", "अन्नपूर्णा ट्रेडर्स", "न्यू लक्ष्मी स्टेशनर्स"]
HINDI_BUYERS = ["वर्मा जनरल स्टोर", "उरांव एंटरप्राइजेज", "दास एंड संस"]
HINDI_GOODS = ["बासमती चावल 5 किलो", "सरसों तेल 1 लीटर", "एलईडी बल्ब", "अरहर दाल 1 किलो", "वॉल पुट्टी 5 किलो", "चाय 500 ग्राम",
               "सीलिंग फैन", "कॉपी 200 पेज", "स्विच बोर्ड"]
HINDI = {"title": "कर बीजक (Tax Invoice)", "no": "बिल सं.", "date": "दिनांक", "buyer": "ग्राहक", "item": "विवरण", "qty": "मात्रा",
         "rate": "दर", "amount": "राशि", "taxable": "कर योग्य मूल्य", "total": "कुल देय राशि", "sign": "हस्ताक्षर",
         "foot": "बिका हुआ माल वापस नहीं होगा।", "round": "पूर्णांकन"}
ENGLISH = {"title": "TAX INVOICE", "no": "Invoice No", "date": "Date", "buyer": "Buyer", "item": "Item", "qty": "Qty",
           "rate": "Rate", "amount": "Amount", "taxable": "Taxable value", "total": "Grand Total", "sign": "Authorised signatory",
           "round": "Round off"}
WORDINGS = {
    "dev": {"discount": "Less: Discount", "freight": "Freight", "old": "Previous balance", "net": "Net payable",
            "after": "Delivery charges", "gross": "Sub total", "to": "Bill to"},
    "test": {"discount": "Trade discount", "freight": "Packing and forwarding", "old": "Old dues", "net": "Total outstanding",
             "after": "Loading charges", "gross": "Gross amount", "to": "Consignee"},
}
DAMAGE = ["clean", "tilt", "blur", "crumpled_light", "photocopy"]
ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen "
        "seventeen eighteen nineteen").split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()


def number_words(n):
    parts = []
    for size, name in ((10**7, "crore"), (10**5, "lakh"), (1000, "thousand"), (100, "hundred")):
        if n >= size:
            parts += [number_words(n // size), name]
            n %= size
    if n >= 20:
        parts.append(TENS[n // 10])
        n %= 10
    if n or not parts:
        parts.append(ONES[n])
    return " ".join(parts)


def indian_commas(value):
    whole, paise = f"{value:.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    while len(head) > 2:
        head, tail = head[:-2], f"{head[-2:]},{tail}"
    return f"{head + ',' if head else ''}{tail}.{paise}"


def hard_facts(rng, kind, split):
    hindi = kind.startswith("hindi")
    words = WORDINGS[split]
    goods = rng.sample(HINDI_GOODS if hindi else GOODS, rng.randint(2, 5))
    if kind == "many_items":
        goods = [f"{g} {tag}" for g in GOODS for tag in ("Std", "Pro")][:rng.randint(14, 20)]
    top = 30000 if kind == "amount_in_words" else 1500
    items = [(g, rng.randint(1, 24), rng.randrange(20, top, 5) + rng.choice([0, 0.5])) for g in goods]
    gross = round(sum(q * r for _, q, r in items), 2)
    rates = [rng.choice([5, 12, 18])] * len(items)
    if kind == "mixed_rates":
        rates = [(5, 18, 12)[i % 3] for i in range(len(items))]
    before, after, taxable = [], [], gross
    if kind == "discount":
        cut = round(gross * rng.choice([2, 5, 10]) / 100, 2)
        taxable = round(gross - cut, 2)
        before = [(words["gross"], gross), (words["discount"], -cut)]
    if kind == "freight":
        fee = float(rng.randrange(50, 900, 10))
        taxable = round(gross + fee, 2)
        before = [(words["gross"], gross), (words["freight"], fee)]
    slabs = {}
    for (_, q, r), rate in zip(items, rates):
        slabs[rate] = slabs.get(rate, 0) + q * r
    if len(slabs) == 1:
        slabs = {rates[0]: taxable}
    interstate = rng.random() < 0.3 and kind != "mixed_rates"
    halves = {rate: round(base * rate / 200, 2) for rate, base in slabs.items()}
    half = round(sum(halves.values()), 2)
    full = round(sum(base * rate / 100 for rate, base in slabs.items()), 2)
    fee = float(rng.randrange(40, 600, 10)) if kind == "charge_after_tax" else 0
    if fee:
        after = [(words["after"], fee)]
    exact = taxable + (0 if kind == "bill_of_supply" else full if interstate else 2 * half) + fee
    rounded = rng.random() < 0.5
    total = float(round(exact)) if rounded else round(exact, 2)
    if rounded:
        after = after + [(None, round(total - exact, 2))]
    day, month = rng.randint(1, 28), rng.randint(4, 11)
    no_tax = kind == "bill_of_supply"
    truth = {"invoice_no": rng.choice(["INV-", "GST/26-27/", "RJ-", "26/"]) + str(rng.randint(101, 98999)),
             "date": f"{day:02d}/{month:02d}/2026", "seller_gstin": fake_gstin(rng, "20"),
             "taxable": None if no_tax else taxable, "cgst": None if interstate or no_tax else half,
             "sgst": None if interstate or no_tax else half, "igst": full if interstate and not no_tax else None, "total": total}
    return {"truth": truth, "items": items, "rates": rates, "halves": halves, "before": before, "after": after,
            "interstate": interstate, "date_text": f"{day:02d}{rng.choice('/-.')}{month:02d}{rng.choice('/-')}2026".replace(".", "/"),
            "shop": rng.choice(HINDI_SHOPS if hindi else SHOPS), "buyer": rng.choice(HINDI_BUYERS if hindi else BUYERS),
            "buyer_gstin": fake_gstin(rng, "19" if interstate else "20"),
            "footer": HINDI["foot"] if hindi else rng.choice(FOOTERS), "old": float(rng.randrange(300, 9000, 50)),
            "comma": rng.random() < 0.6 or kind == "amount_in_words"}


def draw_hard_bill(facts, kind, split):
    t, words = facts["truth"], WORDINGS[split]
    hindi = kind.startswith("hindi")
    say = HINDI if hindi else ENGLISH
    if hindi:
        path = OWN_FONTS / ("TiroDevanagariHindi-Regular.ttf" if kind == "hindi_digits" else "Hind-Regular.ttf")
    elif kind == "handwritten":
        path = OWN_FONTS / "Kalam-Regular.ttf"
    else:
        path = os.path.join(FONT_DIR, FONTS["serif" if split == "test" else "sans"])
    printed = path if hindi else os.path.join(FONT_DIR, FONTS["sans"])
    size = 26 if hindi or kind == "handwritten" else 18 if kind == "many_items" else 22
    img = Image.new("RGB", (1100, 1800), "white")
    d = ImageDraw.Draw(img)
    left, right, y = 60, 1040, 40
    ink = "#1c2f7a" if kind == "handwritten" else "black"

    def digits(text):
        return text.translate(str.maketrans("0123456789", "०१२३४५६७८९")) if kind == "hindi_digits" else text

    def money(value):
        text = indian_commas(abs(value)) if facts["comma"] else f"{abs(value):.2f}"
        return digits(("-" if value < 0 else "") + text)

    def put(x, text, anchor="la", grow=0, face=None, fill="black"):
        d.text((x, y), text, font=ImageFont.truetype(str(face or printed), size + grow), fill=fill, anchor=anchor)

    def pair(x, label, value, anchor="la"):
        if kind != "handwritten":
            return put(x, f"{label}: {value}", anchor)
        wide = d.textlength(f"{label}: ", font=ImageFont.truetype(str(printed), size - 5))
        put(x, f"{label}:", grow=-5)
        put(x + wide + 6, value, face=path, fill=ink)

    def buyer_block():
        nonlocal y
        pair(left, words["to"] if kind == "buyer_first" else say["buyer"], facts["buyer"]); y += size + 12
        pair(left, "GSTIN", facts["buyer_gstin"]); y += size + 22

    if kind == "buyer_first":
        put(550, say["title"], "ma"); y += size + 20
        buyer_block()
        put(left, "Sold by", grow=-3); y += size + 8
        put(left, facts["shop"], grow=8); y += size + 24
    else:
        put(550, facts["shop"], "ma", grow=14); y += size + 34
        put(550, "मेन रोड, रांची" if hindi else "Main Road, Ranchi, Jharkhand", "ma", grow=-3); y += size + 10
        put(550, "BILL OF SUPPLY" if kind == "bill_of_supply" else say["title"], "ma"); y += size + 20
    if kind == "bill_of_supply":
        put(550, "Composition taxable person, not eligible to collect tax on supplies", "ma", grow=-5); y += size + 12
    pair(left, "GSTIN", t["seller_gstin"]); y += size + 14
    pair(left, say["no"], digits(t["invoice_no"]))
    pair(right - 260 if kind == "handwritten" else right, say["date"], digits(facts["date_text"]), "ra"); y += size + 14
    if kind != "buyer_first":
        buyer_block()

    show_rate = kind in ("mixed_rates", "many_items")
    columns = [left + 6, 640, 800, right - 6]
    heads = [say["item"], say["qty"], say["rate"], say["amount"]]
    d.line((left, y, right, y), fill="black", width=2); y += 8
    for x, head, anchor in zip(columns, heads, ["la", "ra", "ra", "ra"]):
        put(x, head, anchor)
    if show_rate:
        put(520, "GST %", "ra")
    y += size + 14
    d.line((left, y, right, y), fill="black", width=2)
    for (name, q, r), rate in zip(facts["items"], facts["rates"]):
        y += 8
        for x, cell, anchor in zip(columns, [name, digits(str(q)), money(r), money(q * r)], ["la", "ra", "ra", "ra"]):
            put(x, cell, anchor, face=path, fill=ink)
        if show_rate:
            put(520, f"{rate}%", "ra")
        y += size + 8
    y += 6
    d.line((left, y, right, y), fill="black", width=2); y += 16

    rows = list(facts["before"])
    if t["taxable"] is not None:
        rows.append((say["taxable"], t["taxable"]))
    if kind == "mixed_rates":
        for rate in sorted(facts["halves"]):
            rows += [(f"CGST {rate / 2:g}%", facts["halves"][rate]), (f"SGST {rate / 2:g}%", facts["halves"][rate])]
        rows += [("Total CGST", t["cgst"]), ("Total SGST", t["sgst"])]
    else:
        rate = facts["rates"][0]
        if t["igst"] is not None:
            rows.append((digits(f"IGST @ {rate}%"), t["igst"]))
        if t["cgst"] is not None:
            rows += [(digits(f"CGST @ {rate / 2:g}%"), t["cgst"]), (digits(f"SGST @ {rate / 2:g}%"), t["sgst"])]
    rows += [(label or say["round"], value) for label, value in facts["after"]]
    rows.append((say["total"], t["total"]))
    if kind == "old_balance":
        rows += [(words["old"], facts["old"]), (words["net"], round(t["total"] + facts["old"], 2))]
    last = y
    for label, value in rows:
        put(800, label, "ra")
        put(right - 6, money(value), "ra", face=path, fill=ink)
        last = y
        y += size + 12
    y += 14
    if kind == "amount_in_words":
        whole, paise = divmod(round(t["total"] * 100), 100)
        text = "Rupees " + number_words(whole) + (f" and {number_words(paise)} paise" if paise else "") + " only"
        put(left, text.title().replace(" And ", " and "), grow=-6); y += size + 18
    put(left, facts["footer"], grow=-4); y += size + 16
    put(right, say["sign"], "ra", grow=-4); y += size + 40
    return img.crop((0, 0, 1100, y)), last


def make_hard_set(folder, split, count, seed, name):
    os.makedirs(folder, exist_ok=True)
    pages = []
    for i in range(count):
        rng = random.Random(seed * 100003 + i)
        kind, look = KINDS[i % len(KINDS)], DAMAGE[(i // len(KINDS)) % len(DAMAGE)]
        facts = hard_facts(rng, kind, split)
        img, last_row = draw_hard_bill(facts, kind, split)
        path = os.path.join(folder, f"{name}_{i:03d}.png")
        damage(img, look, rng, last_row).save(path)
        pages.append({"id": f"{name}_{i:03d}", "doc_type": "gst_bill", "group": "gst_hard", "split": split,
                      "image": path, "condition": kind, "layout": look, "truth": facts["truth"]})
    return pages
