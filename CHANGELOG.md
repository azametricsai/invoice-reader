# Changelog

## Unreleased (planned as 1.0.0)

### Reading
- Invoice number, supplier, date, line items, subtotal, tax and total from PDFs in different layouts, found by label,
  not position. Anything not found is left blank, never guessed.
- Labels: Invoice No. / Number / #, Date or Invoice Date, Subtotal / Sub-total / Sub total, HST, GST, PST, QST or Tax,
  Total, and Amount due or Balance due when there is no Total line. Any letter case.
- Dates as `2026-11-03`, `November 3, 2026`, `Nov 3, 2026` / `Nov. 3, 2026`, and `06/11/2026` (day first).
- Tax on more than one line (GST + PST, GST + QST) is added together.
- Quantities with decimals (2.5 hours, 0.75 kg) or a thousands separator (1,200).
- Supplier from a `Supplier:` / `From:` / `Billed from:` line, else the first line that isn't a heading such as
  `TAX INVOICE` or `Page 1 of 2`; flagged as missing if the invoice details start before any name.
- Scans with no text and PDFs that won't open are listed with a reason instead of stopping the run.

### Checks
- Each line's quantity x price against its amount, lines against the subtotal, subtotal + tax against the total
  (one cent of rounding allowed).
- Missing invoice number, date, subtotal, tax, total or line items.
- Same supplier and invoice number twice; same supplier, date and total under a new number as a possible duplicate.
- Every invoice gets `ok` or `needs review` with plain reasons; supplier totals keep flagged invoices out of "ok to pay".

### Output
- `python -m invoice_reader <folder> <out.csv>`: one row per invoice plus `<out>_by_supplier.csv`.
- After a run it prints the amount ok to pay and on hold, and each invoice to check with its reason; a wrong
  folder or one with no PDFs gives a one-line message. `--help` and `--version`.
- Text that starts with `=`, `+`, `-` or `@` is made safe for spreadsheets.

### Demo page
- Results for the sample batch: tiles, filter by status, an invoice opens to its lines, reasons and PDF, supplier
  totals, CSV of the rows shown. Light and dark, keyboard and phone friendly; on a phone invoices and supplier
  totals turn into cards, with amounts on hold picked out.
- Your own PDFs read in the browser (pdf.js), never uploaded, with the same rules as the Python side; the tests run
  both and compare.
- Published to GitHub Pages on every push to `main`.

### Samples
- Nine made-up invoices from four made-up suppliers, built by `scripts/make_samples.py`, with a duplicate, a wrong
  total, a missing date and a wrong line amount among them.
