# invoice-reader

Read supplier invoice PDFs into one clean table, and flag the ones that need a second look.

[![tests](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml/badge.svg)](https://github.com/azametricsai/invoice-reader/actions/workflows/tests.yml)

Work in progress. Planned:

- read the invoice number, supplier, date, subtotal, tax and total from each PDF
- one CSV with a row per invoice
- checks: lines add up to the subtotal, subtotal plus tax equals the total, the same invoice sent twice, missing fields
- a small web page to try it on the sample files

## Try it

```
pip install pdfplumber
PYTHONPATH=src python -m invoice_reader samples/invoices out/invoices.csv
```

One row per PDF: file, supplier, invoice number, date, line count, subtotal, tax, total.
Fields it can't find are left blank, not guessed.

## Sample invoices

`samples/invoices/` holds made-up invoices from three made-up suppliers, each with its own layout.
Rebuild them with:

```
pip install reportlab
python scripts/make_samples.py
```

All names, addresses and amounts are sample data.
