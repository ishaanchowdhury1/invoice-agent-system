from utils.pdf_utils import extract_text_from_pdf
from utils.ocr import ocr_pdf
from utils.basic_field_parser import extract_basic_fields
from utils.line_item_parser import extract_line_items


def document_agent(state: dict) -> dict:
    """Read the invoice: text layer first, OCR for scanned PDFs."""
    invoice_path = state["invoice_path"]

    text = extract_text_from_pdf(invoice_path)
    used_ocr = False
    confidence = 0.95  # a real text layer is very reliable

    if len(text.strip()) < 50:
        text, confidence = ocr_pdf(invoice_path)  # confidence comes from Tesseract
        used_ocr = True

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
