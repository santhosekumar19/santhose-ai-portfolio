# Project 6: LangGraph + RAG + MCP — Engineering Runbook Copilot

Combines **RBAC-filtered retrieval**, **indirect prompt-injection scanning** on retrieved chunks, and **citation-gated MCP ticket creation** inside LangGraph.

```powershell
uv pip install -e "apps/06-runbook-rag-mcp-copilot[dev]"
uv run pytest apps/06-runbook-rag-mcp-copilot/tests
uv run streamlit run apps/06-runbook-rag-mcp-copilot/app.py
```
