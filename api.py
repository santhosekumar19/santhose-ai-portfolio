"""Unified Outer-Folder FastAPI Gateway exposing all 8 Principal AI Portfolio Projects.

Run locally with:
    uv run uvicorn api:app --host 127.0.0.1 --port 8000 --reload

Interactive Swagger UI is automatically available at:
    http://127.0.0.1:8000/docs

Why this exists:
- Allows any external/outer application (React UI, Postman, CI pipeline, or microservice)
  to invoke all 8 AI systems over a single, documented, security-guarded REST API.
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from core_ai_platform import SecurityViolationError, configure_telemetry
from invoice_reconciliation.engine import ReconciliationEngine
from invoice_reconciliation.models import GoodsReceipt, PurchaseOrder, ReconciliationVerdict
from k8s_triage.graph import build_triage_graph
from finops_advisor.supervisor import ExecutiveFinOpsBrief, FinOpsMultiAgentSupervisor
from vendor_soc2_crew.crew import ControlAssessment, VendorSOC2Crew
from db_mcp_auditor.auditor import DBMigrationAuditor, MigrationAuditReport
from runbook_copilot.pipeline import CopilotAnswer, RunbookRAGCopilot
from blast_radius.graph_rag import BlastRadiusAnalyzer, BlastRadiusReport, CypherSecurityError
from eval_gateway.gateway import GatewayRequest, GatewayResponse, inspect_prompt, run_redteam_eval

# Initialize unified OpenTelemetry + structlog tracing for the outer API gateway
configure_telemetry("portfolio-unified-fastapi")

app = FastAPI(
    title="Principal AI Engineer Portfolio — Unified Gateway",
    version="1.0.0",
    description="Exposes all 8 local Ollama + Hugging Face + MCP + GraphRAG projects over REST.",
)

# Allow local frontends (e.g. React/Next.js on localhost:3000) to integrate cleanly
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Request Schemas ---
class InvoiceReconcileRequest(BaseModel):
    raw_invoice_text: str
    purchase_order: PurchaseOrder
    goods_receipt: GoodsReceipt
    existing_invoice_ids: list[str] = Field(default_factory=list)


class K8sTriageRequest(BaseModel):
    alert_id: str
    pod: str
    namespace: str
    logs: str
    approved: bool = False


class FinOpsRequest(BaseModel):
    daily_spend_usd: list[float]
    resources: list[dict]


class SOC2Request(BaseModel):
    vendor_name: str
    questionnaire: str
    required_controls: list[str]


class MigrationAuditRequest(BaseModel):
    filename: str


class RunbookAskRequest(BaseModel):
    query: str
    user_team: str = "payments"
    open_ticket: bool = False


class BlastRadiusRequest(BaseModel):
    failing_service: str


# --- Health & Discovery Endpoints ---
@app.get("/health")
def health() -> dict[str, str]:
    """Liveness probe for outer orchestrators and Docker/K8s healthchecks."""
    return {"status": "ok", "runtime": "local-ollama"}


@app.get("/v1/projects")
def list_projects() -> dict[str, list[str]]:
    """Advertise all 8 integrated AI systems available on this gateway."""
    return {
        "projects": [
            "/v1/projects/01-invoice/reconcile",
            "/v1/projects/02-k8s/triage",
            "/v1/projects/03-finops/analyze",
            "/v1/projects/04-soc2/evaluate",
            "/v1/projects/05-mcp-db/audit",
            "/v1/projects/06-rag-mcp/ask",
            "/v1/projects/07-graphrag/blast-radius",
            "/v1/projects/08-security/inspect",
            "/v1/projects/08-security/redteam-eval",
        ]
    }


# --- Project 1: Deterministic 3-Way Invoice Reconciliation ---
@app.post("/v1/projects/01-invoice/reconcile", response_model=ReconciliationVerdict)
def api_reconcile_invoice(req: InvoiceReconcileRequest) -> ReconciliationVerdict:
    try:
        return ReconciliationEngine().reconcile(
            raw_invoice_text=req.raw_invoice_text,
            purchase_order=req.purchase_order,
            goods_receipt=req.goods_receipt,
            existing_invoice_ids=set(req.existing_invoice_ids),
        )
    except SecurityViolationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


# --- Project 2: LangGraph K8s Incident Triage (HITL) ---
@app.post("/v1/projects/02-k8s/triage")
def api_k8s_triage(req: K8sTriageRequest) -> dict:
    graph = build_triage_graph()
    cfg = {"configurable": {"thread_id": req.alert_id}, "recursion_limit": 6}
    state = {
        "alert_id": req.alert_id,
        "pod": req.pod,
        "namespace": req.namespace,
        "raw_logs": req.logs,
        "sanitized_logs": "",
        "diagnosis": None,
        "approved": req.approved,
        "execution_status": "PENDING_APPROVAL",
    }
    graph.invoke(state, config=cfg)
    if req.approved:
        graph.update_state(cfg, {"approved": True})
        return graph.invoke(None, config=cfg)
    return graph.get_state(cfg).values


# --- Project 3: LangChain Multi-Agent FinOps Advisor ---
@app.post("/v1/projects/03-finops/analyze", response_model=ExecutiveFinOpsBrief)
def api_finops_analyze(req: FinOpsRequest) -> ExecutiveFinOpsBrief:
    return FinOpsMultiAgentSupervisor().run(req.model_dump())


# --- Project 4: Vendor SOC2 Risk Crew ---
@app.post("/v1/projects/04-soc2/evaluate", response_model=ControlAssessment)
def api_soc2_evaluate(req: SOC2Request) -> ControlAssessment:
    return VendorSOC2Crew().evaluate(req.vendor_name, req.questionnaire, req.required_controls)


# --- Project 5: Zero-Trust MCP DB Migration Auditor ---
@app.post("/v1/projects/05-mcp-db/audit", response_model=MigrationAuditReport)
def api_mcp_db_audit(req: MigrationAuditRequest) -> MigrationAuditReport:
    try:
        return DBMigrationAuditor().audit_file(req.filename)
    except PermissionError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


# --- Project 6: RBAC RAG + MCP Runbook Copilot ---
@app.post("/v1/projects/06-rag-mcp/ask", response_model=CopilotAnswer)
def api_rag_mcp_ask(req: RunbookAskRequest) -> CopilotAnswer:
    return RunbookRAGCopilot().ask(req.query, user_team=req.user_team, open_ticket=req.open_ticket)


# --- Project 7: GraphRAG Microservice Blast-Radius Analyzer ---
@app.post("/v1/projects/07-graphrag/blast-radius", response_model=BlastRadiusReport)
def api_graphrag_blast_radius(req: BlastRadiusRequest) -> BlastRadiusReport:
    try:
        return BlastRadiusAnalyzer().analyze(req.failing_service)
    except CypherSecurityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc


# --- Project 8: Security Inspection & Red-Team Eval Gate ---
@app.post("/v1/projects/08-security/inspect", response_model=GatewayResponse)
def api_security_inspect(req: GatewayRequest) -> GatewayResponse:
    return inspect_prompt(req)


@app.get("/v1/projects/08-security/redteam-eval")
def api_redteam_eval() -> dict:
    return run_redteam_eval()
