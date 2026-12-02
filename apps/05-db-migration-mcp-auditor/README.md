# Project 5: LangChain + MCP Alone — Zero-Trust DB Migration Auditor

Pure tool-driven **Model Context Protocol (MCP)** auditing (zero RAG) with strict path-traversal protection and read-only SQL validation.

```powershell
uv pip install -e "apps/05-db-migration-mcp-auditor[dev]"
uv run pytest apps/05-db-migration-mcp-auditor/tests
uv run streamlit run apps/05-db-migration-mcp-auditor/app.py
```
