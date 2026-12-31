import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.basic_field_parser import extract_basic_fields  # noqa: E402
from utils.line_item_parser import extract_line_items  # noqa: E402


# --- basic_field_parser ---

def test_basic_fields_standard_layout():
    text = """
    PharmaChem Supplies Ltd
    INVOICE
    Invoice Number: INV-2024-1001
    Invoice Date: 15 January 2024
    PO Reference: PO-2024-001
    Subtotal: £7,977.50
    VAT (20%): £1,595.50
    Total Due: £9,573.00
    """
    fields = extract_basic_fields(text)
    assert fields == {
        "supplier": "PharmaChem Supplies Ltd",
        "invoice_number": "INV-2024-1001",
        "invoice_date": "15 January 2024",
        "invoice_date_iso": "2024-01-15",
        "po_reference": "PO-2024-001",
        "subtotal": 7977.50,
        "vat": 1595.50,
        "total": 9573.00,
    }


def test_basic_fields_alternate_labels_and_slash_date():
    text = """MEDCHEM INGREDIENTS
No: MC-INV-3421
Date: 22/01/2024
Due Date: 21/02/2024
Ref: PO-2024-003
Net Amount: £6,135.00
VAT @ 20%: £1,227.00
TOTAL: £7,362.00
"""
    fields = extract_basic_fields(text)
    assert fields["supplier"] == "MEDCHEM INGREDIENTS"
    assert fields["invoice_number"] == "MC-INV-3421"
    assert fields["invoice_date"] == "22/01/2024"
    assert fields["invoice_date_iso"] == "2024-01-22"
    assert fields["po_reference"] == "PO-2024-003"
    assert fields["subtotal"] == 6135.00
    assert fields["vat"] == 1227.00
    assert fields["total"] == 7362.00


def test_basic_fields_abbreviated_month_and_net_total():
    text = """EuroChem Trading Ltd
Invoice No.: EC-7721
Invoice Date: 28 Jan 2024
Net Total: £4,643.00
VAT @ 20%: £928.60
Amount Due: £5,571.60
"""
    fields = extract_basic_fields(text)
    assert fields["invoice_number"] == "EC-7721"
    assert fields["invoice_date_iso"] == "2024-01-28"
    assert "po_reference" not in fields
    assert fields["subtotal"] == 4643.00
    assert fields["total"] == 5571.60


def test_basic_fields_missing_fields_and_empty_text():
    assert extract_basic_fields("") == {}
    assert extract_basic_fields("   \n\n  ") == {}

    partial = extract_basic_fields("Only A Supplier Name\nSome unrelated note")
    assert partial == {"supplier": "Only A Supplier Name"}


def test_basic_fields_ignores_due_date_when_invoice_date_missing():
    text = """Acme Ltd
Invoice Number: INV-9
Due Date: 24/02/2024
"""
    fields = extract_basic_fields(text)
    assert "invoice_date" not in fields
    assert "invoice_date_iso" not in fields


# --- line_item_parser ---

def test_line_items_code_first_layout():
    text = """Item Code Description Quantity Unit Price Total
API-001 Paracetamol BP 500mg 50 kg £125.00 £6,250.00
COL-012 Titanium Dioxide E171 15 kg £18.50 £277.50
"""
    items = extract_line_items(text)
    assert items == [
        {
            "item_code": "API-001",
            "description": "Paracetamol BP 500mg",
            "quantity": 50,
            "unit": "kg",
            "unit_price": 125.00,
            "total": 6250.00,
        },
        {
            "item_code": "COL-012",
            "description": "Titanium Dioxide E171",
            "quantity": 15,
            "unit": "kg",
            "unit_price": 18.50,
            "total": 277.50,
        },
    ]


def test_line_items_description_first_and_hyphenated_codes():
    text = """
    Mannitol Granular USP EC-M-440 120 kg £14.50 £1,740.00
    Ibuprofen BP 200mg GPS-A101 12.5 L £80.00 £1,000.00
    """
    items = extract_line_items(text)
    assert len(items) == 2
    assert items[0]["item_code"] == "EC-M-440"
    assert items[0]["description"] == "Mannitol Granular USP"
    assert items[0]["quantity"] == 120
    assert items[0]["unit"] == "kg"
    assert items[1]["item_code"] == "GPS-A101"
    assert items[1]["quantity"] == 12.5
    assert items[1]["unit"] == "l"


def test_line_items_skips_headers_missing_codes_and_malformed_rows():
    text = """
    Item Code Description Qty Unit Price Total
    Missing code row 10 kg £5.00 £50.00
    API-001 Missing prices 10 kg
    API-002 Unknown unit 10 boxes £5.00 £50.00
    Subtotal: £100.00
    """
    assert extract_line_items(text) == []
    assert extract_line_items("") == []
