from pathlib import Path

from invoice_reader import Invoice, check, read_invoice

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_clean_invoice_passes():
    assert check(read_invoice(SAMPLES / "northbay_1041.pdf")) == []


def test_wrong_total_is_flagged_with_the_difference():
    reasons = check(read_invoice(SAMPLES / "lakeshore_2230.pdf"))
    assert reasons == ["subtotal + tax is $723.20, total says $735.20 (+$12.00)"]


def test_missing_date_is_flagged():
    assert check(read_invoice(SAMPLES / "mapleridge_A-402.pdf")) == ["missing date"]


def test_line_maths_and_subtotal():
    inv = Invoice(file="x.pdf", number="1", subtotal=50.0, tax=0.0, total=50.0,
                  lines=[("Widget", 3, 10.0, 30.0), ("Bolt", 2, 5.0, 12.0)])
    reasons = check(inv)
    assert "line 'Bolt': 2 x $5.00 is $10.00, invoice says $12.00" in reasons
    assert "lines add up to $42.00, subtotal says $50.00" in reasons
    assert "missing date" in reasons


def test_rounding_by_a_cent_is_fine():
    inv = Invoice(file="x.pdf", number="1", subtotal=149.40, tax=19.42, total=168.83,
                  lines=[("A", 1, 149.40, 149.40)])
    inv.date = read_invoice(SAMPLES / "northbay_1041.pdf").date
    assert check(inv) == []
