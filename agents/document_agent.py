from pathlib import Path

from pdfminer.pdfdocument import PDFPasswordIncorrect
from pdfplumber.utils.exceptions import PdfminerException
import pypdfium2 as pdfium
import pytesseract

from utils.pdf_utils import extract_text_from_pdf
from utils.ocr import ocr_pdf
from utils.basic_field_parser import extract_basic_fields
from utils.line_item_parser import extract_line_items


def _error_result(state: dict, message: str, *, used_ocr: bool = False, raw_text: str = "") -> dict:
    trail = list(state.get("audit_trail", []))
    trail.append({
        "agent": "document",
        "summary": message,
        "confidence": 0.0,
    })
    return {
        **state,
        "document": {
            "raw_text": raw_text[:1200],
            "fields": {},
            "line_items": [],
            "used_ocr": used_ocr,
            "extraction_confidence": 0.0,
            "notes": [message],
            "error": message,
        },
        "audit_trail": trail,
    }


def _describe_pdf_error(exc: Exception) -> str:
    if isinstance(exc, PDFPasswordIncorrect) or (
        exc.args and isinstance(exc.args[0], PDFPasswordIncorrect)
    ):
        return "Password-protected PDF cannot be read"
    if isinstance(exc, (PdfminerException, pdfium.PdfiumError)):
        return f"Corrupted or unreadable PDF: {exc}"
    return f"Could not open invoice PDF: {exc}"


def document_agent(state: dict) -> dict:
    """Read the invoice: text layer first, OCR for scanned PDFs."""
    invoice_path = Path(state["invoice_path"])

    if not invoice_path.exists() or not invoice_path.is_file():
        return _error_result(state, f"File not found: {invoice_path}")

    try:
        if invoice_path.stat().st_size == 0:
            return _error_result(state, "Invoice file is empty")
    except OSError as exc:
        return _error_result(state, f"Could not access invoice file: {exc}")

    try:
        text = extract_text_from_pdf(str(invoice_path))
    except Exception as exc:
        return _error_result(state, _describe_pdf_error(exc))

    used_ocr = False
    confidence = 0.95  # a real text layer is very reliable

    if len(text.strip()) < 50:
        used_ocr = True
        try:
            text, confidence = ocr_pdf(str(invoice_path))  # confidence comes from Tesseract
        except pytesseract.TesseractNotFoundError:
            return _error_result(
                state,
                "OCR engine not installed (Tesseract binary not found)",
                used_ocr=True,
                raw_text=text,
            )
        except Exception as exc:
            return _error_result(
                state,
                f"OCR failed on scanned PDF: {exc}",
                used_ocr=True,
                raw_text=text,
            )

        if not text.strip():
            return _error_result(
                state,
                "No readable text found in PDF (OCR returned nothing)",
                used_ocr=True,
            )

    fields = extract_basic_fields(text)
    line_items = extract_line_items(text)

    notes = []
    if used_ocr:
        notes.append(f"Scanned invoice read with OCR (confidence {confidence:.2f})")
    if not line_items:
        confidence = min(confidence, 0.2)
        notes.append("No line items could be read")
    if "invoice_number" not in fields:
        confidence = max(confidence - 0.1, 0.0)
        notes.append("Invoice number not found")
    if "invoice_date" not in fields:
        confidence = max(confidence - 0.1, 0.0)
        notes.append("Invoice date not found")
    confidence = round(confidence, 2)

    trail = list(state.get("audit_trail", []))
    trail.append({
        "agent": "document",
        "summary": f"Read {len(line_items)} line item(s)" + (" using OCR" if used_ocr else ""),
        "confidence": confidence,
    })

    return {
        **state,
        "document": {
            "raw_text": text[:1200],
            "fields": fields,
            "line_items": line_items,
            "used_ocr": used_ocr,
            "extraction_confidence": confidence,
            "notes": notes,
        },
        "audit_trail": trail,
    }
