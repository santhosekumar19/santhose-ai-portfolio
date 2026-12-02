# Principal AI Engineer Portfolio: 8 Production-Grade Local AI Systems

> **100% Local & Privacy-First** · Powered by **Ollama (`llama3.2:latest`)**, **Hugging Face**, **LangGraph**, **LangChain**, **CrewAI-Style Multi-Agent**, **Model Context Protocol (MCP)**, **GraphRAG**, and **FastAPI** — unified by a shared security, validation, and observability backbone (`core-ai-platform`).

---

## System Architecture

Every project routes through **`api.py`** (or runs standalone via Streamlit) and enforces the **`core-ai-platform`** defense-in-depth pipeline before any prompt reaches local Ollama.

```mermaid
flowchart TB
    Client["External Client / Swagger UI / Streamlit"] --> Gateway["Unified FastAPI Gateway (api.py)"]

    subgraph Core["Shared Platform Backbone (core-ai-platform)"]
        Guard["PromptInjectionGuard (Heuristics + DeBERTa v3)"]
        PII["PIIRedactor (SHA-256 Masked Tokens)"]
        Ollama["SecureOllamaClient (127.0.0.1:11434 Only)"]
        Val["Pydantic v2 Contracts + Tenacity Retries"]
        Obs["structlog JSON + OpenTelemetry Tracing"]
        Guard --> PII --> Ollama --> Val --> Obs
    end

    Gateway --> Core
    Core --> P1["01: Deterministic Invoice Reconciliation"]
    Core --> P2["02: LangGraph K8s Triage (HITL)"]
    Core --> P3["03: LangChain FinOps Multi-Agent"]
    Core --> P4["04: SOC2 Vendor Risk Crew"]
    Core --> P5["05: Zero-Trust MCP DB Auditor"]
    Core --> P6["06: RBAC RAG + MCP Runbook Copilot"]
    Core --> P7["07: GraphRAG Blast-Radius Analyzer"]
    Core --> P8["08: Security & Red-Team Eval Gate"]
```

---

## Portfolio Matrix: All 8 Projects at a Glance

| # | Project Folder | Architecture Pattern | Enterprise Use Case | Security, Validation & Logging Controls |
| :- | :--- | :--- | :--- | :--- |
| **1** | `apps/01-invoice-reconciliation` | Deterministic Simple AI | 3-Way Vendor Invoice, PO & Goods-Receipt Matching | `temperature=0`, `seed=42`, Python-only arithmetic, IBAN/email redaction |
| **2** | `apps/02-k8s-incident-triage` | LangGraph Single Agent | Kubernetes Pod Crash (`OOMKilled`) Triage & Rollback | Pod secret scrubbing, `recursion_limit=6`, HITL `interrupt_before` gate |
| **3** | `apps/03-finops-anomaly-advisor` | LangChain Multi-Agent | Cloud FinOps Spend Anomaly & Rightsizing Advisor | Isolated specialist runnables, Pydantic handoffs, exact z-score & savings math |
| **4** | `apps/04-vendor-soc2-crew` | CrewAI-Style Multi-Agent | Third-Party Vendor Security & SOC2 Gap Analysis | Mandatory control verification, pre/post PII scrubbing on CISO memo |
| **5** | `apps/05-db-migration-mcp-auditor` | LangChain + MCP Alone | Zero-Trust SQL Migration & Schema Drift Auditor | Allowlisted FastMCP file reader (anti-traversal), destructive DDL blocking |
| **6** | `apps/06-runbook-rag-mcp-copilot` | LangGraph + RAG + MCP | Engineering Runbook Copilot & Pager Action | Document-level RBAC filter, indirect-injection scan, citation-gated MCP |
| **7** | `apps/07-service-blast-radius-graphrag` | CrewAI + GraphRAG | Microservice Multi-Hop Blast-Radius Analyzer | Read-only Cypher validator (blocks `CREATE`/`DELETE`/`apoc.*`), NetworkX BFS |
| **8** | `apps/08-security-eval-gateway` | Capstone Security & Eval | AI Policy Proxy & Automated Red-Team CI/CD Gate | HTTP 403 injection blocking, PII count telemetry, automated adversarial suite |

---

## Detailed Project Specifications & Use Cases

### 1. Deterministic 3-Way Invoice & PO Reconciliation (`apps/01-invoice-reconciliation`)
- **Problem**: Finance teams manually compare messy vendor invoices against Purchase Orders and warehouse Goods Receipts to catch overbilling and duplicate invoices.
- **Architecture**: Non-agentic extraction pipeline. `llama3.2:latest` extracts structured `ExtractedInvoice` JSON; Python deterministically computes totals, unit-price variances, quantity mismatches, and duplicate IDs.
- **Specification**:
  - **Inputs**: Raw invoice text + `PurchaseOrder` + `GoodsReceipt` + `existing_invoice_ids`
  - **Outputs**: `ReconciliationVerdict` (`MATCH`, `PRICE_VARIANCE`, `QTY_MISMATCH`, `DUPLICATE`, `PO_MISMATCH`)
  - **Run UI**: `uv run streamlit run apps/01-invoice-reconciliation/app.py`

### 2. LangGraph Kubernetes Incident Triage (`apps/02-k8s-incident-triage`)
- **Problem**: On-call SREs spend critical minutes correlating pod crash logs and deployments while risking accidental production mutations.
- **Architecture**: Stateful `StateGraph` (`parse_and_scrub -> diagnose_incident -> execute_remediation`) backed by `MemorySaver` checkpointing and `interrupt_before=["execute_remediation"]`.
- **Specification**:
  - **Security**: `scrub_k8s_secrets()` strips `DB_PASSWORD`, `AWS_SECRET_ACCESS_KEY`, and tokens before LLM inference.
  - **Outputs**: `TriageDiagnosis` (`root_cause`, `severity`, `recommended_command`, `requires_rollback`) paused until operator approval.
  - **Run UI**: `uv run streamlit run apps/02-k8s-incident-triage/app.py`

### 3. LangChain Multi-Agent Cloud FinOps Advisor (`apps/03-finops-anomaly-advisor`)
- **Problem**: Cloud spend spikes silently due to idle GPUs and oversized VMs.
- **Architecture**: Supervisor orchestrating three isolated stages (`anomaly_hunter`, `rightsizing_specialist`, `executive_writer`) via LangChain `RunnableLambda` with typed Pydantic handoffs.
- **Specification**:
  - **Validation**: Python z-score anomaly detection and exact SKU-delta savings overwrite any LLM-generated numbers.
  - **Outputs**: `ExecutiveFinOpsBrief` (`headline`, `estimated_monthly_savings_usd`, `priority_actions`).
  - **Run UI**: `uv run streamlit run apps/03-finops-anomaly-advisor/app.py`

### 4. Vendor Security & SOC2 Gap-Analysis Crew (`apps/04-vendor-soc2-crew`)
- **Problem**: Security teams must audit vendor questionnaires against mandatory controls (`AES-256`, `Mandatory Admin MFA`, `SOC2 Type II`) without leaking contact PII.
- **Architecture**: Role-based evaluation pipeline with input and output PII redaction passes.
- **Specification**:
  - **Outputs**: `ControlAssessment` (`vendor_name`, `missing_controls`, `risk_rating`, `ciso_memo`).
  - **Run UI**: `uv run streamlit run apps/04-vendor-soc2-crew/app.py`

### 5. Zero-Trust MCP Database Migration Auditor (`apps/05-db-migration-mcp-auditor`)
- **Problem**: Unreviewed SQL migrations (`DROP COLUMN`, table locks) cause production outages.
- **Architecture**: Pure tool-driven **Model Context Protocol (FastMCP / MCPServer)** with zero RAG.
- **Specification**:
  - **Security**: `safe_read_migration()` canonicalizes paths inside `data/migrations/` (blocking `../` traversal), and deterministic DDL checks force `BLOCKED` on destructive SQL.
  - **Outputs**: `MigrationAuditReport` (`SAFE`, `WARNING`, `BLOCKED`).
  - **Run UI**: `uv run streamlit run apps/05-db-migration-mcp-auditor/app.py`

### 6. LangGraph + RBAC RAG + MCP Runbook Copilot (`apps/06-runbook-rag-mcp-copilot`)
- **Problem**: Standard RAG leaks cross-team secrets and is vulnerable to indirect prompt injection hidden inside internal docs.
- **Architecture**: Three-gate retrieval pipeline: **RBAC scope filter** (`team == user_team`) -> **indirect injection scan** on retrieved chunks -> **citation-gated MCP ticket creation**.
- **Specification**:
  - **Outputs**: `CopilotAnswer` (`answer`, `cited_runbook_ids`, `mcp_ticket_created`).
  - **Run UI**: `uv run streamlit run apps/06-runbook-rag-mcp-copilot/app.py`

### 7. GraphRAG Microservice Blast-Radius Analyzer (`apps/07-service-blast-radius-graphrag`)
- **Problem**: Flat vector search cannot answer multi-hop dependency questions (*"If `auth-token-service` fails, which downstream APIs and teams break?"*).
- **Architecture**: Property-graph traversal (`NetworkX` + read-only Cypher validator) paired with Ollama synthesis.
- **Specification**:
  - **Security**: `validate_readonly_cypher()` rejects `CREATE`, `MERGE`, `DELETE`, `DETACH`, `SET`, `DROP`, and `APOC.*`.
  - **Outputs**: `BlastRadiusReport` (`root_service`, `impacted_nodes`, `impacted_teams`, `mitigation_summary`).
  - **Run UI**: `uv run streamlit run apps/07-service-blast-radius-graphrag/app.py`

### 8. Capstone: AI Security, Eval & Red-Team Gateway (`apps/08-security-eval-gateway`)
- **Problem**: Proving quantitatively that AI endpoints resist prompt injection and PII leakage before deployment.
- **Architecture**: FastAPI security proxy (`/v1/inspect`) + automated adversarial regression harness (`run_redteam_eval`) modeled on Hugging Face security benchmarks.
- **Run UI**: `uv run streamlit run apps/08-security-eval-gateway/app.py`

---

## Unified FastAPI Gateway (`api.py`)

Start the single outer REST API exposing all 8 systems with interactive Swagger docs at **`http://127.0.0.1:8000/docs`**:

```powershell
uv run uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```

| Method | Endpoint | Project |
| :--- | :--- | :--- |
| `GET` | `/health` | Gateway Liveness Probe |
| `GET` | `/v1/projects` | Endpoint Discovery |
| `POST` | `/v1/projects/01-invoice/reconcile` | Project 1: 3-Way Invoice Reconciliation |
| `POST` | `/v1/projects/02-k8s/triage` | Project 2: K8s Incident Triage (HITL) |
| `POST` | `/v1/projects/03-finops/analyze` | Project 3: FinOps Anomaly & Rightsizing |
| `POST` | `/v1/projects/04-soc2/evaluate` | Project 4: Vendor SOC2 Risk Crew |
| `POST` | `/v1/projects/05-mcp-db/audit` | Project 5: MCP DB Migration Auditor |
| `POST` | `/v1/projects/06-rag-mcp/ask` | Project 6: RBAC RAG + MCP Copilot |
| `POST` | `/v1/projects/07-graphrag/blast-radius` | Project 7: GraphRAG Blast-Radius |
| `POST` | `/v1/projects/08-security/inspect` | Project 8: Security Pre-Flight Proxy |
| `GET` | `/v1/projects/08-security/redteam-eval` | Project 8: Automated Red-Team Gate |

---

## Hugging Face References

- **Prompt-Injection Classifier**: `protectai/deberta-v3-base-prompt-injection-v2`
- **Embeddings & Reranking Reference**: `BAAI/bge-m3` and `BAAI/bge-reranker-v2-m3`
- **Adversarial Eval Benchmarks**: `S-Labs/prompt-injection-dataset` and `ppradyoth/AgentInjectionBench`

---

## Quick Start (`uv` + Local Ollama)

```powershell
# 1. Ensure Ollama is running with llama3.2:latest
ollama list

# 2. Install & test core-ai-platform + all 8 projects + FastAPI gateway
.\install_and_test_all.ps1

# 3. Launch the unified FastAPI server
uv run uvicorn api:app --host 127.0.0.1 --port 8000 --reload
```
