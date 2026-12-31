import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from agents.discrepancy_agent import discrepancy_agent  # noqa: E402
from agents.matching_agent import matching_agent  # noqa: E402
from agents.resolution_agent import resolution_agent  # noqa: E402


def _base_state(
    inv_items=None,
    po_items=None,
    fields=None,
    supplier_similarity=1.0,
    confidence=0.95,
):
    default_po = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 100.00,
    }]
    default_inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 100.00,
        "total": 1000.00,
    }]
    default_fields = {
        "supplier": "Test Supplier Ltd",
        "subtotal": 1000.00,
        "vat": 200.00,
        "total": 1200.00,
    }
    return {
        "document": {
            "fields": default_fields if fields is None else fields,
            "line_items": default_inv if inv_items is None else inv_items,
            "extraction_confidence": confidence,
        },
        "matching": {
            "matched_po": "PO-TEST-001",
            "method": "po_reference",
            "confidence": confidence,
            "supplier_similarity": supplier_similarity,
            "po_items": default_po if po_items is None else po_items,
        },
        "audit_trail": [],
    }


# --- discrepancy_agent ---

def test_discrepancy_clean_match_has_none():
    result = discrepancy_agent(_base_state())
    assert result["discrepancies"] == []
    assert result["audit_trail"][-1]["agent"] == "discrepancy"


def test_discrepancy_price_just_below_5_percent_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 104.99,
        "total": 1049.90,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1049.90, "vat": 209.98, "total": 1259.88}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "PRICE_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_price_just_above_5_percent_is_high():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 105.01,
        "total": 1050.10,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1050.10, "vat": 210.02, "total": 1260.12}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "PRICE_MISMATCH"
    assert issues[0]["severity"] == "high"


def test_discrepancy_price_at_exact_5_percent_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 105.00,
        "total": 1050.00,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1050.00, "vat": 210.00, "total": 1260.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "PRICE_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_price_below_po_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 90.00,
        "total": 900.00,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 900.00, "vat": 180.00, "total": 1080.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "PRICE_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_quantity_over_order_is_high():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 12,
        "unit": "kg",
        "unit_price": 100.00,
        "total": 1200.00,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1200.00, "vat": 240.00, "total": 1440.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "QUANTITY_MISMATCH"
    assert issues[0]["severity"] == "high"


def test_discrepancy_quantity_under_order_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 8,
        "unit": "kg",
        "unit_price": 100.00,
        "total": 800.00,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 800.00, "vat": 160.00, "total": 960.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "QUANTITY_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_unit_mismatch_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "g",
        "unit_price": 100.00,
        "total": 1000.00,
    }]
    issues = discrepancy_agent(_base_state(inv_items=inv))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "UNIT_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_item_not_in_po_is_high():
    inv = [
        {
            "item_code": "TST-001",
            "description": "Test Material",
            "quantity": 10,
            "unit": "kg",
            "unit_price": 100.00,
            "total": 1000.00,
        },
        {
            "item_code": "EXT-999",
            "description": "Unordered Item",
            "quantity": 1,
            "unit": "kg",
            "unit_price": 50.00,
            "total": 50.00,
        },
    ]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1050.00, "vat": 210.00, "total": 1260.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "ITEM_NOT_IN_PO"
    assert issues[0]["severity"] == "high"
    assert issues[0]["item_code"] == "EXT-999"


def test_discrepancy_wrong_line_total_is_medium():
    inv = [{
        "item_code": "TST-001",
        "description": "Test Material",
        "quantity": 10,
        "unit": "kg",
        "unit_price": 100.00,
        "total": 1050.00,
    }]
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1050.00, "vat": 210.00, "total": 1260.00}
    issues = discrepancy_agent(_base_state(inv_items=inv, fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "LINE_TOTAL_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_wrong_subtotal_is_medium():
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 999.00, "vat": 200.00, "total": 1199.00}
    issues = discrepancy_agent(_base_state(fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "SUBTOTAL_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_wrong_grand_total_is_medium():
    fields = {"supplier": "Test Supplier Ltd", "subtotal": 1000.00, "vat": 200.00, "total": 1250.00}
    issues = discrepancy_agent(_base_state(fields=fields))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "TOTAL_MISMATCH"
    assert issues[0]["severity"] == "medium"


def test_discrepancy_item_not_invoiced_is_low():
    po_items = [
        {"item_code": "TST-001", "description": "Test", "quantity": 10, "unit": "kg", "unit_price": 100.00},
        {"item_code": "TST-002", "description": "Missing", "quantity": 5, "unit": "kg", "unit_price": 20.00},
    ]
    issues = discrepancy_agent(_base_state(po_items=po_items))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "ITEM_NOT_INVOICED"
    assert issues[0]["severity"] == "low"


def test_discrepancy_supplier_mismatch_is_medium():
    issues = discrepancy_agent(_base_state(supplier_similarity=0.5))["discrepancies"]
    assert len(issues) == 1
    assert issues[0]["type"] == "SUPPLIER_MISMATCH"
    assert issues[0]["severity"] == "medium"


# --- matching_agent ---

def test_matching_by_po_reference():
    state = {
        "document": {
            "fields": {"po_reference": "PO-2024-001", "supplier": "PharmaChem Supplies Ltd"},
            "line_items": [{"item_code": "API-001"}],
        },
        "audit_trail": [],
    }
    matching = matching_agent(state)["matching"]
    assert matching["matched_po"] == "PO-2024-001"
    assert matching["method"] == "po_reference"
    assert matching["confidence"] == 0.95


def test_matching_fallback_by_supplier_and_items_is_capped_at_085():
    state = {
        "document": {
            "fields": {"supplier": "PharmaChem Supplies Ltd"},
            "line_items": [
                {"item_code": "API-001"},
                {"item_code": "EXC-023"},
            ],
        },
        "audit_trail": [],
    }
    matching = matching_agent(state)["matching"]
    assert matching["matched_po"] == "PO-2024-001"
    assert matching["method"] == "supplier_and_items"
    assert matching["confidence"] == 0.85


def test_matching_unknown_po_reference_falls_back():
    state = {
        "document": {
            "fields": {"po_reference": "PO-9999-999", "supplier": "EuroChem Trading Ltd"},
            "line_items": [{"item_code": "EC-M-440"}, {"item_code": "EC-T-892"}],
        },
        "audit_trail": [],
    }
    matching = matching_agent(state)["matching"]
    assert matching["matched_po"] == "PO-2024-005"
    assert matching["method"] == "supplier_and_items"
    assert matching["confidence"] <= 0.85


def test_matching_no_match():
    state = {
        "document": {
            "fields": {"supplier": "Unrelated Bakery Co"},
            "line_items": [{"item_code": "ZZZ-999"}],
        },
        "audit_trail": [],
    }
    matching = matching_agent(state)["matching"]
    assert matching["matched_po"] is None
    assert matching["method"] == "none"
    assert matching["confidence"] == 0.0


# --- resolution_agent ---

def _res_state(
    *,
    line_items=None,
    error=None,
    matched_po="PO-2024-001",
    method="po_reference",
    extraction_confidence=0.95,
    match_confidence=0.95,
    discrepancies=None,
):
    doc = {
        "line_items": [{"item_code": "API-001"}] if line_items is None else line_items,
        "extraction_confidence": extraction_confidence,
    }
    if error is not None:
        doc["error"] = error
    matching = None if matched_po is False else {
        "matched_po": matched_po,
        "method": method,
        "confidence": match_confidence,
    }
    return {
        "document": doc,
        "matching": matching,
        "discrepancies": discrepancies or [],
        "audit_trail": [],
    }


def test_resolution_auto_approve_when_clean_and_high_confidence():
    result = resolution_agent(_res_state(extraction_confidence=0.80, match_confidence=0.95))
    assert result["decision"] == "auto_approve"
    assert result["decision_confidence"] == 0.80
    assert result["reasons"] == ["Invoice matches the purchase order"]


def test_resolution_document_error_is_manual_review():
    result = resolution_agent(_res_state(line_items=[], error="Corrupted or unreadable PDF", extraction_confidence=0.0))
    assert result["decision"] == "manual_review"
    assert result["reasons"] == ["Corrupted or unreadable PDF"]


def test_resolution_no_line_items_is_manual_review():
    result = resolution_agent(_res_state(line_items=[], extraction_confidence=0.2))
    assert result["decision"] == "manual_review"
    assert "No line items" in result["reasons"][0]


def test_resolution_no_matching_po_is_escalate():
    result = resolution_agent(_res_state(matched_po=None, method="none", match_confidence=0.0))
    assert result["decision"] == "escalate"
    assert "No matching purchase order" in result["reasons"][0]


def test_resolution_high_severity_discrepancy_is_escalate():
    discs = [{"type": "PRICE_MISMATCH", "severity": "high", "message": "Price too high"}]
    result = resolution_agent(_res_state(discrepancies=discs))
    assert result["decision"] == "escalate"
    assert "Price too high" in result["reasons"]


def test_resolution_medium_severity_discrepancy_is_manual_review():
    discs = [{"type": "UNIT_MISMATCH", "severity": "medium", "message": "Unit mismatch"}]
    result = resolution_agent(_res_state(discrepancies=discs))
    assert result["decision"] == "manual_review"
    assert "Unit mismatch" in result["reasons"]


def test_resolution_fallback_match_method_is_manual_review():
    result = resolution_agent(_res_state(method="supplier_and_items", match_confidence=0.85))
    assert result["decision"] == "manual_review"
    assert any("without a PO number" in r for r in result["reasons"])


def test_resolution_low_confidence_below_080_is_manual_review():
    result = resolution_agent(_res_state(extraction_confidence=0.79, match_confidence=0.95))
    assert result["decision"] == "manual_review"
    assert any("below 0.8" in r for r in result["reasons"])


def test_resolution_escalate_overrides_manual_review():
    discs = [
        {"type": "UNIT_MISMATCH", "severity": "medium", "message": "Unit mismatch"},
        {"type": "ITEM_NOT_IN_PO", "severity": "high", "message": "Unknown item"},
    ]
    result = resolution_agent(_res_state(discrepancies=discs, extraction_confidence=0.70))
    assert result["decision"] == "escalate"
    assert result["audit_trail"][-1]["agent"] == "resolution"
