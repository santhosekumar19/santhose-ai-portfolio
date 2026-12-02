from typing import Literal
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import PIIRedactor, SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)


class ControlAssessment(BaseModel):
    vendor_name: str
    missing_controls: list[str] = Field(default_factory=list)
    risk_rating: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    ciso_memo: str


class VendorSOC2Crew:
    """3-stage role-based crew with guardrail validation and PII scrubbing."""

    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry("vendor-soc2-crew")
        self.client = client or SecureOllamaClient()
        self.redactor = PIIRedactor()

    def evaluate(self, vendor_name: str, questionnaire: str, required_controls: list[str]) -> ControlAssessment:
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
        # Guardrail: scrub any accidental PII in generated memo
        assessment.ciso_memo = self.redactor.redact(assessment.ciso_memo).sanitized_text
        logger.info("soc2_crew_completed", vendor=vendor_name, risk=assessment.risk_rating)
        return assessment
