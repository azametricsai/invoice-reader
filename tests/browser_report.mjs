// What the demo page would show, without a browser.
//   node tests/browser_report.mjs < texts.json     [{file, text}] on stdin
//   node tests/browser_report.mjs a.pdf b.pdf      reads the PDFs with the page's own pdf.js
//   add --csv for the file behind "Download CSV"
import { readFileSync } from "node:fs";
import { basename } from "node:path";
import { NOT_OPENED, blank, buildReport, parseText, toCsv } from "../docs/reader.js";

const csv = process.argv.includes("--csv");
const paths = process.argv.slice(2).filter((a) => a !== "--csv");
const invoices = [];
if (paths.length) {
  // pdf.js expects a few drawing classes when it loads; only text is read here, so empty ones do
  for (const name of ["DOMMatrix", "ImageData", "Path2D"]) globalThis[name] ??= class {};
  console.log = console.warn = console.error; // keep stdout for the JSON
  const pdfjs = await import("../docs/vendor/pdfjs/pdf.min.mjs");
  pdfjs.GlobalWorkerOptions.workerSrc = new URL("../docs/vendor/pdfjs/pdf.worker.min.mjs", import.meta.url).href;
  const { pdfText } = await import("../docs/pdf-text.js");
  for (const p of paths) {
    try {
      invoices.push(parseText(await pdfText(pdfjs, new Uint8Array(readFileSync(p))), basename(p)));
    } catch {
      invoices.push(blank(basename(p), NOT_OPENED));
    }
  }
} else {
  for (const f of JSON.parse(readFileSync(0, "utf8"))) invoices.push(parseText(f.text, f.file));
}
const report = buildReport(invoices);
process.stdout.write(csv ? toCsv(report.invoices) : JSON.stringify(report));
