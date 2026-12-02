import json
from pathlib import Path
import streamlit as st
from finops_advisor.supervisor import FinOpsMultiAgentSupervisor

st.set_page_config(page_title="LangChain FinOps Multi-Agent", layout="wide")
st.title("Project 3: LangChain Multi-Agent Cloud FinOps Advisor")

data = json.loads((Path(__file__).parent / "data" / "billing_export.json").read_text(encoding="utf-8"))
st.json(data)

if st.button("Run FinOps Multi-Agent Analysis", type="primary"):
    brief = FinOpsMultiAgentSupervisor().run(data)
    st.metric("Verified Monthly Savings", f"${brief.estimated_monthly_savings_usd:,.2f}")
    st.subheader(brief.headline)
    for action in brief.priority_actions:
        st.write(f"- {action}")
