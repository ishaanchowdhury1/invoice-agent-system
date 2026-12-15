PRICE_TOLERANCE = 0.01        # pounds; ignore rounding differences
HIGH_PRICE_INCREASE = 0.05    # a price more than 5% above the PO is a serious problem
MONEY_TOLERANCE = 0.01


def discrepancy_agent(state: dict) -> dict:
    """Compare the invoice with its purchase order and list every difference."""
    document = state["document"]
    matching = state["matching"]
    fields = document["fields"]
    invoice_items = document["line_items"]
    po_map = {item["item_code"]: item for item in matching["po_items"]}

    found = []

    def add(kind, severity, message, **extra):
        found.append({"type": kind, "severity": severity, "message": message, **extra})

    for inv in invoice_items:
        code = inv["item_code"]
        po = po_map.get(code)

        if po is None:
            add("ITEM_NOT_IN_PO", "high", f"{code} is not on the purchase order", item_code=code)
            continue

        price_diff = inv["unit_price"] - po["unit_price"]
        if abs(price_diff) > PRICE_TOLERANCE:
            pct = price_diff / po["unit_price"]
            severity = "high" if pct > HIGH_PRICE_INCREASE else "medium"
            add(
                "PRICE_MISMATCH", severity,
                f"{code}: invoice £{inv['unit_price']:.2f} vs PO £{po['unit_price']:.2f} ({pct:+.1%})",
                item_code=code, invoice_price=inv["unit_price"], po_price=po["unit_price"],
                difference_pct=round(pct * 100, 1),
            )

        if inv["quantity"] != po["quantity"]:
            severity = "high" if inv["quantity"] > po["quantity"] else "medium"
            add(
                "QUANTITY_MISMATCH", severity,
                f"{code}: invoice quantity {inv['quantity']} vs PO {po['quantity']}",
                item_code=code, invoice_quantity=inv["quantity"], po_quantity=po["quantity"],
            )

        if inv.get("unit") and po.get("unit") and inv["unit"].lower() != po["unit"].lower():
            add("UNIT_MISMATCH", "medium",
                f"{code}: invoice unit {inv['unit']} vs PO {po['unit']}", item_code=code)

        if abs(inv["quantity"] * inv["unit_price"] - inv["total"]) > MONEY_TOLERANCE:
            add("LINE_TOTAL_MISMATCH", "medium",
                f"{code}: quantity x price does not equal the line total", item_code=code)

    invoiced_codes = {inv["item_code"] for inv in invoice_items}
    for code in po_map:
        if code not in invoiced_codes:
            add("ITEM_NOT_INVOICED", "low", f"{code} is on the PO but not on the invoice", item_code=code)

    if matching.get("supplier_similarity", 1.0) < 0.8:
        add("SUPPLIER_MISMATCH", "medium",
            f"Invoice supplier '{fields.get('supplier')}' does not look like the PO supplier")

    lines_sum = round(sum(inv["total"] for inv in invoice_items), 2)
    subtotal = fields.get("subtotal")
    if subtotal is not None and abs(lines_sum - subtotal) > MONEY_TOLERANCE:
        add("SUBTOTAL_MISMATCH", "medium",
            f"Line totals add up to £{lines_sum:.2f} but the invoice subtotal is £{subtotal:.2f}")

    if None not in (subtotal, fields.get("vat"), fields.get("total")):
        if abs(subtotal + fields["vat"] - fields["total"]) > MONEY_TOLERANCE:
            add("TOTAL_MISMATCH", "medium", "Subtotal plus VAT does not equal the invoice total")

    trail = list(state.get("audit_trail", []))
    trail.append({
        "agent": "discrepancy",
        "summary": f"Found {len(found)} discrepanc{'y' if len(found) == 1 else 'ies'}",
        "confidence": matching["confidence"],
    })

    return {**state, "discrepancies": found, "audit_trail": trail}
