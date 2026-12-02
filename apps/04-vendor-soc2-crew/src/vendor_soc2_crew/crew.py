"""Project 4: CrewAI-Style Role-Based Vendor Security & SOC2 Gap-Analysis Crew.

Demonstrates:
- Role-based security auditing against mandatory enterprise controls.
- Pre-inference and post-inference PII scrubbing so vendor contact details never leak.
- Strict Pydantic output contract (`ControlAssessment`).
"""

from typing import Literal
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import PIIRedactor, SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)


class ControlAssessment(BaseModel):
    """Validated SOC2 risk verdict returned by the auditing crew."""

    vendor_name: str
    missing_controls: list[str] = Field(default_factory=list)
    risk_rating: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    ciso_memo: str


class VendorSOC2Crew:
    """Evaluates vendor security questionnaires with input/output PII guardrails."""

    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry("vendor-soc2-crew")
        self.client = client or SecureOllamaClient()
        self.redactor = PIIRedactor()

    def evaluate(self, vendor_name: str, questionnaire: str, required_controls: list[str]) -> ControlAssessment:
        """Scrub PII, evaluate missing controls via Ollama, and sanitize the final CISO memo."""
        clean_q = self.redactor.redact(questionnaire).sanitized_text
        prompt = (
            f"Vendor: {vendor_name}\n"
            f"Required Controls: {required_controls}\n"
            f"Vendor Answers: {clean_q}\n"
            "Return missing_controls, risk_rating (LOW/MEDIUM/HIGH/CRITICAL), and a concise ciso_memo."
        )
        assessment = self.client.generate_structured(
            prompt=prompt,
            response_schema=ControlAssessment,
            system_prompt="You are a CISO SOC2 Auditor Crew. Flag every missing mandatory control.",
            model="llama3.2:latest",
            temperature=0.0,
        )
        # Defense-in-depth: scrub any PII the LLM might have echoed into the memo
        assessment.ciso_memo = self.redactor.redact(assessment.ciso_memo).sanitized_text
        logger.info("soc2_crew_completed", vendor=vendor_name, risk=assessment.risk_rating)
        return assessment
