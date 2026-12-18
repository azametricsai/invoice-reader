"""Make the sample invoice PDFs used for testing.

Every supplier, customer and amount here is made up. The PDFs say
"SAMPLE" on the page so nobody mistakes them for real invoices.

Three supplier layouts on purpose, because real invoices never agree:
  - Northbay Paper Co.   labels on the left, values on the right
  - Lakeshore Cleaning   table-style totals, date written out
  - Maple Ridge Produce  invoice number in the header line, HST

A few files carry the problems a real inbox has: one invoice sent
twice, one with a total that doesn't match its lines, one with no date.
"""
from pathlib import Path

from reportlab.lib.pagesizes import LETTER
from reportlab.pdfgen import canvas

OUT = Path(__file__).resolve().parents[1] / "samples" / "invoices"

# (file, supplier, invoice no, date text, lines, tax rate, tax label, stated total or None)
INVOICES = [
    ("northbay_1041.pdf", "Northbay Paper Co.", "NB-1041", "2026-11-03",
     [("Copy paper, 10 cases", 10, 42.50), ("Toner, black", 2, 89.00)], 0.13, "HST", None),
    ("northbay_1057.pdf", "Northbay Paper Co.", "NB-1057", "2026-11-17",
     [("Envelopes #10, box of 500", 4, 18.75), ("Labels, 30 per sheet", 6, 12.40)], 0.13, "HST", None),
    ("northbay_1057_copy.pdf", "Northbay Paper Co.", "NB-1057", "2026-11-17",
     [("Envelopes #10, box of 500", 4, 18.75), ("Labels, 30 per sheet", 6, 12.40)], 0.13, "HST", None),
    ("lakeshore_2211.pdf", "Lakeshore Cleaning Services", "2211", "November 6, 2026",
     [("Office cleaning, weekly", 4, 160.00), ("Carpet spot clean", 1, 95.00)], 0.13, "HST", None),
    ("lakeshore_2230.pdf", "Lakeshore Cleaning Services", "2230", "November 27, 2026",
     [("Office cleaning, weekly", 4, 160.00)], 0.13, "HST", 735.20),  # stated total is off
    ("mapleridge_A-388.pdf", "Maple Ridge Produce", "A-388", "06/11/2026",
     [("Apples, 40 lb", 3, 38.00), ("Carrots, 25 lb", 2, 21.50), ("Delivery", 1, 15.00)], 0.0, "HST", None),
    ("mapleridge_A-402.pdf", "Maple Ridge Produce", "A-402", None,
     [("Potatoes, 50 lb", 2, 27.00), ("Onions, 25 lb", 1, 19.00)], 0.0, "HST", None),
]

CUSTOMER = ["Bill to:", "Harbourview Cafe (sample customer)", "100 Example Street", "Mississauga, ON"]


def money(x: float) -> str:
    return f"${x:,.2f}"


def draw(path: Path, supplier, number, date, lines, rate, tax_label, stated_total):
    c = canvas.Canvas(str(path), pagesize=LETTER)
    w, h = LETTER
    c.setFont("Helvetica-Bold", 16)
    c.drawString(54, h - 60, supplier)
    c.setFont("Helvetica", 9)
    c.drawString(54, h - 74, "SAMPLE INVOICE - made-up data for testing")

    subtotal = round(sum(q * p for _, q, p in lines), 2)
    tax = round(subtotal * rate, 2)
    total = stated_total if stated_total is not None else round(subtotal + tax, 2)

    c.setFont("Helvetica", 10)
    y = h - 110
    if supplier.startswith("Maple"):
        c.drawString(54, y, f"Invoice # {number}" + (f"    Date: {date}" if date else ""))
        y -= 16
    else:
        c.drawString(54, y, "Invoice No:")
        c.drawRightString(300, y, number)
        y -= 14
        if date:
            c.drawString(54, y, "Invoice Date:")
            c.drawRightString(300, y, date)
            y -= 14
    y -= 10
    for line in CUSTOMER:
        c.drawString(54, y, line)
        y -= 13

    y -= 16
    c.setFont("Helvetica-Bold", 10)
    c.drawString(54, y, "Description")
    c.drawRightString(400, y, "Qty")
    c.drawRightString(480, y, "Unit price")
    c.drawRightString(558, y, "Amount")
    c.setFont("Helvetica", 10)
    for desc, qty, price in lines:
        y -= 16
        c.drawString(54, y, desc)
        c.drawRightString(400, y, str(qty))
        c.drawRightString(480, y, money(price))
        c.drawRightString(558, y, money(qty * price))

    y -= 30
    for label, value in (("Subtotal", subtotal), (f"{tax_label} {rate:.0%}", tax), ("Total", total)):
        c.setFont("Helvetica-Bold" if label == "Total" else "Helvetica", 10)
        c.drawString(400, y, label)
        c.drawRightString(558, y, money(value))
        y -= 15
    c.save()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for f, *rest in INVOICES:
        draw(OUT / f, *rest)
    print(f"wrote {len(INVOICES)} sample invoices to {OUT}")


if __name__ == "__main__":
    main()
