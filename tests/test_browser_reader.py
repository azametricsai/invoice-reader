"""The demo page has its own copy of the rules (docs/reader.js). It has to agree with the Python one."""
import csv
import io
import json
import shutil
import subprocess
from pathlib import Path

import pdfplumber
import pytest
from reportlab.pdfgen.canvas import Canvas

from invoice_reader import build_report, parse_text, read_invoice
from invoice_reader.__main__ import main

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "samples" / "invoices"

pytestmark = pytest.mark.skipif(not shutil.which("node"), reason="needs node")

ODD = {
    "empty.pdf": "",
    "bad_line.pdf": "Acme Ltd\nInvoice # 7\nDate: 31/02/2026\nBolt 2 $5.00 $12.00\nCrate 3 $1,250.50 $3,751.50\n"
                    "Subtotal $3,700.00\nHST 13% $481.00\nTotal $4,100.00",
    "first.pdf": "Acme  Ltd\nInvoice No: a8\nInvoice Number: B-9\nInvoice Date: March 5, 2026\n"
                 "Paper 4 10.00 40.00\nSubtotal 40.00\nGST 2.00\nTotal 42.00",
    "repeat.pdf": "ACME LTD\nInvoice No. B-10\nDate 2026-03-05\nPaper 4 10.00 40.00\nSubtotal 40.00\nTax 2.00\nTotal 42.00",
    "due.pdf": "Hill & Co\nInvoice # 55\nDate: 2026-12-01\nTape 2 3.50 7.00\nSub-total 7.00\nHST 13% 0.91\n"
               "TOTAL HST 0.91\nAmount Due $7.91",
    "two_taxes.pdf": "Prairie Supply\nInvoice # P-9\nDate: 2026-12-04\nGloves 10 4.00 40.00\nSubtotal 40.00\n"
                     "GST 5% 2.00\nPST 7% 2.80\nQST 9.975% 0.01\nTotal $44.80",
    "short_month.pdf": "Hill & Co\nInvoice # 56\nDate: Dec. 14, 2026\nTape 2 3.50 7.00\nSubtotal 7.00\nTax 0.91\nTotal 7.91",
    "odd_month.pdf": "Hill & Co\nInvoice # 57\nDate: Sept 3, 2026\nSubtotal 7.00\nTax 0.91\nTotal 7.91",
    "hours.pdf": "Westend Repairs\nInvoice # W-31\nDate: 2026-12-09\nLabour 2.5 48.00 120.00\nCable 3 1.25 3.75\n"
                 "Delivery 0.75 40.00 35.00\nSubtotal 158.75\nHST 20.64\nTotal 179.39",
    "big_qty.pdf": "Northbay Paper Co.\nInvoice No: NB-2001\nDate: 2026-12-10\nShipping labels 1,200 0.05 60.00\n"
                   "Copy paper 2,500 0.02 55.00\nSubtotal 115.00\nHST 14.95\nTotal 129.95",
    "heading.pdf": "TAX INVOICE\nPage 1 of 2\nHarbour Signs Ltd\nInvoice # H-4\nDate: 2026-12-11\nSign 1 120.00 120.00\n"
                   "Subtotal 120.00\nHST 15.60\nTotal 135.60",
    "labelled.pdf": "HS\nBilled from: Harbour Signs Ltd\nInvoice # H-5\nDate: 2026-12-12\nSubtotal 50.00\nHST 6.50\nTotal 56.50",
    "no_supplier.pdf": "INVOICE\nInvoice # 77\nDate: 2026-12-12\nSubtotal 50.00\nHST 6.50\nTotal 56.50",
    "credit.pdf": "Beta Inc\nInvoice # C-1\nDate: Smarch 3, 2026\nSubtotal -40.00\nTax -5.20\nTotal -45.00",
}


def both(texts: dict[str, str]) -> tuple[dict, dict]:
    python = build_report([parse_text(t, f) for f, t in texts.items()])
    run = subprocess.run(["node", str(ROOT / "tests" / "browser_report.mjs")], text=True, check=True, capture_output=True,
                         input=json.dumps([{"file": f, "text": t} for f, t in texts.items()]))
    return python, json.loads(run.stdout)


def test_same_report_for_the_samples():
    texts = {}
    for p in sorted(SAMPLES.glob("*.pdf")):
        with pdfplumber.open(p) as pdf:
            texts[p.name] = "\n".join(page.extract_text() for page in pdf.pages)
    python, browser = both(texts)
    assert python["counts"]["needs_review"] == 4
    assert browser == python


def test_same_report_for_odd_invoices():
    python, browser = both(ODD)
    assert browser == python


def test_pdfs_opened_by_the_page_give_the_same_report(tmp_path):
    broken = tmp_path / "zz_broken.pdf"
    broken.write_bytes(b"%PDF-1.4 cut off")
    pdfs = [*sorted(SAMPLES.glob("*.pdf")), broken]
    run = subprocess.run(["node", str(ROOT / "tests" / "browser_report.mjs"), *map(str, pdfs)],
                         text=True, check=True, capture_output=True)
    assert json.loads(run.stdout) == build_report([read_invoice(p) for p in pdfs])


def test_csv_matches_the_command_line_one(tmp_path):
    folder = tmp_path / "pdfs"
    folder.mkdir()
    for p in SAMPLES.glob("*.pdf"):
        shutil.copy(p, folder)
    page = Canvas(str(folder / "sneaky.pdf"))
    page.drawString(72, 720, '=HYPERLINK("http://example.com","Pay here")')
    page.save()
    assert main([str(folder), str(tmp_path / "out.csv")]) == 0
    run = subprocess.run(["node", str(ROOT / "tests" / "browser_report.mjs"), "--csv", *map(str, sorted(folder.iterdir()))],
                         text=True, check=True, capture_output=True)
    ours = list(csv.DictReader((tmp_path / "out.csv").open(newline="")))
    page_rows = list(csv.DictReader(io.StringIO(run.stdout)))
    money = ("subtotal", "tax", "total")
    for r in ours + page_rows:
        r.update({k: float(r[k]) if r[k] else None for k in money})  # 603.0 and 603 are the same amount
    assert page_rows == ours
    sneaky = next(r for r in ours if r["file"] == "sneaky.pdf")
    assert sneaky["supplier"].startswith("'=HYPERLINK")
