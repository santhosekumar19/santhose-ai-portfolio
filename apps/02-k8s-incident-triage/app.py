import json
from pathlib import Path
import streamlit as st
from k8s_triage.graph import build_triage_graph

st.set_page_config(page_title="LangGraph K8s Triage", layout="wide")
st.title("Project 2: LangGraph Kubernetes Incident Triage (HITL)")

alerts = json.loads((Path(__file__).parent / "data" / "alerts.json").read_text(encoding="utf-8"))
selected = st.sidebar.selectbox("Select Alert", alerts, format_func=lambda a: f"{a['alert_id']} ({a['reason']})")
st.code(selected["logs"], language="text")

if "graph" not in st.session_state:
    st.session_state.graph = build_triage_graph()

thread_cfg = {"configurable": {"thread_id": selected["alert_id"]}, "recursion_limit": 6}

if st.button("1. Run Triage (Stops at HITL Gate)", type="primary"):
    state = {
        "alert_id": selected["alert_id"],
        "pod": selected["pod"],
        "namespace": selected["namespace"],
        "raw_logs": selected["logs"],
        "sanitized_logs": "",
        "diagnosis": None,
        "approved": False,
        "execution_status": "PENDING_APPROVAL",
    }
    st.session_state.graph.invoke(state, config=thread_cfg)
    snap = st.session_state.graph.get_state(thread_cfg)
    st.json(snap.values)

col1, col2 = st.columns(2)
if col1.button("2a. Approve & Execute Remediation"):
    st.session_state.graph.update_state(thread_cfg, {"approved": True})
    res = st.session_state.graph.invoke(None, config=thread_cfg)
    st.success(res["execution_status"])
if col2.button("2b. Reject Remediation"):
    st.session_state.graph.update_state(thread_cfg, {"approved": False})
    res = st.session_state.graph.invoke(None, config=thread_cfg)
    st.warning(res["execution_status"])
