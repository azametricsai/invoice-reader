# invoice-reader

Read supplier invoice PDFs into one clean table, and flag the ones that need a second look.

[![tests](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml/badge.svg)](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml)

**[See it on the sample invoices →](https://azametricsai.github.io/invoice-reader/)**

Work in progress. Done so far:

- reads the invoice number, supplier, date, line items, subtotal, tax and total from each PDF, whatever the layout
- one CSV with a row per invoice, plus totals per supplier
- checks on every invoice, each with a plain reason:
  - each line's quantity × price matches its amount, and the lines add up to the subtotal
  - subtotal plus tax equals the total (to the cent)
  - the same supplier and invoice number seen twice, or the same date and total under a new number ("possible duplicate")
  - missing invoice number, date, totals or line items
  - scans with no text in them, and PDFs that won't open, are listed as such instead of stopping the run
- a demo page with the results for the sample batch: filter to the invoices that need review, open one to see
  its lines, the reasons and the PDF itself, and the totals per supplier

Still to come: reading your own PDF right in that page.

## Try it

```
pip install pdfplumber
PYTHONPATH=src python -m invoice_reader samples/invoices out/invoices.csv
```

One row per PDF: file, supplier, invoice number, date, line count, subtotal, tax, total, then
`status` (`ok` or `needs review`) and `reasons`. Fields it can't find are left blank, not guessed.

On the sample folder:

```
7 invoices -> out/invoices.csv (3 need review)
supplier totals -> out/invoices_by_supplier.csv
```

| file | status | reasons |
|---|---|---|
| lakeshore_2230.pdf | needs review | subtotal + tax is $723.20, total says $735.20 (+$12.00) |
| mapleridge_A-402.pdf | needs review | missing date |
| northbay_1057_copy.pdf | needs review | same invoice number as northbay_1057.pdf |

The other four pass. `out/invoices_by_supplier.csv` keeps flagged invoices out of the amount to pay:

| supplier | invoices | ok to pay | on hold |
|---|---:|---:|---:|
| Lakeshore Cleaning Services | 2 | $830.55 | $735.20 |
| Maple Ridge Produce | 2 | $172.00 | $73.00 |
| Northbay Paper Co. | 3 | $850.21 | $168.82 |

A one-cent difference is accepted, since suppliers round tax differently.

Tests: `pip install -e ".[dev]"` then `pytest`.

## Demo page

`docs/` holds the page. `python scripts/build_site.py` puts it in `_site/` together with the sample PDFs
and a `report.json` for the batch, then `python -m http.server -d _site` serves it locally. On every push to
`main` the `pages` workflow does the same build and publishes it to GitHub Pages.

## Sample invoices

`samples/invoices/` holds made-up invoices from three made-up suppliers, each with its own layout.
Rebuild them with:

```
pip install reportlab
python scripts/make_samples.py
```

All names, addresses and amounts are sample data.
