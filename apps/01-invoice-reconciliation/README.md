# Project 1: Deterministic 3-Way Invoice & PO Reconciliation

A production-grade, **non-agentic** AI system running locally on **Ollama (`llama3.2:latest`)** and `core-ai-platform`.

## Why Deterministic AI (and Not an Agent)?
In financial reconciliation, autonomous loops add latency and non-determinism without value. Here:
1. **LLM Role (Bounded)**: `llama3.2:latest` with `temperature=0.0` and `seed=42` strictly extracts unstructured invoice text into a validated **Pydantic v2** schema.
2. **Python Role (Exact)**: All 3-way math (Invoice vs. Purchase Order vs. Goods Receipt) and duplicate checks execute deterministically in Python—never in the LLM.
3. **Security & Observability**: Every input passes through `PromptInjectionGuard` and `PIIRedactor` (masking IBANs, emails, and keys) with full `structlog` + OpenTelemetry tracing.

## Run Locally (Windows PowerShell)

```powershell
# From F:\santhose-ai-portfolio
uv pip install -e "apps/01-invoice-reconciliation[dev]"

# Run unit tests
uv run pytest apps/01-invoice-reconciliation/tests

# Launch interactive simulator UI
uv run streamlit run apps/01-invoice-reconciliation/app.py
```
