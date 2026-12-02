from typing import TypeVar
from pydantic import BaseModel, ValidationError

T = TypeVar("T", bound=BaseModel)


class SchemaValidationError(ValueError):
    """Raised when LLM output fails Pydantic validation after bounded retries."""


def parse_strict_model(raw_json: str, schema: type[T]) -> T:
    try:
        return schema.model_validate_json(raw_json)
    except ValidationError as exc:
        raise SchemaValidationError(f"Output failed {schema.__name__} validation: {exc}") from exc
