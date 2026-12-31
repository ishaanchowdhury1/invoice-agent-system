"""Generate 4 additional synthetic sample invoices into data/invoices/.

Uses existing purchase orders PO-2024-006 through PO-2024-009 in
data/purchase_orders.json and leaves the original 5 invoices untouched.

Run from the repository root:
    python scripts/make_sample_invoices.py
"""

from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parent.parent
INVOICE_DIR = ROOT / "data" / "invoices"


def _write_invoice(
    filename: str,
    supplier: str,
    address: str,
    invoice_number: str,
    invoice_date: str,
    po_reference: str,
    rows: list[tuple[str, str, str, str, str]],
    subtotal: str,
    vat: str,
    total_due: str,
    note: str = "",
) -> Path:
    path = INVOICE_DIR / filename
    c = canvas.Canvas(str(path), pagesize=A4)
    _, height = A4

    y = height - 60
    c.setFont("Helvetica-Bold", 15)
    c.drawString(50, y, supplier)

    y -= 20
    c.setFont("Helvetica", 10)
    c.drawString(50, y, "INVOICE")

    y -= 16
    c.drawString(50, y, address)

    y -= 28
    c.drawString(50, y, f"Invoice Number: {invoice_number}")
    y -= 16
    c.drawString(50, y, f"Invoice Date: {invoice_date}")
    y -= 16
    c.drawString(50, y, f"PO Reference: {po_reference}")

    y -= 28
    c.setFont("Helvetica-Bold", 10)
    c.drawString(50, y, "Bill To: NIYAMRAI Limited, Hayes Business Centre, Uxbridge, UB4 0NE, UK")

    y -= 30
    c.drawString(50, y, "Item Code   Description                        Qty        Unit Price   Total")
    y -= 14
    c.setFont("Helvetica", 10)
    for code, desc, qty_unit, unit_price, line_total in rows:
        line = f"{code} {desc} {qty_unit} £{unit_price} £{line_total}"
        c.drawString(50, y, line)
        y -= 18

    y -= 16
    c.drawString(50, y, f"Subtotal: £{subtotal}")
    y -= 16
    c.drawString(50, y, f"VAT (20%): £{vat}")
    y -= 16
    c.setFont("Helvetica-Bold", 11)
    c.drawString(50, y, f"Total Due: £{total_due}")

    if note:
        y -= 28
        c.setFont("Helvetica", 9)
        c.drawString(50, y, note)

    c.showPage()
    c.save()
    return path


def main() -> None:
    INVOICE_DIR.mkdir(parents=True, exist_ok=True)

    generated = [
        # (a) Quantity higher than ordered (PO-2024-006: CS-801 ordered 200 kg, invoiced 250 kg)
        _write_invoice(
            filename="Invoice_6_Quantity_Over.pdf",
            supplier="ChemSource International",
            address="14 Harbour Road, Liverpool L3 4DG",
            invoice_number="CS-INV-6001",
            invoice_date="30 January 2024",
            po_reference="PO-2024-006",
            rows=[
                ("CS-801", "Dextrose Monohydrate", "250 kg", "5.20", "1,300.00"),
                ("CS-802", "Sucrose Pharma Grade", "150 kg", "7.80", "1,170.00"),
                ("CS-803", "Glycerol 99.5%", "100 L", "12.50", "1,250.00"),
            ],
            subtotal="3,720.00",
            vat="744.00",
            total_due="4,464.00",
            note="Synthetic test case: CS-801 billed at 250 kg vs 200 kg ordered.",
        ),
        # (b) Wrong line total and grand total arithmetic (PO-2024-007)
        # NC-450: 250 * 15.60 = 3,900.00 (printed 4,100.00)
        # Subtotal: 4,100.00 + 1,925.00 + 950.00 = 6,975.00; VAT 20% = 1,395.00
        # Total: 6,975.00 + 1,395.00 = 8,370.00 (printed 8,470.00)
        _write_invoice(
            filename="Invoice_7_Arithmetic_Error.pdf",
            supplier="Nordic Chemicals AB",
            address="Storgatan 22, 111 51 Stockholm, Sweden",
            invoice_number="NC-INV-7002",
            invoice_date="31 January 2024",
            po_reference="PO-2024-007",
            rows=[
                ("NC-450", "Polyethylene Glycol 4000", "250 kg", "15.60", "4,100.00"),
                ("NC-451", "Polysorbate 80 NF", "50 L", "38.50", "1,925.00"),
                ("NC-452", "Propylene Glycol USP", "100 L", "9.50", "950.00"),
            ],
            subtotal="6,975.00",
            vat="1,395.00",
            total_due="8,470.00",
            note="Synthetic test case: NC-450 line total and grand total arithmetic errors.",
        ),
        # (c) Unit mismatch (PO-2024-008: BPS-121 ordered in kg, invoiced in g)
        _write_invoice(
            filename="Invoice_8_Unit_Mismatch.pdf",
            supplier="British Pharmaceutical Supply",
            address="Unit 4, Oxford Business Park, OX4 2JZ",
            invoice_number="BPS-INV-8003",
            invoice_date="02 February 2024",
            po_reference="PO-2024-008",
            rows=[
                ("BPS-120", "Hydroxypropyl Cellulose", "60 kg", "42.00", "2,520.00"),
                ("BPS-121", "Carboxymethylcellulose Sodium", "80 g", "28.50", "2,280.00"),
                ("BPS-122", "Ethylcellulose N10", "40 kg", "35.00", "1,400.00"),
            ],
            subtotal="6,200.00",
            vat="1,240.00",
            total_due="7,440.00",
            note="Synthetic test case: BPS-121 invoiced in g vs kg on PO.",
        ),
        # (d) Item not on the PO (PO-2024-009 plus extra item CE-999)
        _write_invoice(
            filename="Invoice_9_Unordered_Item.pdf",
            supplier="Continental Excipients GmbH",
            address="Industriestrasse 9, 60314 Frankfurt, Germany",
            invoice_number="CE-INV-9004",
            invoice_date="04 February 2024",
            po_reference="PO-2024-009",
            rows=[
                ("CE-340", "Calcium Carbonate Precipitated", "300 kg", "4.80", "1,440.00"),
                ("CE-341", "Magnesium Oxide Light", "150 kg", "8.90", "1,335.00"),
                ("CE-342", "Calcium Phosphate Dibasic", "200 kg", "6.70", "1,340.00"),
                ("CE-999", "Unordered Additive", "10 kg", "25.00", "250.00"),
            ],
            subtotal="4,365.00",
            vat="873.00",
            total_due="5,238.00",
            note="Synthetic test case: CE-999 is not listed on PO-2024-009.",
        ),
    ]

    for path in generated:
        print(f"Generated {path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
