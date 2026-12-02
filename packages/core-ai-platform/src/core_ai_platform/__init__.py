"""Public API surface for the shared core-ai-platform library.

Every application in `apps/` imports its LLM client, security guards, PII scrubber,
telemetry setup, and schema validation helpers from this single package.
"""

from core_ai_platform.config import PlatformSettings
from core_ai_platform.llm.ollama_client import SecureOllamaClient
from core_ai_platform.security.injection_guard import PromptInjectionGuard, SecurityViolationError
from core_ai_platform.security.pii import PIIRedactor
from core_ai_platform.telemetry import configure_telemetry
from core_ai_platform.validation.contracts import SchemaValidationError, parse_strict_model

__all__ = [
    "PlatformSettings",
    "SecureOllamaClient",
    "PromptInjectionGuard",
    "SecurityViolationError",
    "PIIRedactor",
    "configure_telemetry",
    "SchemaValidationError",
    "parse_strict_model",
]
