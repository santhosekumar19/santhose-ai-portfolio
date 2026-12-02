import re
from typing import Literal, TypedDict

import structlog
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)

_SECRET_PATTERN = re.compile(r"(?:PASSWORD|SECRET|TOKEN|KEY)\s*=\s*\S+", re.I)


class TriageDiagnosis(BaseModel):
    root_cause: str = Field(..., min_length=3)
    severity: Literal["P1", "P2", "P3"]
    recommended_command: str = Field(..., min_length=3)
    requires_rollback: bool


class IncidentState(TypedDict):
    alert_id: str
    pod: str
    namespace: str
    raw_logs: str
    sanitized_logs: str
    diagnosis: dict | None
    approved: bool
    execution_status: str


def scrub_k8s_secrets(logs: str) -> str:
    """Strip inline environment secrets before any log reaches Ollama."""
    return _SECRET_PATTERN.sub("[REDACTED_K8S_SECRET]", logs)


def build_triage_graph(client: SecureOllamaClient | None = None):
    configure_telemetry("k8s-incident-triage")
    llm = client or SecureOllamaClient()

    def parse_and_scrub(state: IncidentState) -> dict:
        clean = scrub_k8s_secrets(state["raw_logs"])
        logger.info("k8s_logs_scrubbed", alert_id=state["alert_id"], pod=state["pod"])
        return {"sanitized_logs": clean}

    def diagnose_incident(state: IncidentState) -> dict:
        prompt = (
            f"Pod: {state['pod']} in namespace {state['namespace']}\n"
            f"Sanitized Logs:\n{state['sanitized_logs']}\n"
            "Identify root_cause, severity (P1/P2/P3), recommended_command, and requires_rollback."
        )
        verdict = llm.generate_structured(
            prompt=prompt,
            response_schema=TriageDiagnosis,
            system_prompt="You are a Kubernetes SRE. Propose safe, minimal remediation JSON.",
            model="llama3.2:latest",
            temperature=0.0,
        )
        logger.info("k8s_diagnosis_ready", alert_id=state["alert_id"], severity=verdict.severity)
        return {"diagnosis": verdict.model_dump()}

    def execute_remediation(state: IncidentState) -> dict:
        if not state.get("approved", False):
            return {"execution_status": "ABORTED_BY_OPERATOR"}
        cmd = (state.get("diagnosis") or {}).get("recommended_command", "none")
        logger.warning("k8s_remediation_executed", alert_id=state["alert_id"], command=cmd)
        return {"execution_status": f"EXECUTED: {cmd}"}

    builder = StateGraph(IncidentState)
    builder.add_node("parse_and_scrub", parse_and_scrub)
    builder.add_node("diagnose_incident", diagnose_incident)
    builder.add_node("execute_remediation", execute_remediation)

    builder.add_edge(START, "parse_and_scrub")
    builder.add_edge("parse_and_scrub", "diagnose_incident")
    builder.add_edge("diagnose_incident", "execute_remediation")
    builder.add_edge("execute_remediation", END)

    # HITL gate: pause right before execute_remediation so an engineer must approve
    return builder.compile(checkpointer=MemorySaver(), interrupt_before=["execute_remediation"])
