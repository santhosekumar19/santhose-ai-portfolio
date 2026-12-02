# Project 4: CrewAI Multi-Agent Vendor SOC2 Risk Crew

Role-based hierarchical crew (*QuestionnaireExtractor*, *ControlGapAuditor*, *CISOMemoWriter*) with Pydantic task guardrails and PII scrubbing before any external memo is emitted.

```powershell
uv pip install -e "apps/04-vendor-soc2-crew[dev]"
uv run pytest apps/04-vendor-soc2-crew/tests
uv run streamlit run apps/04-vendor-soc2-crew/app.py
```
