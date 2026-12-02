from pathlib import Path
import streamlit as st
from db_mcp_auditor.auditor import DBMigrationAuditor

st.set_page_config(page_title="MCP DB Migration Auditor", layout="wide")
st.title("Project 5: Zero-Trust MCP DB Migration Auditor")

mig_dir = Path(__file__).parent / "data" / "migrations"
files = [p.name for p in sorted(mig_dir.glob("*.sql"))]
choice = st.selectbox("Select Allowlisted Migration", files)
st.code((mig_dir / choice).read_text(encoding="utf-8"), language="sql")

if st.button("Audit via MCP Tool", type="primary"):
    res = DBMigrationAuditor().audit_file(choice)
    st.metric("Risk Level", res.risk_level)
    st.json(res.model_dump())
