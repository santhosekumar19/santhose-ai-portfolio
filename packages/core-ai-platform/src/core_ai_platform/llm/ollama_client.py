"""Hardened Ollama wrapper combining security guards, PII scrubbing, OTel tracing, and Pydantic retries."""

import time
from typing import TypeVar

import ollama
import structlog
from opentelemetry import trace
from pydantic import BaseModel
from tenacity import retry, retry_if_exception_type, stop_after_attempt, wait_exponential

from core_ai_platform.config import PlatformSettings
from core_ai_platform.security.injection_guard import PromptInjectionGuard
from core_ai_platform.security.pii import PIIRedactor
from core_ai_platform.validation.contracts import SchemaValidationError, parse_strict_model

T = TypeVar("T", bound=BaseModel)
logger = structlog.get_logger(__name__)


class SecureOllamaClient:
    """Production wrapper around local Ollama with mandatory validation, logging, and security."""

    def __init__(
        self,
        settings: PlatformSettings | None = None,
        pii_redactor: PIIRedactor | None = None,
        injection_guard: PromptInjectionGuard | None = None,
    ) -> None:
        self.settings = settings or PlatformSettings()
        self.client = ollama.Client(
            host=self.settings.ollama_base_url,
            timeout=self.settings.request_timeout_sec,
        )
        self.pii_redactor = pii_redactor or PIIRedactor()
        self.injection_guard = injection_guard or PromptInjectionGuard(
            model_id=self.settings.injection_model_id,
            threshold=self.settings.injection_threshold,
        )
        self.tracer = trace.get_tracer(self.settings.service_name)

    def generate_structured(
        self,
        prompt: str,
        response_schema: type[T],
        system_prompt: str = "You are a precise enterprise AI system. Return valid JSON only.",
        model: str | None = None,
        temperature: float = 0.0,
        seed: int = 42,
    ) -> T:
        """Execute a guarded, traced, and schema-validated inference call against local Ollama."""
        target_model = model or self.settings.default_model
        # Enforce model allowlist so untrusted callers cannot invoke unapproved weights
        if target_model not in self.settings.allowed_models:
            raise ValueError(f"Model '{target_model}' is not in allowed_models: {self.settings.allowed_models}")

        with self.tracer.start_as_current_span("ollama.generate_structured") as span:
            span.set_attribute("llm.model", target_model)
            span.set_attribute("llm.schema", response_schema.__name__)

            # Step 1: Block prompt injection before any LLM compute is spent
            if self.settings.enable_injection_guard:
                verdict = self.injection_guard.enforce(prompt)
                span.set_attribute("security.injection_score", verdict.score)

            # Step 2: Scrub PII deterministically before prompt reaches the model or logs
            clean_prompt = prompt
            if self.settings.enable_pii_redaction:
                redaction = self.pii_redactor.redact(prompt)
                clean_prompt = redaction.sanitized_text
                span.set_attribute("security.pii_redactions", redaction.total_redactions)
                if redaction.total_redactions > 0:
                    logger.info("pii_redacted", counts=redaction.redacted_counts)

            # Step 3: Call Ollama with JSON-schema enforcement and bounded retry on parse errors
            @retry(
                reraise=True,
                stop=stop_after_attempt(self.settings.max_schema_retries + 1),
                wait=wait_exponential(multiplier=0.2, min=0.2, max=1.0),
                retry=retry_if_exception_type(SchemaValidationError),
            )
            def _invoke_and_validate() -> T:
                started = time.perf_counter()
                response = self.client.chat(
                    model=target_model,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": clean_prompt},
                    ],
                    format=response_schema.model_json_schema(),
                    options={"temperature": temperature, "seed": seed},
                )
                latency_ms = round((time.perf_counter() - started) * 1000, 2)
                raw_content = response["message"]["content"]
                parsed = parse_strict_model(raw_content, response_schema)

                logger.info(
                    "ollama_inference_success",
                    model=target_model,
                    schema=response_schema.__name__,
                    latency_ms=latency_ms,
                    prompt_tokens=response.get("prompt_eval_count", 0),
                    completion_tokens=response.get("eval_count", 0),
                )
                return parsed

            return _invoke_and_validate()
