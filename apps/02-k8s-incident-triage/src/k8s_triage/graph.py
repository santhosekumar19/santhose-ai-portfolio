"""Project 2: LangGraph Single-Agent Kubernetes Incident Triage & Rollback.

Demonstrates:
- Explicit stateful workflow (`StateGraph`) with a persistent checkpointer (`MemorySaver`).
- Secret scrubbing (`scrub_k8s_secrets`) so pod env vars never leak into Ollama prompts.
- Human-in-the-Loop (HITL) `interrupt_before` gate before any cluster-mutating command runs.
"""

import re
from typing import Literal, TypedDict

import structlog
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)

# Matches common secret patterns in Kubernetes container logs
_SECRET_PATTERN = re.compile(r"(?:PASSWORD|SECRET|TOKEN|KEY)\s*=\s*\S+", re.I)


class TriageDiagnosis(BaseModel):
    """Validated diagnostic output produced by llama3.2:latest."""

    root_cause: str = Field(..., min_length=3)
    severity: Literal["P1", "P2", "P3"]
    recommended_command: str = Field(..., min_length=3)
    requires_rollback: bool


class IncidentState(TypedDict):
    """Typed state dictionary passed across LangGraph nodes."""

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
    """Compile the LangGraph incident triage state machine with HITL interruption."""
    configure_telemetry("k8s-incident-triage")
    llm = client or SecureOllamaClient()

    def parse_and_scrub(state: IncidentState) -> dict:
        # Step 1: Sanitize raw pod logs before LLM analysis
        clean = scrub_k8s_secrets(state["raw_logs"])
        logger.info("k8s_logs_scrubbed", alert_id=state["alert_id"], pod=state["pod"])
        return {"sanitized_logs": clean}

    def diagnose_incident(state: IncidentState) -> dict:
        # Step 2: Ask local Ollama for structured root-cause classification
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
        # Step 3: Only execute if an operator explicitly flipped `approved=True`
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

    # Pause execution right before `execute_remediation` so a human must approve
    return builder.compile(checkpointer=MemorySaver(), interrupt_before=["execute_remediation"])
