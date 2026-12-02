# Project 7: CrewAI + GraphRAG — Microservice Blast-Radius Analyzer

Solves multi-hop dependency traversal (`Service -> CALLS -> API -> OWNED_BY -> Team`) with a **read-only Cypher AST/keyword validator** that blocks any mutating or `apoc.*` graph queries.

```powershell
uv pip install -e "apps/07-service-blast-radius-graphrag[dev]"
uv run pytest apps/07-service-blast-radius-graphrag/tests
uv run streamlit run apps/07-service-blast-radius-graphrag/app.py
```
