from pathlib import Path

from invoice_reader import by_supplier, check_all, read_folder

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def summary():
    invoices = read_folder(SAMPLES)
    return {r["supplier"]: r for r in by_supplier(invoices, check_all(invoices))}


def test_flagged_invoices_are_held_not_paid():
    northbay = summary()["Northbay Paper Co."]
    assert northbay["invoices"] == 3
    assert northbay["needs_review"] == 1
    assert northbay["ok_to_pay"] == 850.21
    assert northbay["on_hold"] == 168.82


def test_every_invoice_lands_in_one_bucket():
    invoices = read_folder(SAMPLES)
    rows = by_supplier(invoices, check_all(invoices))
    assert sum(r["invoices"] for r in rows) == len(invoices)
    assert round(sum(r["ok_to_pay"] + r["on_hold"] for r in rows), 2) == round(sum(i.total for i in invoices), 2)
