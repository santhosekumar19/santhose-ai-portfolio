"""Zero-trust platform configuration enforcing local-only Ollama inference."""

from urllib.parse import urlparse
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class PlatformSettings(BaseSettings):
    """Centralized settings loaded from environment variables (prefix: AI_PLATFORM_)."""

    model_config = SettingsConfigDict(env_prefix="AI_PLATFORM_", env_file=".env", extra="ignore")

    service_name: str = "core-ai-platform"
    ollama_base_url: str = "http://127.0.0.1:11434"
    default_model: str = "llama3.2:latest"
    allowed_models: tuple[str, ...] = ("llama3.2:latest", "gpt-oss:20b")
    request_timeout_sec: float = 60.0
    max_schema_retries: int = 2

    # Security guardrails (enabled by default for defense-in-depth)
    enable_pii_redaction: bool = True
    enable_injection_guard: bool = True
    injection_model_id: str = "protectai/deberta-v3-base-prompt-injection-v2"
    injection_threshold: float = Field(default=0.85, ge=0.0, le=1.0)
    log_level: str = "INFO"

    @field_validator("ollama_base_url")
    @classmethod
    def enforce_local_ollama_only(cls, value: str) -> str:
        """Prevent SSRF or accidental cloud data leakage by allowing only loopback hosts."""
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"127.0.0.1", "localhost"}:
            raise ValueError(
                f"Security policy violation: ollama_base_url must be local (127.0.0.1/localhost), got '{value}'."
            )
        return value.rstrip("/")
