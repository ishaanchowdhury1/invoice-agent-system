import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from workflows.workflow import app  # noqa: E402

INVOICES = ROOT / "data" / "invoices"


def run(name):
    return app.invoke({"invoice_path": str(INVOICES / name)})


@pytest.mark.parametrize("name, decision, method", [
    ("Invoice_1_Baseline.pdf", "auto_approve", "po_reference"),
    ("Invoice_2_Scanned.pdf", "auto_approve", "po_reference"),
    ("Invoice_3_Different_Format.pdf", "auto_approve", "po_reference"),
    ("Invoice_4_Price_Trap.pdf", "escalate", "po_reference"),
    ("Invoice_5_Missing_PO.pdf", "manual_review", "supplier_and_items"),
    ("Invoice_6_Quantity_Over.pdf", "escalate", "po_reference"),
    ("Invoice_7_Arithmetic_Error.pdf", "manual_review", "po_reference"),
    ("Invoice_8_Unit_Mismatch.pdf", "manual_review", "po_reference"),
    ("Invoice_9_Unordered_Item.pdf", "escalate", "po_reference"),
])
def test_decision_for_each_sample_invoice(name, decision, method):
    result = run(name)
    assert result["decision"] == decision
    assert result["matching"]["method"] == method


def test_scanned_invoice_uses_ocr():
    result = run("Invoice_2_Scanned.pdf")
    assert result["document"]["used_ocr"] is True
    assert len(result["document"]["line_items"]) == 3


def test_price_trap_is_caught():
    result = run("Invoice_4_Price_Trap.pdf")
    price_issues = [d for d in result["discrepancies"] if d["type"] == "PRICE_MISMATCH"]
    assert len(price_issues) == 1
    assert price_issues[0]["item_code"] == "GPS-A101"
    assert price_issues[0]["difference_pct"] == 10.0


def test_missing_po_is_found_by_supplier_and_items():
    result = run("Invoice_5_Missing_PO.pdf")
    assert result["matching"]["matched_po"] == "PO-2024-005"
    assert result["matching"]["confidence"] <= 0.85


def test_new_sample_invoices_flag_expected_discrepancies():
    qty = run("Invoice_6_Quantity_Over.pdf")
    assert [d["type"] for d in qty["discrepancies"]] == ["QUANTITY_MISMATCH"]

    arith = run("Invoice_7_Arithmetic_Error.pdf")
    assert {d["type"] for d in arith["discrepancies"]} == {"LINE_TOTAL_MISMATCH", "TOTAL_MISMATCH"}

    unit = run("Invoice_8_Unit_Mismatch.pdf")
    assert [d["type"] for d in unit["discrepancies"]] == ["UNIT_MISMATCH"]

    extra = run("Invoice_9_Unordered_Item.pdf")
    assert [d["type"] for d in extra["discrepancies"]] == ["ITEM_NOT_IN_PO"]
    assert extra["discrepancies"][0]["item_code"] == "CE-999"


def test_cli_json_output():
    proc = subprocess.run(
        [sys.executable, str(ROOT / "main.py"), str(INVOICES / "Invoice_1_Baseline.pdf"), "--json"],
        capture_output=True,
        text=True,
        check=True,
    )
    payload = json.loads(proc.stdout)
    assert payload["decision"] == "auto_approve"
    assert payload["matching"]["matched_po"] == "PO-2024-001"
    assert isinstance(payload["audit_trail"], list)
