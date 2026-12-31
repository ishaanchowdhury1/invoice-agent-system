from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def test_app_loads_and_shows_decision_for_sample_invoice():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    assert not at.exception

    captions = [c.value for c in at.caption]
    assert any("Rule-based pipeline, no AI model is used." in c for c in captions)

    markdowns = "\n".join(m.value for m in at.markdown)
    assert "AUTO APPROVE" in markdowns

    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Matched PO"] == "PO-2024-001"
    assert metrics["Extraction confidence"] == "0.95"


def test_app_updates_decision_when_switching_sample_invoice():
    at = AppTest.from_file(str(ROOT / "app.py"), default_timeout=30).run()
    at.selectbox[0].select("Invoice_4_Price_Trap.pdf").run()
    assert not at.exception

    markdowns = "\n".join(m.value for m in at.markdown)
    assert "ESCALATE" in markdowns

    metrics = {m.label: m.value for m in at.metric}
    assert metrics["Matched PO"] == "PO-2024-004"
