"""python -m invoice_reader samples/invoices out/invoices.csv"""
import csv
import sys
from pathlib import Path

from .read import read_folder


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("usage: python -m invoice_reader <folder of PDFs> <output.csv>")
        return 2
    folder, out = Path(argv[0]), Path(argv[1])
    rows = [inv.as_row() for inv in read_folder(folder)]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["file"])
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} invoices -> {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
