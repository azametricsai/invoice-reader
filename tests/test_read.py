from datetime import date
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from invoice_reader import check, parse_text, read_folder, read_invoice

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_reads_every_sample():
    assert len(read_folder(SAMPLES)) == 9


def test_label_layout():
    inv = read_invoice(SAMPLES / "northbay_1041.pdf")
    assert inv.supplier == "Northbay Paper Co."
    assert inv.number == "NB-1041"
    assert inv.date == date(2026, 11, 3)
    assert inv.subtotal == 603.00
    assert inv.tax == 78.39
    assert inv.total == 681.39
    assert len(inv.lines) == 2


def test_written_out_date():
    inv = read_invoice(SAMPLES / "lakeshore_2211.pdf")
    assert inv.number == "2211"
    assert inv.date == date(2026, 11, 6)


def test_number_in_header_line_and_day_first_date():
    inv = read_invoice(SAMPLES / "mapleridge_A-388.pdf")
    assert inv.number == "A-388"
    assert inv.date == date(2026, 11, 6)
    assert inv.tax == 0.0
    assert len(inv.lines) == 3


def test_missing_date_stays_empty():
    inv = read_invoice(SAMPLES / "mapleridge_A-402.pdf")
    assert inv.date is None
    assert inv.number == "A-402"


def test_scan_and_broken_file_are_flagged_not_fatal(tmp_path):
    page = Canvas(str(tmp_path / "scan.PDF"))
    page.rect(50, 50, 200, 200, fill=1)  # a page with a picture and no text
    page.save()
    (tmp_path / "broken.pdf").write_bytes(b"%PDF-1.4 cut off")
    broken, scan = read_folder(tmp_path)
    assert check(scan) == ["no text in the PDF, probably a scan"]
    assert check(broken) == ["could not open the PDF (damaged or password protected)"]
    assert scan.total is None and broken.supplier is None


def test_other_words_for_subtotal_and_total():
    inv = parse_text("Hill & Co\nInvoice # 55\nDate: 2026-12-01\nTape 2 3.50 7.00\n"
                     "SUB-TOTAL 7.00\nHST 13% 0.91\nTotal HST 0.91\nAmount due $7.91")
    assert (inv.subtotal, inv.tax, inv.total) == (7.00, 0.91, 7.91)
    inv = parse_text("Hill & Co\nSub total 7.00\nGST 0.35\nTotal due 7.35\nBalance due 0.00")
    assert (inv.subtotal, inv.total) == (7.00, 7.35)  # the invoice total, not what's left to pay


def test_gst_and_pst_lines_are_added_together():
    inv = parse_text("Prairie Supply\nInvoice # P-9\nDate: 2026-12-04\nGloves 10 4.00 40.00\n"
                     "Subtotal 40.00\nGST 5% 2.00\nPST 7% 2.80\nTotal 44.80")
    assert inv.tax == 4.80
    assert check(inv) == []
    inv = parse_text("Fleuve Ltee\nSubtotal 100.00\nGST 5% 5.00\nQST 9.975% 9.98\nTotal 114.98")
    assert inv.tax == 14.98


def test_short_month_names():
    assert parse_text("X\nDate: Nov 3, 2026").date == date(2026, 11, 3)
    assert parse_text("X\nInvoice Date: Dec. 14, 2026").date == date(2026, 12, 14)
    assert parse_text("X\nDate: Sept 3, 2026").date is None  # not a form we know: left empty


def test_hours_and_part_quantities():
    inv = parse_text("Westend Repairs\nInvoice # W-31\nDate: 2026-12-09\nLabour 2.5 48.00 120.00\n"
                     "Cable 3 1.25 3.75\nDelivery 0.75 40.00 35.00\nSubtotal 158.75\nHST 20.64\nTotal 179.39")
    assert [q for _, q, *_ in inv.lines] == [2.5, 3, 0.75]
    assert check(inv) == ["line 'Delivery': 0.75 x $40.00 is $30.00, invoice says $35.00"]


def test_amount_due_layout_with_hours():
    inv = read_invoice(SAMPLES / "westend_W-124.pdf")
    assert (inv.number, inv.date) == ("W-124", date(2026, 12, 4))
    assert (inv.subtotal, inv.tax, inv.total) == (348.75, 45.34, 394.09)
    assert inv.lines[1][1:] == (2.5, 92.0, 245.0)


def test_quantity_with_thousands_separator():
    inv = parse_text("Northbay Paper Co.\nInvoice No: NB-2001\nDate: 2026-12-10\nShipping labels 1,200 0.05 60.00\n"
                     "Copy paper 2,500.5 0.02 50.01\nTape 4 2.25 9.00\nSubtotal 119.01\nHST 15.47\nTotal 134.48")
    assert [line[1] for line in inv.lines] == [1200, 2500.5, 4]
    assert check(inv) == []


def test_supplier_skips_headings_and_prefers_a_label():
    assert parse_text("TAX INVOICE\nPage 1 of 1\nHarbour Signs Ltd\nInvoice # 9\nTotal 10.00").supplier == "Harbour Signs Ltd"
    assert parse_text("ACME\nSupplier: Acme Tools Inc.\nInvoice # 9\nTotal 10.00").supplier == "Acme Tools Inc."
    blank = parse_text("Invoice\nInvoice # 9\nDate: 2026-12-01\nTape 2 3.50 7.00\nSubtotal 7.00\nHST 0.91\nTotal 7.91")
    assert blank.supplier is None
    assert check(blank) == ["missing supplier name"]
