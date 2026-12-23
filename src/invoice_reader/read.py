"""Pull the header fields and totals out of an invoice PDF.

Suppliers lay invoices out differently, so each field is found with a
few label patterns instead of fixed positions. Anything not found is
left as None so the checks can flag it rather than guess.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import pdfplumber

NO_TEXT = "no text in the PDF, probably a scan"
NOT_OPENED = "could not open the PDF (damaged or password protected)"

MONEY = r"\$?\s*(-?[\d,]+\.\d{2})"

NUMBER_PATTERNS = [
    r"Invoice\s*(?:No\.?|Number|#)\s*:?\s*([A-Z0-9][A-Z0-9-]*)",
]
DATE_PATTERNS = [
    r"(?:Invoice\s*)?Date\s*:?\s*(\d{4}-\d{2}-\d{2})",
    r"(?:Invoice\s*)?Date\s*:?\s*([A-Z][a-z]+\.? \d{1,2}, \d{4})",
    r"(?:Invoice\s*)?Date\s*:?\s*(\d{2}/\d{2}/\d{4})",
]
DATE_FORMATS = ["%Y-%m-%d", "%B %d, %Y", "%b %d, %Y", "%d/%m/%Y"]  # dd/mm: Canadian suppliers
# "Total" alone, but not "Total tax" / "Total HST" lines
SUBTOTAL = r"Sub[- ]?total"
TOTAL = r"Total(?!\s+(?:tax|HST|GST|PST|QST))"
TAX = r"(?:HST|GST|PST|QST|Tax)"
TOTAL_DUE = r"(?:Amount|Balance)\s+due"
# a labelled supplier wins; otherwise the first line that isn't a heading like "TAX INVOICE" or "Page 1 of 2"
FIELD = r"^(?:invoice\s*(?:no\.?|number|#)|(?:invoice\s*)?date|bill(?:ed)?\s+to|ship\s+to|sub[- ]?total|total)\b"
SUPPLIER_LABEL = r"^(?:Supplier|From|Bill(?:ed)? from|Vendor)\s*:\s*(.+)$"
HEADING = r"^(?:(?:tax|sample|commercial|proforma|original|copy)\s+)?invoice\b.*$|^page\s+\d+(?:\s+of\s+\d+)?$|^(?:original|copy|duplicate|remittance copy)$"
QTY = r"(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?)"  # 2.5 (hours, kg) or 1,200 (labels, sheets)
LINE = re.compile(rf"^(.+?)\s+{QTY}\s+{MONEY}\s+{MONEY}$")


@dataclass
class Invoice:
    file: str
    supplier: str | None = None
    number: str | None = None
    date: date | None = None
    subtotal: float | None = None
    tax: float | None = None
    total: float | None = None
    lines: list[tuple[str, int | float, float, float]] = field(default_factory=list)
    problem: str | None = None  # set when the file itself couldn't be read

    def as_row(self) -> dict:
        return {
            "file": self.file,
            "supplier": self.supplier,
            "invoice_no": self.number,
            "date": self.date.isoformat() if self.date else None,
            "lines": len(self.lines),
            "subtotal": self.subtotal,
            "tax": self.tax,
            "total": self.total,
        }


def _first(patterns: list[str], text: str) -> str | None:
    for p in patterns:
        m = re.search(p, text)
        if m:
            return m.group(1)
    return None


def _money(label: str, text: str) -> float | None:
    m = re.search(rf"^{label}\b[^\n$\d]*(?:\d+%\s*)?{MONEY}\s*$", text, re.M | re.I)
    return float(m.group(1).replace(",", "")) if m else None


def _tax(text: str) -> float | None:
    """GST and PST (or QST) often come on two lines; the tax is both."""
    found = re.findall(rf"^{TAX}\b[^\n$\d]*(?:[\d.]+%\s*)?{MONEY}\s*$", text, re.M | re.I)
    return round(sum(float(t.replace(",", "")) for t in found), 2) if found else None


def _qty(raw: str) -> int | float:
    q = float(raw.replace(",", ""))
    return int(q) if q.is_integer() else q


def _supplier(lines: list[str]) -> str | None:
    for ln in lines:
        m = re.match(SUPPLIER_LABEL, ln, re.I)
        if m:
            return m.group(1).strip()
    for ln in lines:
        if re.match(FIELD, ln, re.I):
            return None  # reached the invoice details without a name
        if not re.match(HEADING, ln, re.I):
            return ln
    return None


def _parse_date(raw: str | None) -> date | None:
    if not raw:
        return None
    raw = raw.replace(".", "")  # "Nov. 3, 2026"
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(raw, fmt).date()
        except ValueError:
            continue
    return None


def parse_text(text: str, file: str = "") -> Invoice:
    inv = Invoice(file=file)
    first_lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not first_lines:
        inv.problem = NO_TEXT
        return inv
    inv.supplier = _supplier(first_lines)
    inv.number = _first(NUMBER_PATTERNS, text)
    inv.date = _parse_date(_first(DATE_PATTERNS, text))
    inv.subtotal = _money(SUBTOTAL, text)
    inv.tax = _tax(text)
    total = _money(TOTAL, text)
    inv.total = total if total is not None else _money(TOTAL_DUE, text)
    for ln in first_lines:
        m = LINE.match(ln)
        if m:
            desc, qty, price, amount = m.groups()
            inv.lines.append((desc, _qty(qty), float(price.replace(",", "")), float(amount.replace(",", ""))))
    return inv


def read_invoice(path: str | Path) -> Invoice:
    path = Path(path)
    try:
        with pdfplumber.open(path) as pdf:
            text = "\n".join(page.extract_text() or "" for page in pdf.pages)
    except Exception:  # one bad file shouldn't stop the folder
        return Invoice(file=path.name, problem=NOT_OPENED)
    return parse_text(text, file=path.name)


def read_folder(folder: str | Path) -> list[Invoice]:
    return [read_invoice(p) for p in sorted(Path(folder).iterdir()) if p.suffix.lower() == ".pdf"]
