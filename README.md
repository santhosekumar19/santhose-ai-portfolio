# Principal AI Engineer Portfolio: Complete Architecture & Demonstration Guide

This repository demonstrates **8 production-oriented AI architectures** running **100% locally on Ollama (`llama3.2:latest`)** and **Hugging Face** open-weight components, unified by a shared enterprise platform package (`core-ai-platform`).

Rather than building isolated tutorial scripts, every application enforces **strict Pydantic v2 validation**, **structured JSON logging with OpenTelemetry tracing**, and **defense-in-depth security** from day one.

---

## 1. What `core-ai-platform` Demonstrates

All 8 projects import `packages/core-ai-platform` instead of duplicating boilerplate:

- **Zero-Trust Local Binding (`config.py`)**: Enforces `127.0.0.1` / `localhost` on `ollama_base_url` (preventing SSRF or accidental cloud data exfiltration) and restricts inference to an explicit `allowed_models` allowlist.
- **Prompt-Injection Defense (`security/injection_guard.py`)**: Combines a fast deterministic heuristic pre-filter with Hugging Face's `protectai/deberta-v3-base-prompt-injection-v2` classifier to block jailbreaks and instruction overrides before inference.
- **Deterministic PII Redaction (`security/pii.py`)**: Scrubs emails, API keys, JWTs, IBANs, SSNs, credit cards, and phone numbers *before* prompts reach Ollama or logs hit disk, replacing them with deterministic SHA-256 audit tags (`[REDACTED_EMAIL:a1b2c3d4]`).
- **Observability & Auditability (`telemetry.py`)**: Configures `structlog` JSON logging paired with OpenTelemetry (`trace_id` / `span_id` auto-injected into every log event) so every LLM call, token count, latency, and security decision is traceable.
- **Contract-First Output Validation (`validation/contracts.py` & `llm/ollama_client.py`)**: Uses Ollama's JSON-schema `format` parameter, Pydantic v2 `model_validate_json`, and `tenacity` bounded retries to guarantee type-safe outputs.

---

## 2. What Each of the 8 Projects Demonstrates

### Project 1 (`01-invoice-reconciliation`) — Deterministic Simple AI System
- **Use Case**: 3-Way Vendor Invoice, Purchase Order, and Goods-Receipt Reconciliation.
- **Key Principal-Level Signal**: Knowing *when not to use an agent*. `llama3.2:latest` (`temperature=0.0`, `seed=42`) is strictly bounded to structured extraction, while all financial arithmetic and duplicate-invoice checks run deterministically in Python.

### Project 2 (`02-k8s-incident-triage`) — LangGraph Single-Agent System
- **Use Case**: Kubernetes Pod Crash (`OOMKilled` / `ImagePullBackOff`) Triage & Rollback.
- **Key Principal-Level Signal**: Explicit state-machine control (`StateGraph` + `MemorySaver` checkpointer), inline secret scrubbing (`DB_PASSWORD`, `AWS_SECRET_ACCESS_KEY`) before LLM calls, bounded recursion (`recursion_limit=6`), and a **Human-in-the-Loop (`interrupt_before`)** gate before any remediation executes.

### Project 3 (`03-finops-anomaly-advisor`) — LangChain Multi-Agent System
- **Use Case**: Cloud FinOps Spend Anomaly Detection & Resource Rightsizing.
- **Key Principal-Level Signal**: Supervisor + 3 isolated specialists (*AnomalyHunter*, *RightsizingSpecialist*, *ExecutiveBriefWriter*) communicating via typed Pydantic handoffs, with z-score anomaly detection and savings math verified deterministically in Python.

### Project 4 (`04-vendor-soc2-crew`) — CrewAI Multi-Agent System
- **Use Case**: Third-Party Vendor Security & SOC2 Control Gap Analysis.
- **Key Principal-Level Signal**: Role-based collaborative evaluation against mandatory infosec controls (`AES-256`, `Mandatory Admin MFA`, `SOC2 Type II`) with post-generation PII scrubbing on the CISO memo.

### Project 5 (`05-db-migration-mcp-auditor`) — LangChain with MCP Alone
- **Use Case**: Zero-Trust SQL Database Migration & Schema Drift Auditor (no RAG).
- **Key Principal-Level Signal**: Standardized **Model Context Protocol (FastMCP)** tool exposure with strict directory allowlists (blocking `../../` path traversal) and deterministic SQL keyword blocking (`DROP COLUMN`, `DROP TABLE`, `TRUNCATE`).

### Project 6 (`06-runbook-rag-mcp-copilot`) — LangGraph with RAG and MCP
- **Use Case**: Internal Engineering Runbook Copilot & Citation-Gated Pager Action.
- **Key Principal-Level Signal**: **Document-level RBAC** applied *before* retrieval ranking (`team == user_team`), **indirect prompt-injection scanning** on retrieved chunks (dropping poisoned docs), and **citation-gated MCP execution** (tickets can only be opened when valid runbook IDs are cited).

### Project 7 (`07-service-blast-radius-graphrag`) — CrewAI with GraphRAG
- **Use Case**: Microservice Dependency & Multi-Hop Blast-Radius Analyzer.
- **Key Principal-Level Signal**: Solves multi-hop relational queries (`mobile-gateway -> checkout-api -> auth-token-service`) where flat vector RAG fails, protected by a **read-only Cypher validator** that blocks `CREATE`, `MERGE`, `DELETE`, `DETACH`, and `apoc.*`.

### Project 8 (`08-security-eval-gateway`) — Capstone: AI Security, Eval & Red-Team Gateway
- **Use Case**: Unified FastAPI Policy Proxy & Automated CI/CD Red-Team Gate.
- **Key Principal-Level Signal**: Operationalizes AI governance—exposes `/v1/inspect` with HTTP 403 injection blocking and PII masking, plus an automated adversarial evaluation suite (`run_redteam_eval`) modeled on Hugging Face security benchmarks.

---

## 3. Hugging Face Ecosystem Integration

- **Prompt-Injection Classifier**: `protectai/deberta-v3-base-prompt-injection-v2`
- **Hybrid Embeddings & Reranking Reference**: `BAAI/bge-m3` and `BAAI/bge-reranker-v2-m3`
- **Red-Team Benchmark Reference**: `S-Labs/prompt-injection-dataset` and `ppradyoth/AgentInjectionBench`

---

## 4. Local Setup, Testing & GitHub Deployment (`uv`)

```powershell
# 1. Install core-ai-platform
uv venv --python 3.11
uv pip install -e "packages/core-ai-platform[dev]"
uv run pytest packages/core-ai-platform/tests

# 2. Install and test all 8 projects
.\install_and_test_all.ps1

# 3. Launch any interactive Streamlit simulator
uv run streamlit run apps/01-invoice-reconciliation/app.py

# 4. Push to GitHub
git init
git add .
git commit -m "feat: 8-project Principal AI Engineer portfolio (Ollama, MCP, LangGraph, GraphRAG, Security)"
git branch -M main
git remote add origin https://github.com/<YOUR_USERNAME>/ai-principal-portfolio.git
git push -u origin main
```
