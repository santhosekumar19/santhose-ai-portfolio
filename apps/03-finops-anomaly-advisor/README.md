# Project 3: LangChain Multi-Agent Cloud FinOps Advisor

A **Supervisor + 3-Specialist** LangChain pipeline (*AnomalyHunter*, *RightsizingAdvisor*, *FinOpsBriefWriter*) with deterministic z-score math and Pydantic handoff contracts.

```powershell
uv pip install -e "apps/03-finops-anomaly-advisor[dev]"
uv run pytest apps/03-finops-anomaly-advisor/tests
uv run streamlit run apps/03-finops-anomaly-advisor/app.py
```
