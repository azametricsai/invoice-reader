"""Build the demo site into _site/: the page from docs/, the sample PDFs, and report.json.

    python scripts/build_site.py            # then: python -m http.server -d _site
"""
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from invoice_reader import build_report, read_folder  # noqa: E402


def main() -> None:
    out = ROOT / "_site"
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(ROOT / "docs", out)
    samples = ROOT / "samples" / "invoices"
    shutil.copytree(samples, out / "samples")
    report = build_report(read_folder(samples))
    (out / "report.json").write_text(json.dumps(report, indent=1))
    print(f"site -> {out} ({report['counts']['invoices']} sample invoices)")


if __name__ == "__main__":
    main()
