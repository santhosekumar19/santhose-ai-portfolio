import streamlit as st
from runbook_copilot.pipeline import RunbookRAGCopilot

st.set_page_config(page_title="RAG + MCP Runbook Copilot", layout="wide")
st.title("Project 6: LangGraph + RBAC RAG + MCP Runbook Copilot")

team = st.sidebar.selectbox("User RBAC Team", ["payments", "security"])
open_ticket = st.sidebar.checkbox("Trigger MCP Incident Ticket (citation-gated)", value=False)
query = st.text_input("Engineering Question", value="How do I fix Redis connection pool saturation?")

if st.button("Ask Copilot", type="primary"):
    res = RunbookRAGCopilot().ask(query, user_team=team, open_ticket=open_ticket)
    st.json(res.model_dump())
