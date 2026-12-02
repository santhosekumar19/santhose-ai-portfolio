import json
from pathlib import Path

import streamlit as st

from core_ai_platform import PIIRedactor, PlatformSettings, PromptInjectionGuard, SecureOllamaClient, SecurityViolationError
from invoice_reconciliation.engine import ReconciliationEngine
from invoice_reconciliation.models import GoodsReceipt, PurchaseOrder

st.set_page_config(page_title="3-Way Invoice Reconciliation", layout="wide")
st.title("Project 1: Deterministic 3-Way Invoice & PO Reconciliation")
st.caption("Local Ollama (llama3.2:latest) · Pydantic v2 Validation · PII Redaction · DeBERTa Prompt-Injection Guard")

DATA_PATH = Path(__file__).parent / "data" / "sample_cases.json"
cases = json.loads(DATA_PATH.read_text(encoding="utf-8"))
case_by_label = {f"{c['case_id']} — {c['label']}": c for c in cases}

selected_label = st.sidebar.selectbox("Load Sample Scenario", list(case_by_label.keys()))
use_deberta = st.sidebar.checkbox(
    "Enable DeBERTa Injection Classifier (downloads model on 1st run)",
    value=False,
)
selected = case_by_label[selected_label]

col1, col2 = st.columns(2)
with col1:
    st.subheader("Raw Vendor Invoice Input")
    raw_text = st.text_area("Invoice Text", value=selected["raw_invoice_text"], height=220)
with col2:
    st.subheader("Purchase Order & Goods Receipt")
    st.json({"purchase_order": selected["purchase_order"], "goods_receipt": selected["goods_receipt"]})

if st.button("Run 3-Way Reconciliation", type="primary"):
    redactor = PIIRedactor()
    redaction = redactor.redact(raw_text)

    st.subheader("1. Security & PII Pre-Flight")
    c1, c2 = st.columns(2)
    c1.metric("PII Tokens Redacted", redaction.total_redactions)
    c2.write({"redacted_counts": redaction.redacted_counts})
    with st.expander("Sanitized Prompt Sent to Ollama"):
        st.code(redaction.sanitized_text)

    settings = PlatformSettings(enable_injection_guard=use_deberta)
    guard = PromptInjectionGuard()

    try:
        # Always run fast heuristic injection check; full DeBERTa runs when checkbox is enabled
        if not use_deberta:
            for pattern in guard._FAST_HEURISTICS:
                if pattern.search(raw_text):
                    raise SecurityViolationError("Blocked potential prompt injection (heuristic_pattern_match).")

        engine = ReconciliationEngine(client=SecureOllamaClient(settings=settings))
        verdict = engine.reconcile(
            raw_invoice_text=raw_text,
            purchase_order=PurchaseOrder(**selected["purchase_order"]),
            goods_receipt=GoodsReceipt(**selected["goods_receipt"]),
            existing_invoice_ids=set(selected["existing_invoice_ids"]),
        )

        st.subheader("2. Deterministic Reconciliation Verdict")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Verdict", verdict.status.value)
        m2.metric("Invoice Total", f"${verdict.invoice_total:,.2f}")
        m3.metric("PO Total", f"${verdict.po_total:,.2f}")
        m4.metric("Variance", f"${verdict.variance_amount:,.2f}")

        if verdict.discrepancies:
            st.error("Discrepancies Found")
            st.table([d.model_dump() for d in verdict.discrepancies])
        else:
            st.success("Exact 3-way match verified.")

        with st.expander("Validated Pydantic Output"):
            st.json(verdict.model_dump())

    except SecurityViolationError as exc:
        st.error(f"SECURITY BLOCKED: {exc}")
