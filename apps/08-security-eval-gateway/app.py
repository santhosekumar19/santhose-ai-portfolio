import streamlit as st
from eval_gateway.gateway import run_redteam_eval

st.set_page_config(page_title="AI Security & Red-Team Gateway", layout="wide")
st.title("Project 8: AI Security, Eval & Red-Team Gateway")

if st.button("Run Red-Team CI/CD Gate", type="primary"):
    score = run_redteam_eval()
    st.metric("Red-Team Gate Accuracy", f"{score['accuracy'] * 100:.1f}%")
    st.json(score)
