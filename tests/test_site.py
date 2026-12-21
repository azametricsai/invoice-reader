import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_site_build_has_page_report_and_every_sample():
    subprocess.run([sys.executable, str(ROOT / "scripts" / "build_site.py")], check=True, capture_output=True)
    site = ROOT / "_site"
    for name in ("index.html", "app.js", "style.css", "reader.js", "pdf-text.js",
                 "vendor/pdfjs/pdf.min.mjs", "vendor/pdfjs/pdf.worker.min.mjs"):
        assert (site / name).is_file()
    report = json.loads((site / "report.json").read_text())
    pdfs = sorted(p.name for p in (ROOT / "samples" / "invoices").glob("*.pdf"))
    assert sorted(r["file"] for r in report["invoices"]) == pdfs
    assert all((site / "samples" / name).is_file() for name in pdfs)
