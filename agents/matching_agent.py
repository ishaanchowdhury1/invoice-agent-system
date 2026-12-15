import json
import re
from difflib import SequenceMatcher
from pathlib import Path

PO_FILE = Path(__file__).resolve().parent.parent / "data" / "purchase_orders.json"

REFERENCE_CONFIDENCE = 0.95    # matched using the PO number printed on the invoice
FALLBACK_MIN_SCORE = 0.60      # below this, we do not trust a guessed match
FALLBACK_MAX_CONFIDENCE = 0.85 # a guessed match is never as sure as a printed PO number

COMPANY_WORDS = {"ltd", "limited", "co", "plc", "inc", "llc", "gmbh", "ab", "company"}


def load_purchase_orders():
    with open(PO_FILE, encoding="utf-8") as f:
        return json.load(f)["purchase_orders"]


def _normalize(name: str) -> str:
    words = re.sub(r"[^a-z0-9 ]", " ", name.lower()).split()
    return " ".join(w for w in words if w not in COMPANY_WORDS)


def supplier_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, _normalize(a), _normalize(b)).ratio()


def _po_items(po: dict):
    return [
        {
            "item_code": li["item_id"],
            "description": li["description"],
            "quantity": li["quantity"],
            "unit": li["unit"],
            "unit_price": li["unit_price"],
        }
        for li in po["line_items"]
    ]


def matching_agent(state: dict) -> dict:
    """Find the purchase order for this invoice.

    1. Use the PO number printed on the invoice.
    2. If it is missing or unknown, guess from the supplier name and the item codes.
    """
    document = state["document"]
    fields = document["fields"]
    invoice_codes = {item["item_code"] for item in document["line_items"]}
    purchase_orders = load_purchase_orders()
    by_number = {po["po_number"]: po for po in purchase_orders}

    reference = fields.get("po_reference")
    notes = []
    po, method, confidence = None, "none", 0.0

    if reference and reference in by_number:
        po, method, confidence = by_number[reference], "po_reference", REFERENCE_CONFIDENCE
    else:
        notes.append(
            f"PO reference {reference} is not in the PO database" if reference
            else "Invoice has no PO reference"
        )

        best, best_score = None, 0.0
        for candidate in purchase_orders:
            supplier_score = supplier_similarity(fields.get("supplier", ""), candidate["supplier"])
            po_codes = {li["item_id"] for li in candidate["line_items"]}
            overlap = len(invoice_codes & po_codes) / len(invoice_codes) if invoice_codes else 0.0
            score = 0.5 * supplier_score + 0.5 * overlap
            if score > best_score:
                best, best_score = candidate, score

        if best is not None and best_score >= FALLBACK_MIN_SCORE:
            po, method = best, "supplier_and_items"
            confidence = round(min(best_score, FALLBACK_MAX_CONFIDENCE), 2)
            notes.append(f"Matched {best['po_number']} by supplier name and item codes")
        else:
            notes.append("No purchase order matched well enough")

    similarity = supplier_similarity(fields.get("supplier", ""), po["supplier"]) if po else 0.0

    trail = list(state.get("audit_trail", []))
    trail.append({
        "agent": "matching",
        "summary": f"Matched {po['po_number']} ({method})" if po else "No purchase order found",
        "confidence": confidence,
    })

    return {
        **state,
        "matching": {
            "matched_po": po["po_number"] if po else None,
            "method": method,
            "confidence": confidence,
            "supplier_similarity": round(similarity, 2),
            "po_items": _po_items(po) if po else [],
            "notes": notes,
        },
        "audit_trail": trail,
    }
