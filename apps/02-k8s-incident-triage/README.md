# Project 2: LangGraph Single-Agent Kubernetes Incident Triage

Stateful **LangGraph** `StateGraph` (`parse_alert -> inspect_logs -> propose_fix -> hitl_gate -> execute_action`) backed by `llama3.2:latest`, secret-scrubbing log filters, and a Human-in-the-Loop (HITL) `interrupt_before` gate.

```powershell
uv pip install -e "apps/02-k8s-incident-triage[dev]"
uv run pytest apps/02-k8s-incident-triage/tests
uv run streamlit run apps/02-k8s-incident-triage/app.py
```
