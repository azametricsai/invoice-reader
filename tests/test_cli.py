from pathlib import Path

from invoice_reader.__main__ import main

SAMPLES = Path(__file__).resolve().parents[1] / "samples" / "invoices"


def test_prints_amounts_and_what_to_check(tmp_path, capsys):
    assert main([str(SAMPLES), str(tmp_path / "out.csv")]) == 0
    printed = capsys.readouterr().out
    assert "ok to pay $2,114.92, on hold $1,371.11" in printed
    assert "  mapleridge_A-402.pdf: missing date" in printed
    assert printed.count("\n  ") == 4


def test_wrong_folder_says_so(tmp_path, capsys):
    assert main([str(tmp_path / "missing"), str(tmp_path / "out.csv")]) == 1
    assert "no such folder" in capsys.readouterr().out
    assert not (tmp_path / "out.csv").exists()


def test_folder_without_pdfs(tmp_path, capsys):
    (tmp_path / "notes.txt").write_text("not an invoice")
    assert main([str(tmp_path), str(tmp_path / "out.csv")]) == 1
    assert "no PDF files" in capsys.readouterr().out


def test_help_and_version(capsys):
    assert main(["--help"]) == 0
    assert "_by_supplier.csv" in capsys.readouterr().out
    assert main(["--version"]) == 0
    assert capsys.readouterr().out.startswith("invoice-reader ")
    assert main([]) == 2
    assert capsys.readouterr().out.startswith("usage:")
