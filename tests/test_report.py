import json
from pathlib import Path

from invoice_reader import build_report, read_folder

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_report_counts_and_flags():
    report = build_report(read_folder(SAMPLES))
    assert report["counts"] == {"invoices": 9, "ok": 5, "needs_review": 4}
    by_file = {r["file"]: r for r in report["invoices"]}
    assert by_file["mapleridge_A-402.pdf"]["reasons"] == ["missing date"]
    assert by_file["northbay_1041.pdf"]["status"] == "ok"


def test_report_keeps_line_items_and_is_json_safe():
    report = build_report(read_folder(SAMPLES))
    inv = next(r for r in report["invoices"] if r["file"] == "mapleridge_A-388.pdf")
    assert inv["line_items"][0] == {"description": "Apples, 40 lb", "qty": 3, "price": 38.0, "amount": 114.0}
    assert sum(i["amount"] for i in inv["line_items"]) == inv["subtotal"]
    json.dumps(report)
