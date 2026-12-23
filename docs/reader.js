/* The same reading rules and checks as src/invoice_reader, for PDFs opened in the browser.
   tests/test_browser_reader.py runs both over the samples and compares, so change them together. */

export const NO_TEXT = "no text in the PDF, probably a scan";
export const NOT_OPENED = "could not open the PDF (damaged or password protected)";

const MONEY = "\\$?\\s*(-?[\\d,]+\\.\\d{2})";
const NUMBER = /Invoice\s*(?:No\.?|Number|#)\s*:?\s*([A-Z0-9][A-Z0-9-]*)/;
const DATES = [
  /(?:Invoice\s*)?Date\s*:?\s*(\d{4}-\d{2}-\d{2})/,
  /(?:Invoice\s*)?Date\s*:?\s*([A-Z][a-z]+\.? \d{1,2}, \d{4})/,
  /(?:Invoice\s*)?Date\s*:?\s*(\d{2}\/\d{2}\/\d{4})/,
];
// "Total" alone, but not "Total tax" / "Total HST" lines
const SUBTOTAL = "Sub[- ]?total";
const TOTAL = "Total(?!\\s+(?:tax|HST|GST|PST|QST))";
const TAX = "(?:HST|GST|PST|QST|Tax)";
const TOTAL_DUE = "(?:Amount|Balance)\\s+due";
// 2.5 (hours, kg) or 1,200 (labels, sheets)
const QTY = "(\\d{1,3}(?:,\\d{3})+(?:\\.\\d+)?|\\d+(?:\\.\\d+)?)";
// a labelled supplier wins; otherwise the first line that isn't a heading like "TAX INVOICE" or "Page 1 of 2"
const FIELD = /^(?:invoice\s*(?:no\.?|number|#)|(?:invoice\s*)?date|bill(?:ed)?\s+to|ship\s+to|sub[- ]?total|total)\b/i;
const SUPPLIER_LABEL = /^(?:Supplier|From|Bill(?:ed)? from|Vendor)\s*:\s*(.+)$/i;
const HEADING = /^(?:(?:tax|sample|commercial|proforma|original|copy)\s+)?invoice\b.*$|^page\s+\d+(?:\s+of\s+\d+)?$|^(?:original|copy|duplicate|remittance copy)$/i;
const LINE = new RegExp(`^(.+?)\\s+${QTY}\\s+${MONEY}\\s+${MONEY}$`);
const MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august",
  "september", "october", "november", "december"];

const number = (s) => parseFloat(s.replace(/,/g, ""));
const cents = (n) => Number(n.toFixed(2));
const off = (a, b) => cents(Math.abs(a - b)) > 0.01; // a cent of rounding is fine
const dollars = (n) => "$" + n.toFixed(2).replace(/\B(?=(\d{3})+\.)/g, ",");

// full name or the three-letter short form ("Nov 3, 2026"), like Python's %B / %b
const month = (name) => {
  const n = name.toLowerCase();
  return MONTHS.findIndex((full) => n === full || n === full.slice(0, 3)) + 1;
};

function isoDate(raw) {
  let m, y, mo, d;
  if ((m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(raw))) [y, mo, d] = [+m[1], +m[2], +m[3]];
  else if ((m = /^(\d{2})\/(\d{2})\/(\d{4})$/.exec(raw))) [d, mo, y] = [+m[1], +m[2], +m[3]]; // day first
  else if ((m = /^([A-Za-z]+)\.? (\d{1,2}), (\d{4})$/.exec(raw))) [mo, d, y] = [month(m[1]), +m[2], +m[3]];
  else return null;
  const real = new Date(Date.UTC(y, mo - 1, d));
  if (real.getUTCMonth() !== mo - 1 || real.getUTCDate() !== d) return null; // 31/02 and the like
  return real.toISOString().slice(0, 10);
}

function amount(label, text) {
  const m = new RegExp(`^${label}\\b[^\\n$\\d]*(?:\\d+%\\s*)?${MONEY}\\s*$`, "mi").exec(text);
  return m ? number(m[1]) : null;
}

// GST and PST (or QST) often come on two lines; the tax is both
function tax(text) {
  const found = [...text.matchAll(new RegExp(`^${TAX}\\b[^\\n$\\d]*(?:[\\d.]+%\\s*)?${MONEY}\\s*$`, "gmi"))];
  return found.length ? cents(found.reduce((s, m) => s + number(m[1]), 0)) : null;
}

function supplier(lines) {
  for (const l of lines) {
    const m = SUPPLIER_LABEL.exec(l);
    if (m) return m[1].trim();
  }
  for (const l of lines) {
    if (FIELD.test(l)) return null; // reached the invoice details without a name
    if (!HEADING.test(l)) return l;
  }
  return null;
}

export function blank(file, problem) {
  return { file, supplier: null, invoice_no: null, date: null, lines: 0, subtotal: null, tax: null, total: null, line_items: [], problem };
}

export function parseText(text, file) {
  const lines = text.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
  if (!lines.length) return blank(file, NO_TEXT);
  const inv = blank(file, null);
  inv.supplier = supplier(lines);
  const no = NUMBER.exec(text);
  inv.invoice_no = no ? no[1] : null;
  const date = DATES.map((p) => p.exec(text)).find(Boolean);
  inv.date = date ? isoDate(date[1]) : null;
  inv.subtotal = amount(SUBTOTAL, text);
  inv.tax = tax(text);
  const total = amount(TOTAL, text);
  inv.total = total != null ? total : amount(TOTAL_DUE, text);
  for (const l of lines) {
    const m = LINE.exec(l);
    if (m) inv.line_items.push({ description: m[1], qty: number(m[2]), price: number(m[3]), amount: number(m[4]) });
  }
  inv.lines = inv.line_items.length;
  return inv;
}

function check(inv) {
  if (inv.problem) return [inv.problem];
  const out = [];
  const gone = [["supplier", "supplier name"], ["invoice_no", "invoice number"], ["date", "date"], ["subtotal", "subtotal"], ["tax", "tax"], ["total", "total"]]
    .filter(([k]) => inv[k] == null).map(([, label]) => label);
  if (!inv.line_items.length) gone.push("line items");
  if (gone.length) out.push("missing " + gone.join(", "));

  if (inv.line_items.length && inv.subtotal != null) {
    for (const l of inv.line_items) {
      if (off(l.qty * l.price, l.amount)) {
        out.push(`line '${l.description}': ${l.qty} x ${dollars(l.price)} is ${dollars(l.qty * l.price)}, invoice says ${dollars(l.amount)}`);
      }
    }
    const sum = cents(inv.line_items.reduce((s, l) => s + l.amount, 0));
    if (off(sum, inv.subtotal)) out.push(`lines add up to ${dollars(sum)}, subtotal says ${dollars(inv.subtotal)}`);
  }
  if (inv.subtotal != null && inv.tax != null && inv.total != null) {
    const expected = cents(inv.subtotal + inv.tax);
    if (off(expected, inv.total)) {
      const diff = inv.total - expected;
      out.push(`subtotal + tax is ${dollars(expected)}, total says ${dollars(inv.total)} (${diff > 0 ? "+" : "-"}${dollars(Math.abs(diff))})`);
    }
  }
  return out;
}

// first file wins; a later one with the same supplier and number is a repeat,
// same supplier, date and total under a new number only a possible one
function duplicates(invoices) {
  const numbers = new Map(), amounts = new Map(), out = new Map();
  for (const inv of invoices) {
    const supplier = (inv.supplier || "").toLowerCase().split(/\s+/).filter(Boolean).join(" ");
    if (inv.invoice_no) {
      const k = JSON.stringify([supplier, inv.invoice_no.toUpperCase()]);
      if (numbers.has(k)) { out.set(inv, `same invoice number as ${numbers.get(k)}`); continue; }
      numbers.set(k, inv.file);
    }
    if (inv.date && inv.total != null) {
      const k = JSON.stringify([supplier, inv.date, cents(inv.total)]);
      if (amounts.has(k)) out.set(inv, `possible duplicate of ${amounts.get(k)} (same date and total)`);
      else amounts.set(k, inv.file);
    }
  }
  return out;
}

function bySupplier(rows) {
  const all = new Map();
  for (const r of rows) {
    const name = r.supplier || "(unknown supplier)";
    if (!all.has(name)) all.set(name, { supplier: name, invoices: 0, ok: 0, needs_review: 0, ok_to_pay: 0, on_hold: 0, tax: 0 });
    const s = all.get(name);
    s.invoices += 1;
    if (r.status === "ok") { s.ok += 1; s.ok_to_pay += r.total || 0; s.tax += r.tax || 0; }
    else { s.needs_review += 1; s.on_hold += r.total || 0; }
  }
  const key = (s) => s.supplier.toLowerCase();
  return [...all.values()]
    .map((s) => ({ ...s, ok_to_pay: cents(s.ok_to_pay), on_hold: cents(s.on_hold), tax: cents(s.tax) }))
    .sort((a, b) => (key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : 0));
}

/** Same shape as build_report() in report.py. */
export function buildReport(invoices) {
  const repeats = duplicates(invoices);
  const rows = invoices.map((inv) => {
    const { problem, line_items, ...fields } = inv;
    const reasons = check(inv).concat(repeats.has(inv) ? [repeats.get(inv)] : []);
    return { ...fields, status: reasons.length ? "needs review" : "ok", reasons, line_items };
  });
  const flagged = rows.filter((r) => r.status !== "ok").length;
  return {
    counts: { invoices: rows.length, ok: rows.length - flagged, needs_review: flagged },
    invoices: rows,
    suppliers: bySupplier(rows),
  };
}

const COLUMNS = ["file", "supplier", "invoice_no", "date", "lines", "subtotal", "tax", "total", "status", "reasons"];

// text comes from whoever sent the PDF, so don't let a spreadsheet run it as a formula
const plain = (s) => (/^[=+\-@]/.test(s) ? "'" + s : s);

/** The rows as CSV, same columns as the command line tool writes. */
export function toCsv(rows) {
  const cell = (v) => {
    if (v == null) return "";
    if (typeof v === "number") return String(v);
    const s = plain(Array.isArray(v) ? v.join("; ") : v);
    return /[",\r\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  return [COLUMNS, ...rows.map((r) => COLUMNS.map((c) => r[c]))].map((r) => r.map(cell).join(",") + "\r\n").join("");
}
