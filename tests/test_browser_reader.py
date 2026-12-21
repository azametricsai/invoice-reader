"""The demo page has its own copy of the rules (docs/reader.js). It has to agree with the Python one."""
import json
import shutil
import subprocess
from pathlib import Path

import pdfplumber
import pytest

from invoice_reader import build_report, parse_text, read_invoice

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
    assert python["counts"]["needs_review"] == 3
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
