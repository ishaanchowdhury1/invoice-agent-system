import re
from datetime import datetime

DATE = r"(\d{1,2}\s+[A-Za-z]+\s+\d{4}|\d{1,2}/\d{1,2}/\d{4})"
MONEY = r"£\s*([\d,]+\.\d{2})"


def _search(patterns, text):
    """Try each pattern in order and return the first match (or None)."""
    for pattern in patterns:
        match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
        if match:
            return match.group(1).strip()
    return None


def _to_iso(raw):
    for fmt in ("%d %B %Y", "%d %b %Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return None


def _money(raw):
    return float(raw.replace(",", ""))


def extract_basic_fields(text: str) -> dict:
    """Find the main invoice fields. Works for the different layouts in data/invoices."""
    fields = {}

    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if lines:
        fields["supplier"] = lines[0]  # the supplier name is the first line

    invoice_number = _search([
        r"Invoice\s+(?:Number|No\.?)\s*:\s*([A-Z0-9][A-Z0-9\-/]*)",
        r"^No\s*:\s*([A-Z0-9][A-Z0-9\-/]*)",
    ], text)
    if invoice_number:
        fields["invoice_number"] = invoice_number

    raw_date = _search([
        r"Invoice\s+Date\s*:\s*" + DATE,
        r"(?<!Due )\bDate\s*:\s*" + DATE,
    ], text)
    if raw_date:
        fields["invoice_date"] = raw_date
        fields["invoice_date_iso"] = _to_iso(raw_date)

    po_reference = _search([r"\b(PO-\d{4}-\d{3})\b"], text)
    if po_reference:
        fields["po_reference"] = po_reference

    subtotal = _search([r"(?:subtotal|net amount|net total)\s*:\s*" + MONEY], text)
    vat = _search([r"VAT\s*(?:\(\d+%\)|@\s*\d+%)\s*:\s*" + MONEY], text)
    total = _search([
        r"(?<!net )(?<![A-Za-z])(?:total\s+due|amount\s+due|total)\s*:\s*" + MONEY,
    ], text)

    if subtotal:
        fields["subtotal"] = _money(subtotal)
    if vat:
        fields["vat"] = _money(vat)
    if total:
        fields["total"] = _money(total)

    return fields
