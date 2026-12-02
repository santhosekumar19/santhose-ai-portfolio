import json
from pathlib import Path
import streamlit as st
from vendor_soc2_crew.crew import VendorSOC2Crew

st.set_page_config(page_title="Vendor SOC2 Risk Crew", layout="wide")
st.title("Project 4: Vendor Security & SOC2 Gap-Analysis Crew")

sub = json.loads((Path(__file__).parent / "data" / "vendor_submission.json").read_text(encoding="utf-8"))
q_text = st.text_area("Vendor Security Questionnaire", value=sub["questionnaire"], height=140)

if st.button("Run SOC2 Audit Crew", type="primary"):
    res = VendorSOC2Crew().evaluate(sub["vendor_name"], q_text, sub["required_controls"])
    st.metric("Risk Rating", res.risk_rating)
    st.write("Missing Controls:", res.missing_controls)
    st.info(res.ciso_memo)
