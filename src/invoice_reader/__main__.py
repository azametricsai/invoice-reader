"""python -m invoice_reader samples/invoices out/invoices.csv"""
import csv
import sys
from pathlib import Path

from .checks import check_all
from .read import read_folder


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m invoice_reader <folder of PDFs> <output.csv>")
        return 2
    folder, out = Path(argv[0]), Path(argv[1])
    invoices = read_folder(folder)
    found = check_all(invoices)
    rows = []
    for inv in invoices:
        reasons = found[inv.file]
        rows.append({**inv.as_row(), "status": "needs review" if reasons else "ok", "reasons": "; ".join(reasons)})
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["file"])
        w.writeheader()
        w.writerows(rows)
    flagged = sum(r["status"] != "ok" for r in rows)
    print(f"{len(rows)} invoices -> {out} ({flagged} need review)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
