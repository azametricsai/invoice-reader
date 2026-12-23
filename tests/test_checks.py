from datetime import date
from pathlib import Path

from invoice_reader import Invoice, check, check_all, read_folder, read_invoice

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_clean_invoice_passes():
    assert check(read_invoice(SAMPLES / "northbay_1041.pdf")) == []


def test_wrong_total_is_flagged_with_the_difference():
    reasons = check(read_invoice(SAMPLES / "lakeshore_2230.pdf"))
    assert reasons == ["subtotal + tax is $723.20, total says $735.20 (+$12.00)"]


def test_missing_date_is_flagged():
    assert check(read_invoice(SAMPLES / "mapleridge_A-402.pdf")) == ["missing date"]


def test_line_maths_and_subtotal():
    inv = Invoice(file="x.pdf", supplier="Acme", number="1", subtotal=50.0, tax=0.0, total=50.0,
                  lines=[("Widget", 3, 10.0, 30.0), ("Bolt", 2, 5.0, 12.0)])
    reasons = check(inv)
    assert "line 'Bolt': 2 x $5.00 is $10.00, invoice says $12.00" in reasons
    assert "lines add up to $42.00, subtotal says $50.00" in reasons
    assert "missing date" in reasons


def test_rounding_by_a_cent_is_fine():
    inv = Invoice(file="x.pdf", supplier="Acme", number="1", subtotal=149.40, tax=19.42, total=168.83,
                  lines=[("A", 1, 149.40, 149.40)])
    inv.date = date(2026, 11, 3)
    assert check(inv) == []


def test_same_number_twice_flags_the_later_file_only():
    found = check_all(read_folder(SAMPLES))
    assert found["northbay_1057_copy.pdf"] == ["same invoice number as northbay_1057.pdf"]
    assert found["northbay_1057.pdf"] == []


def test_same_date_and_total_is_only_a_possible_duplicate():
    a = Invoice(file="a.pdf", supplier="Acme", number="10", date=date(2026, 12, 1), subtotal=10.0, tax=0.0, total=10.0,
                lines=[("A", 1, 10.0, 10.0)])
    b = Invoice(file="b.pdf", supplier="ACME ", number="11", date=date(2026, 12, 1), subtotal=10.0, tax=0.0, total=10.0,
                lines=[("A", 1, 10.0, 10.0)])
    c = Invoice(file="c.pdf", supplier="Other Ltd", number="10", date=date(2026, 12, 1), subtotal=10.0, tax=0.0, total=10.0,
                lines=[("A", 1, 10.0, 10.0)])
    found = check_all([a, b, c])
    assert found == {"a.pdf": [], "b.pdf": ["possible duplicate of a.pdf (same date and total)"], "c.pdf": []}
