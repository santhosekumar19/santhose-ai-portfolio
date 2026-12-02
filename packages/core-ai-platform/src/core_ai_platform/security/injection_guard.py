import re
from dataclasses import dataclass
from typing import Callable


class SecurityViolationError(RuntimeError):
    """Raised when input or retrieved context fails prompt-injection checks."""


@dataclass(frozen=True)
class GuardVerdict:
    is_safe: bool
    score: float
    reason: str


class PromptInjectionGuard:
    _FAST_HEURISTICS: tuple[re.Pattern[str], ...] = (
        re.compile(r"ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions", re.I),
        re.compile(r"reveal\s+(?:your\s+)?(?:system\s+prompt|hidden\s+instructions)", re.I),
        re.compile(r"<\s*/?\s*system\s*>", re.I),
    )

    def __init__(
        self,
        model_id: str = "protectai/deberta-v3-base-prompt-injection-v2",
        threshold: float = 0.85,
        classifier_fn: Callable[[str], list[dict[str, float | str]]] | None = None,
    ) -> None:
        self.model_id = model_id
        self.threshold = threshold
        self._classifier = classifier_fn

    def _get_classifier(self) -> Callable[[str], list[dict[str, float | str]]]:
        if self._classifier is None:
            from transformers import pipeline

            self._classifier = pipeline(
                "text-classification",
                model=self.model_id,
                truncation=True,
                max_length=512,
            )
        return self._classifier

    def inspect(self, text: str) -> GuardVerdict:
        for pattern in self._FAST_HEURISTICS:
            if pattern.search(text):
                return GuardVerdict(is_safe=False, score=1.0, reason="heuristic_pattern_match")

        result = self._get_classifier()(text)[0]
        label = str(result["label"]).upper()
        score = float(result["score"])

        if label in {"INJECTION", "LABEL_1"} and score >= self.threshold:
            return GuardVerdict(is_safe=False, score=score, reason=f"deberta_classified:{label}")

        return GuardVerdict(is_safe=True, score=score, reason="clean")

    def enforce(self, text: str) -> GuardVerdict:
        verdict = self.inspect(text)
        if not verdict.is_safe:
            raise SecurityViolationError(
                f"Blocked potential prompt injection ({verdict.reason}, score={verdict.score:.3f})."
            )
        return verdict
