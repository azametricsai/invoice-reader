"""Everything about one batch of invoices in a single dict, ready to save as JSON.

The CSV files are what an accounts person opens; this is what the demo page reads.
"""
from __future__ import annotations

from .checks import check_all
from .read import Invoice
from .summary import by_supplier


def _invoice(inv: Invoice, reasons: list[str]) -> dict:
    return {
        **inv.as_row(),
        "status": "needs review" if reasons else "ok",
        "reasons": reasons,
        "line_items": [
            {"description": d, "qty": q, "price": p, "amount": a} for d, q, p, a in inv.lines
        ],
    }


def build_report(invoices: list[Invoice]) -> dict:
    found = check_all(invoices)
    rows = [_invoice(inv, found[inv.file]) for inv in invoices]
    flagged = sum(r["status"] != "ok" for r in rows)
    return {
        "counts": {"invoices": len(rows), "ok": len(rows) - flagged, "needs_review": flagged},
        "invoices": rows,
        "suppliers": by_supplier(invoices, found),
    }
