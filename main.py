import sys
from pathlib import Path

from workflows.workflow import app

INVOICE_DIR = Path(__file__).resolve().parent / "data" / "invoices"


def process(path):
    return app.invoke({"invoice_path": str(path)})


def print_detail(path):
    result = process(path)
    fields = result["document"]["fields"]
    matching = result.get("matching") or {}

    print(f"\nInvoice:    {Path(path).name}")
    print(f"Supplier:   {fields.get('supplier')}")
    print(f"Number:     {fields.get('invoice_number')}   Date: {fields.get('invoice_date')}")
    print(f"PO match:   {matching.get('matched_po')} ({matching.get('method')}, confidence {matching.get('confidence')})")
    print(f"Decision:   {result['decision'].upper()} (confidence {result['decision_confidence']})")
    print("Reasons:")
    for reason in result["reasons"]:
        print(f"  - {reason}")
    print("Audit trail:")
    for step in result["audit_trail"]:
        print(f"  {step['agent']:<12} {step['summary']}  (confidence {step['confidence']})")


def print_summary():
    print(f"{'Invoice':<34}{'PO match':<36}{'Decision':<15}Conf.")
    print("-" * 91)
    for path in sorted(INVOICE_DIR.glob("*.pdf")):
        result = process(path)
        matching = result.get("matching") or {}
        po = f"{matching.get('matched_po')} ({matching.get('method')})" if matching.get("matched_po") else "none"
        print(f"{path.name:<34}{po:<36}{result['decision']:<15}{result['decision_confidence']}")


if __name__ == "__main__":
    if len(sys.argv) > 1:
        print_detail(sys.argv[1])
    else:
        print_summary()
