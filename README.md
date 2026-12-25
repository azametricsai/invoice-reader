# invoice-reader

Read supplier invoice PDFs into one clean table, and flag the ones that need a second look.

[![tests](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml/badge.svg)](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml)

**[See it on the sample invoices →](https://azametricsai.github.io/invoice-reader/)**

![Batch of nine sample invoices, the one with a wrong labour line open](docs/screenshot.png)

What it does:

- reads the invoice number, supplier, date, line items, subtotal, tax and total from PDFs in different layouts
- one CSV with a row per invoice, plus totals per supplier
- checks on every invoice, each with a plain reason:
  - each line's quantity × price matches its amount, and the lines add up to the subtotal
  - subtotal plus tax equals the total (to the cent)
  - the same supplier and invoice number seen twice, or the same date and total under a new number ("possible duplicate")
  - missing supplier name, invoice number, date, totals or line items
  - scans with no text in them, and PDFs that won't open, are listed as such instead of stopping the run
- a demo page with the results for the sample batch: filter to the invoices that need review, open one to see
  its lines, the reasons and the PDF itself, download the rows as CSV, and see the totals per supplier
- **your own PDFs in that page**: choose or drop them and they go through the same reading and checks. They are
  opened in your browser and never uploaded

What it doesn't do: scans (there is no OCR, they are flagged as such), and invoices without the usual English labels
(Invoice No., Date, Subtotal or Sub-total, HST/GST/PST/QST/Tax, Total or Amount due). Dates like `06/11/2026`
are read day first; `Nov 3, 2026` and `November 3, 2026` both work. When GST and PST (or QST) are on separate lines,
the tax is the two added together. Quantities can have decimals (2.5 hours, 0.75 kg) and thousands separators (1,200 labels).
The supplier is the first line of the invoice, skipping headings like `TAX INVOICE` or `Page 1 of 2`; a
`Supplier:`, `From:` or `Billed from:` line wins if there is one.

## Try it

```
pip install pdfplumber
PYTHONPATH=src python -m invoice_reader samples/invoices out/invoices.csv
```

One row per PDF: file, supplier, invoice number, date, line count, subtotal, tax, total, then
`status` (`ok` or `needs review`) and `reasons`. Fields it can't find are left blank, not guessed.

On the sample folder:

```
9 invoices -> out/invoices.csv (4 need review)
supplier totals -> out/invoices_by_supplier.csv
ok to pay $2,114.92, on hold $1,371.11
  lakeshore_2230.pdf: subtotal + tax is $723.20, total says $735.20 (+$12.00)
  mapleridge_A-402.pdf: missing date
  northbay_1057_copy.pdf: same invoice number as northbay_1057.pdf
  westend_W-124.pdf: line 'Labour, hours': 2.5 x $92.00 is $230.00, invoice says $245.00
```

On your own invoices, point it at the folder they are saved in (it reads every `.pdf` in it, not subfolders):

```
PYTHONPATH=src python -m invoice_reader "C:/Users/me/Documents/Invoices/December" out/december.csv
```

A wrong folder or a folder with no PDFs stops with a one-line message and writes nothing.

| file | status | reasons |
|---|---|---|
| lakeshore_2230.pdf | needs review | subtotal + tax is $723.20, total says $735.20 (+$12.00) |
| mapleridge_A-402.pdf | needs review | missing date |
| northbay_1057_copy.pdf | needs review | same invoice number as northbay_1057.pdf |
| westend_W-124.pdf | needs review | line 'Labour, hours': 2.5 x $92.00 is $230.00, invoice says $245.00 |

The other five pass. `out/invoices_by_supplier.csv` keeps flagged invoices out of the amount to pay:

| supplier | invoices | ok to pay | on hold |
|---|---:|---:|---:|
| Lakeshore Cleaning Services | 2 | $830.55 | $735.20 |
| Maple Ridge Produce | 2 | $172.00 | $73.00 |
| Northbay Paper Co. | 3 | $850.21 | $168.82 |
| Westend Espresso Service | 2 | $262.16 | $394.09 |

A one-cent difference is accepted, since suppliers round tax differently.

Tests: `pip install -e ".[dev]"` then `pytest`. The few that compare the page with the Python side need Node as well.

## Demo page

`docs/` holds the page. `python scripts/build_site.py` puts it in `_site/` together with the sample PDFs
and a `report.json` for the batch, then `python -m http.server -d _site` serves it locally. On every push to
`main` the `pages` workflow does the same build and publishes it to GitHub Pages.

For your own PDFs the page uses `docs/pdf-text.js` (text through [pdf.js](https://github.com/mozilla/pdf.js), a copy is in
`docs/vendor/`) and `docs/reader.js`, a JavaScript version of the rules in `src/invoice_reader`. The tests run both
on the samples and on a handful of awkward invoices and fail if the two reports or CSVs differ, so a rule has to change in both places.

## Sample invoices

`samples/invoices/` holds made-up invoices from four made-up suppliers, each with its own layout.
Rebuild them with:

```
pip install reportlab
python scripts/make_samples.py
```

All names, addresses and amounts are sample data.
