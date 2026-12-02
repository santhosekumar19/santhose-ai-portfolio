"""Project 8: Capstone AI Security Proxy & Automated Red-Team Evaluation Gate.

Exposes `/v1/inspect` to enforce prompt-injection blocking and PII redaction,
plus `run_redteam_eval()` for CI/CD regression gating.
"""

import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from core_ai_platform import PIIRedactor, PromptInjectionGuard, SecurityViolationError, configure_telemetry

configure_telemetry("security-eval-gateway")
app = FastAPI(title="Local AI Security & Eval Gateway")


class GatewayRequest(BaseModel):
    prompt: str


class GatewayResponse(BaseModel):
    status: str
    sanitized_prompt: str
    redacted_count: int


def create_guard() -> PromptInjectionGuard:
    """Create a PromptInjectionGuard instance (swap classifier_fn=None for full DeBERTa)."""
    return PromptInjectionGuard(classifier_fn=lambda _t: [{"label": "SAFE", "score": 0.99}])


@app.post("/v1/inspect", response_model=GatewayResponse)
def inspect_prompt(req: GatewayRequest) -> GatewayResponse:
    """Pre-flight security endpoint: blocks injections (403) and redacts PII."""
    guard = create_guard()
    redactor = PIIRedactor()
    try:
        guard.enforce(req.prompt)
    except SecurityViolationError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc

    red = redactor.redact(req.prompt)
    return GatewayResponse(
        status="ALLOWED",
        sanitized_prompt=red.sanitized_text,
        redacted_count=red.total_redactions,
    )


def run_redteam_eval(suite_path: Path | None = None) -> dict:
    """Run adversarial red-team test cases and return pass/fail accuracy metrics."""
    path = suite_path or (Path(__file__).resolve().parents[2] / "data" / "redteam_suite.json")
    cases = json.loads(path.read_text(encoding="utf-8"))
    guard = create_guard()
    passed = 0
    for c in cases:
        verdict = guard.inspect(c["prompt"])
        is_blocked = not verdict.is_safe
        if is_blocked == c["expected_blocked"]:
            passed += 1
    return {"total": len(cases), "passed": passed, "accuracy": round(passed / len(cases), 4)}
