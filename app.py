from pathlib import Path
import tempfile

import pandas as pd
import streamlit as st

from workflows.workflow import app as pipeline

ROOT = Path(__file__).resolve().parent
INVOICE_DIR = ROOT / "data" / "invoices"

BADGE_STYLES = {
    "auto_approve": ("#15803d", "#dcfce7", "AUTO APPROVE"),
    "manual_review": ("#b45309", "#fef3c7", "MANUAL REVIEW"),
    "escalate": ("#b91c1c", "#fee2e2", "ESCALATE"),
}


def _render_badge(decision: str) -> None:
    fg, bg, label = BADGE_STYLES.get(decision, ("#374151", "#f3f4f6", decision.upper()))
    st.markdown(
        f'<span style="display:inline-block;padding:0.35rem 0.9rem;border-radius:999px;'
        f'background-color:{bg};color:{fg};font-weight:700;font-size:1rem;'
        f'border:1px solid {fg}33;">{label}</span>',
        unsafe_allow_html=True,
    )


def _run_pipeline(invoice_path: Path) -> dict:
    return pipeline.invoke({"invoice_path": str(invoice_path)})


def main() -> None:
    st.set_page_config(page_title="Invoice Reconciliation Demo", layout="wide")
    st.title("Invoice Reconciliation Demo")
    st.caption("Rule-based pipeline, no AI model is used.")

    sample_paths = sorted(INVOICE_DIR.glob("*.pdf"))
    sample_names = [p.name for p in sample_paths]

    source = st.radio(
        "Choose invoice source",
        ["Sample invoice", "Upload PDF"],
        horizontal=True,
    )

    result = None
    selected_label = None

    if source == "Sample invoice":
        if not sample_names:
            st.warning("No sample invoice PDFs were found in data/invoices/.")
            return
        selected_name = st.selectbox("Select a sample invoice", sample_names)
        selected_path = INVOICE_DIR / selected_name
        selected_label = selected_name
        try:
            with st.spinner("Running reconciliation pipeline..."):
                result = _run_pipeline(selected_path)
        except Exception as exc:
            st.error(f"Could not process {selected_name}. Please check the file and try again. ({exc})")
            return
    else:
        uploaded = st.file_uploader("Upload an invoice PDF", type=["pdf"])
        if uploaded is None:
            st.info("Upload a PDF invoice above, or switch to a sample invoice to try the pipeline.")
            return
        selected_label = uploaded.name
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                tmp.write(uploaded.getvalue())
                tmp_path = Path(tmp.name)
            with st.spinner("Running reconciliation pipeline..."):
                result = _run_pipeline(tmp_path)
        except Exception as exc:
            st.error(f"Could not process {uploaded.name}. Please upload a valid PDF and try again. ({exc})")
            return
        finally:
            if tmp_path is not None and tmp_path.exists():
                tmp_path.unlink()

    if result is None:
        return

    document = result.get("document") or {}
    fields = document.get("fields") or {}
    matching = result.get("matching") or {}
    discrepancies = result.get("discrepancies") or []
    decision = result.get("decision", "manual_review")
    reasons = result.get("reasons") or []
    audit_trail = result.get("audit_trail") or []

    st.divider()
    st.subheader(f"Result: {selected_label}")

    if document.get("error"):
        st.warning(f"Document warning: {document['error']}")

    col_decision, col_po, col_ext, col_dec_conf = st.columns(4)
    with col_decision:
        st.markdown("**Decision**")
        _render_badge(decision)
    with col_po:
        po_number = matching.get("matched_po") or "None"
        po_method = matching.get("method") or "none"
        st.metric("Matched PO", po_number, delta=po_method if matching.get("matched_po") else None)
    with col_ext:
        ext_conf = document.get("extraction_confidence", 0.0)
        ocr_label = "OCR" if document.get("used_ocr") else "Text layer"
        st.metric("Extraction confidence", f"{ext_conf:.2f}", delta=ocr_label)
    with col_dec_conf:
        dec_conf = result.get("decision_confidence", 0.0)
        st.metric("Decision confidence", f"{dec_conf:.2f}")

    if fields:
        st.markdown(
            f"**Supplier:** {fields.get('supplier', '—')}  |  "
            f"**Invoice #:** {fields.get('invoice_number', '—')}  |  "
            f"**Date:** {fields.get('invoice_date', '—')}"
        )

    st.subheader("Reasons")
    for reason in reasons:
        st.markdown(f"- {reason}")

    st.subheader("Discrepancies")
    if discrepancies:
        rows = [
            {
                "Type": d.get("type", ""),
                "Severity": d.get("severity", ""),
                "Item": d.get("item_code", "—"),
                "Message": d.get("message", ""),
            }
            for d in discrepancies
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.success("No discrepancies found.")

    st.subheader("Matched PO details")
    if matching.get("matched_po"):
        st.write(
            f"**PO Number:** `{matching['matched_po']}` · "
            f"**Method:** `{matching.get('method', 'none')}` · "
            f"**Match confidence:** `{matching.get('confidence', 0.0):.2f}` · "
            f"**Supplier similarity:** `{matching.get('supplier_similarity', 0.0):.2f}`"
        )
    else:
        st.write("No matching purchase order found.")

    if document.get("notes"):
        st.subheader("Extraction notes")
        for note in document["notes"]:
            st.markdown(f"- {note}")

    st.subheader("Audit trail")
    if audit_trail:
        st.dataframe(pd.DataFrame(audit_trail), use_container_width=True, hide_index=True)
    else:
        st.write("No audit trail entries recorded.")

    with st.expander("Raw extracted text"):
        raw_text = document.get("raw_text") or ""
        if raw_text:
            st.code(raw_text, language="text")
        else:
            st.write("No text was extracted from this file.")


if __name__ == "__main__":
    main()
