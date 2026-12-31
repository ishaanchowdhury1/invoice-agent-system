MIN_CONFIDENCE = 0.80   # below this confidence a person must check the invoice

LEVELS = {"auto_approve": 0, "manual_review": 1, "escalate": 2}


def resolution_agent(state: dict) -> dict:
    """Make the final recommendation: auto_approve, manual_review or escalate."""
    document = state.get("document", {})
    matching = state.get("matching")
    discrepancies = state.get("discrepancies", [])

    extraction_confidence = document.get("extraction_confidence", 0.0)
    confidence = extraction_confidence
    if matching:
        confidence = min(confidence, matching["confidence"])
    confidence = round(confidence, 2)

    decision = "auto_approve"
    reasons = []

    def raise_to(level, reason):
        nonlocal decision
        reasons.append(reason)
        if LEVELS[level] > LEVELS[decision]:
            decision = level

    if document.get("error"):
        raise_to("manual_review", document["error"])
    elif not document.get("line_items"):
        raise_to("manual_review", "No line items could be read from the invoice")
    elif not matching or not matching["matched_po"]:
        raise_to("escalate", "No matching purchase order was found")
    else:
        for d in discrepancies:
            level = "escalate" if d["severity"] == "high" else "manual_review"
            raise_to(level, d["message"])
        if matching["method"] != "po_reference":
            raise_to("manual_review", "Matched without a PO number on the invoice (matched by supplier and items)")
        if confidence < MIN_CONFIDENCE:
            raise_to("manual_review", f"Confidence {confidence:.2f} is below {MIN_CONFIDENCE}")

    if not reasons:
        reasons.append("Invoice matches the purchase order")

    trail = list(state.get("audit_trail", []))
    trail.append({"agent": "resolution", "summary": f"Decision: {decision}", "confidence": confidence})

    return {
        **state,
        "decision": decision,
        "decision_confidence": confidence,
        "reasons": reasons,
        "audit_trail": trail,
    }
