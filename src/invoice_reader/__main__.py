"""python -m invoice_reader samples/invoices out/invoices.csv

Also writes <output>_by_supplier.csv next to it."""
import csv
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

from .checks import check_all
from .read import read_folder
from .summary import by_supplier


def _plain(v):
    """Text comes from whoever sent the PDF, so don't let a spreadsheet run it as a formula."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v


def _write(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["file"])
        w.writeheader()
        w.writerows({k: _plain(v) for k, v in r.items()} for r in rows)


USAGE = """usage: python -m invoice_reader <folder of PDFs> <output.csv>

Reads every PDF in the folder, checks each invoice and writes one row per invoice to
<output.csv>, plus <output>_by_supplier.csv with what is ok to pay and what is on hold."""


def _version() -> str:
    try:
        return version("invoice-reader")
    except PackageNotFoundError:
        return "unknown (not installed)"


def main(argv: list[str]) -> int:
    if argv and argv[0] in ("-h", "--help"):
        print(USAGE)
        return 0
    if argv and argv[0] == "--version":
        print(f"invoice-reader {_version()}")
        return 0
    if len(argv) != 2:
        print(USAGE.splitlines()[0])
        return 2
    folder, out = Path(argv[0]), Path(argv[1])
    if not folder.is_dir():
        print(f"no such folder: {folder}")
        return 1
    if not any(p.suffix.lower() == ".pdf" for p in folder.iterdir()):
        print(f"no PDF files in {folder}")
        return 1
    invoices = read_folder(folder)
    found = check_all(invoices)
    rows = []
    for inv in invoices:
        reasons = found[inv.file]
        rows.append({**inv.as_row(), "status": "needs review" if reasons else "ok", "reasons": "; ".join(reasons)})
    out.parent.mkdir(parents=True, exist_ok=True)
    _write(out, rows)
    summary_path = out.with_name(out.stem + "_by_supplier.csv")
    totals = by_supplier(invoices, found)
    _write(summary_path, totals)
    flagged = [r for r in rows if r["status"] != "ok"]
    print(f"{len(rows)} invoices -> {out} ({len(flagged)} need review)")
    print(f"supplier totals -> {summary_path}")
    ok = sum(t["ok_to_pay"] for t in totals)
    held = sum(t["on_hold"] for t in totals)
    print(f"ok to pay ${ok:,.2f}, on hold ${held:,.2f}")
    for r in flagged:
        print(f"  {r['file']}: {r['reasons']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
