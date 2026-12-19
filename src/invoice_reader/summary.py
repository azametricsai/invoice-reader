"""Totals per supplier, so the person paying bills sees what is owed and what is held back."""
from __future__ import annotations

from .read import Invoice


def by_supplier(invoices: list[Invoice], found: dict[str, list[str]]) -> list[dict]:
    """One row per supplier. Invoices that need review are counted apart from the
    ones that are ok to pay, so a duplicate or a wrong total never lands in the
    amount to pay."""
    rows: dict[str, dict] = {}
    for inv in invoices:
        name = inv.supplier or "(unknown supplier)"
        r = rows.setdefault(name, {"supplier": name, "invoices": 0, "ok": 0, "needs_review": 0,
                                   "ok_to_pay": 0.0, "on_hold": 0.0, "tax": 0.0})
        r["invoices"] += 1
        amount = inv.total or 0.0
        if found.get(inv.file):
            r["needs_review"] += 1
            r["on_hold"] += amount
        else:
            r["ok"] += 1
            r["ok_to_pay"] += amount
            r["tax"] += inv.tax or 0.0
    out = sorted(rows.values(), key=lambda r: r["supplier"].lower())
    for r in out:
        for k in ("ok_to_pay", "on_hold", "tax"):
            r[k] = round(r[k], 2)
    return out
