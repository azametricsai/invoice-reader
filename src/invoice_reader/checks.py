"""Checks that decide whether an invoice can go straight through or needs a person.

Each check returns a short reason when something is off. An invoice with no
reasons is "ok"; anything else is "needs review" with every reason listed, so
the person checking it knows where to look first.
"""
from __future__ import annotations

from .read import Invoice

CENT = 0.01  # allow for rounding on the supplier's side

REQUIRED = {
    "supplier": "supplier name",
    "number": "invoice number",
    "date": "date",
    "subtotal": "subtotal",
    "tax": "tax",
    "total": "total",
}


def _money(x: float) -> str:
    return f"${x:,.2f}"


def missing_fields(inv: Invoice) -> list[str]:
    gone = [label for attr, label in REQUIRED.items() if getattr(inv, attr) is None]
    if not inv.lines:
        gone.append("line items")
    return [f"missing {', '.join(gone)}"] if gone else []


def lines_match_subtotal(inv: Invoice) -> list[str]:
    if not inv.lines or inv.subtotal is None:
        return []
    out = []
    for desc, qty, price, amount in inv.lines:
        if round(abs(qty * price - amount), 2) > CENT:
            out.append(f"line '{desc}': {qty} x {_money(price)} is {_money(qty * price)}, invoice says {_money(amount)}")
    lines_sum = round(sum(a for *_, a in inv.lines), 2)
    if round(abs(lines_sum - inv.subtotal), 2) > CENT:
        out.append(f"lines add up to {_money(lines_sum)}, subtotal says {_money(inv.subtotal)}")
    return out


def total_matches(inv: Invoice) -> list[str]:
    if None in (inv.subtotal, inv.tax, inv.total):
        return []
    expected = round(inv.subtotal + inv.tax, 2)
    if round(abs(expected - inv.total), 2) > CENT:
        diff = inv.total - expected
        return [f"subtotal + tax is {_money(expected)}, total says {_money(inv.total)} ({'+' if diff > 0 else '-'}{_money(abs(diff))})"]
    return []


CHECKS = [missing_fields, lines_match_subtotal, total_matches]


def check(inv: Invoice) -> list[str]:
    if inv.problem:
        return [inv.problem]
    reasons: list[str] = []
    for c in CHECKS:
        reasons += c(inv)
    return reasons


def _key(name: str | None) -> str:
    return " ".join((name or "").lower().split())


def duplicates(invoices: list[Invoice]) -> dict[str, list[str]]:
    """Reasons per file for invoices that look like ones already seen.

    The first file (in folder order) counts as the original. A later file with
    the same supplier and invoice number is a duplicate. A different number
    with the same supplier, date and total is only a "possible" duplicate,
    since that can be a genuine repeat order.
    """
    seen_no: dict[tuple, str] = {}
    seen_amount: dict[tuple, str] = {}
    out: dict[str, list[str]] = {}
    for inv in invoices:
        sup = _key(inv.supplier)
        if inv.number:
            k = (sup, inv.number.upper())
            if k in seen_no:
                out.setdefault(inv.file, []).append(f"same invoice number as {seen_no[k]}")
                continue
            seen_no[k] = inv.file
        if inv.date and inv.total is not None:
            k = (sup, inv.date, round(inv.total, 2))
            if k in seen_amount:
                out.setdefault(inv.file, []).append(f"possible duplicate of {seen_amount[k]} (same date and total)")
            else:
                seen_amount[k] = inv.file
    return out


def check_all(invoices: list[Invoice]) -> dict[str, list[str]]:
    """Every check for every invoice, keyed by file name."""
    dups = duplicates(invoices)
    return {inv.file: check(inv) + dups.get(inv.file, []) for inv in invoices}
