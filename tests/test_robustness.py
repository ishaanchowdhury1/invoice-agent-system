import sys
from pathlib import Path

import pytesseract
from reportlab.lib.pdfencrypt import StandardEncryption
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workflows.workflow import app  # noqa: E402

INVOICES = ROOT / "data" / "invoices"


def _make_blank_pdf(path: Path):
    c = canvas.Canvas(str(path))
    c.showPage()
    c.save()


def _make_encrypted_pdf(path: Path):
    enc = StandardEncryption("secret", ownerPassword="owner")
    c = canvas.Canvas(str(path), encrypt=enc)
    c.drawString(72, 720, "PharmaChem Supplies Ltd")
    c.showPage()
    c.save()


def _make_multipage_pdf(path: Path):
    c = canvas.Canvas(str(path))
    c.drawString(72, 750, "PharmaChem Supplies Ltd")
    c.drawString(72, 730, "Invoice Number: INV-MP-001")
    c.drawString(72, 710, "Invoice Date: 15 January 2024")
    c.drawString(72, 690, "PO Reference: PO-2024-001")
    c.drawString(72, 660, "API-001 Paracetamol BP 500mg 50 kg £125.00 £6,250.00")
    c.drawString(72, 640, "EXC-023 Microcrystalline Cellulose 100 kg £8.50 £850.00")
    c.showPage()
    c.drawString(72, 750, "EXC-045 Magnesium Stearate Ph Eur 25 kg £24.00 £600.00")
    c.drawString(72, 730, "COL-012 Titanium Dioxide E171 15 kg £18.50 £277.50")
    c.drawString(72, 700, "Subtotal: £7,977.50")
    c.drawString(72, 680, "VAT (20%): £1,595.50")
    c.drawString(72, 660, "Total Due: £9,573.00")
    c.showPage()
    c.save()


def _assert_safe_failure(result, expected_substring):
    assert result["decision"] in {"manual_review", "escalate"}
    assert any(expected_substring.lower() in r.lower() for r in result["reasons"]), result["reasons"]
    assert len(result["audit_trail"]) >= 2
    assert result["audit_trail"][0]["agent"] == "document"
    assert result["audit_trail"][-1]["agent"] == "resolution"


def test_missing_file_returns_manual_review(tmp_path):
    result = app.invoke({"invoice_path": str(tmp_path / "does_not_exist.pdf")})
    _assert_safe_failure(result, "not found")


def test_empty_file_returns_manual_review(tmp_path):
    empty = tmp_path / "empty.pdf"
    empty.write_bytes(b"")
    result = app.invoke({"invoice_path": str(empty)})
    _assert_safe_failure(result, "empty")


def test_corrupted_pdf_returns_manual_review(tmp_path):
    corrupt = tmp_path / "corrupt.pdf"
    corrupt.write_bytes(b"not a real pdf %%%corrupt%%%")
    result = app.invoke({"invoice_path": str(corrupt)})
    _assert_safe_failure(result, "corrupted")


def test_password_protected_pdf_returns_manual_review(tmp_path):
    encrypted = tmp_path / "encrypted.pdf"
    _make_encrypted_pdf(encrypted)
    result = app.invoke({"invoice_path": str(encrypted)})
    _assert_safe_failure(result, "password-protected")


def test_blank_pdf_with_empty_ocr_returns_manual_review(tmp_path):
    blank = tmp_path / "blank.pdf"
    _make_blank_pdf(blank)
    result = app.invoke({"invoice_path": str(blank)})
    _assert_safe_failure(result, "no readable text")


def test_multipage_invoice_reads_all_pages(tmp_path):
    multipage = tmp_path / "multipage.pdf"
    _make_multipage_pdf(multipage)
    result = app.invoke({"invoice_path": str(multipage)})
    assert result["decision"] == "auto_approve"
    assert len(result["document"]["line_items"]) == 4
    assert result["matching"]["matched_po"] == "PO-2024-001"
    assert result["audit_trail"][-1]["agent"] == "resolution"


def test_missing_tesseract_on_scanned_invoice_reports_clear_reason(monkeypatch):
    monkeypatch.setattr(pytesseract.pytesseract, "tesseract_cmd", "/nonexistent/tesseract-binary")
    result = app.invoke({"invoice_path": str(INVOICES / "Invoice_2_Scanned.pdf")})
    _assert_safe_failure(result, "OCR engine not installed")


def test_missing_tesseract_does_not_break_text_pdf(monkeypatch):
    monkeypatch.setattr(pytesseract.pytesseract, "tesseract_cmd", "/nonexistent/tesseract-binary")
    result = app.invoke({"invoice_path": str(INVOICES / "Invoice_1_Baseline.pdf")})
    assert result["decision"] == "auto_approve"
    assert result["document"]["used_ocr"] is False
