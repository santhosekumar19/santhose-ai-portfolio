import streamlit as st
from blast_radius.graph_rag import BlastRadiusAnalyzer

st.set_page_config(page_title="GraphRAG Blast-Radius", layout="wide")
st.title("Project 7: CrewAI + GraphRAG Microservice Blast-Radius Analyzer")

analyzer = BlastRadiusAnalyzer()
svc = st.selectbox("Select Failing Service", list(analyzer.graph.nodes))

if st.button("Compute Multi-Hop Blast Radius", type="primary"):
    res = analyzer.analyze(svc)
    st.json(res.model_dump())
