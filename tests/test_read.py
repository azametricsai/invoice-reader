from datetime import date
from pathlib import Path

from reportlab.pdfgen.canvas import Canvas

from invoice_reader import check, read_folder, read_invoice

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_reads_every_sample():
    assert len(read_folder(SAMPLES)) == 7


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
