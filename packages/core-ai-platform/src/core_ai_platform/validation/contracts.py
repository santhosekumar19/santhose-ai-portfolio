"""Contract-first Pydantic v2 validation helpers for structured LLM outputs."""

from typing import TypeVar
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class SchemaValidationError(ValueError):
    """Raised when LLM JSON output violates the expected Pydantic v2 contract."""


def parse_strict_model(raw_json: str, schema: type[T]) -> T:
    """Validate raw JSON string against `schema`, converting Pydantic errors into SchemaValidationError."""
    try:
        return schema.model_validate_json(raw_json)
    except ValidationError as exc:
        raise SchemaValidationError(f"Output failed {schema.__name__} validation: {exc}") from exc
