"""Project 6: LangGraph-Style RBAC RAG + Citation-Gated MCP Copilot.

Demonstrates 3 critical enterprise RAG security controls:
1. Document-level RBAC filtering (`team == user_team`) BEFORE ranking or prompt injection.
2. Indirect prompt-injection scanning on retrieved chunks (drops poisoned documents).
3. Citation-gated MCP action: an incident ticket can only be opened if valid chunk IDs are cited.
"""

import json
from pathlib import Path
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import PromptInjectionGuard, SecureOllamaClient, SecurityViolationError, configure_telemetry

logger = structlog.get_logger(__name__)


class CopilotAnswer(BaseModel):
    """Validated RAG response with verified runbook citations."""

    answer: str
    cited_runbook_ids: list[str] = Field(default_factory=list)
    mcp_ticket_created: bool = False


class RunbookRAGCopilot:
    """RBAC-enforced, injection-scanned RAG pipeline with citation-gated MCP action."""

    def __init__(self, client: SecureOllamaClient | None = None, guard: PromptInjectionGuard | None = None) -> None:
        configure_telemetry("runbook-rag-mcp-copilot")
        self.client = client or SecureOllamaClient()
        self.guard = guard or PromptInjectionGuard(classifier_fn=lambda _t: [{"label": "SAFE", "score": 0.99}])
        self.docs = json.loads((Path(__file__).resolve().parents[2] / "data" / "runbooks.json").read_text(encoding="utf-8"))

    def retrieve_with_rbac(self, query: str, user_team: str) -> list[dict]:
        """Filter corpus by user's team RBAC scope and drop chunks containing indirect prompt injections."""
        scoped = [d for d in self.docs if d["team"] == user_team]
        q_words = set(query.lower().split())
        scored = sorted(
            scoped,
            key=lambda d: len(q_words & set(d["text"].lower().split())),
            reverse=True,
        )

        safe_chunks: list[dict] = []
        for chunk in scored:
            try:
                # Scan retrieved text so poisoned wiki/runbook pages cannot hijack the agent
                self.guard.enforce(chunk["text"])
                safe_chunks.append(chunk)
            except SecurityViolationError:
                logger.warning("indirect_injection_dropped", chunk_id=chunk["id"])
        return safe_chunks

    def ask(self, query: str, user_team: str, open_ticket: bool = False) -> CopilotAnswer:
        """Answer an engineering question using only RBAC-authorized, clean runbook chunks."""
        chunks = self.retrieve_with_rbac(query, user_team)
        context = "\n".join(f"[{c['id']}] {c['text']}" for c in chunks)
        prompt = f"Context:\n{context}\n\nQuestion: {query}\nCite exact runbook IDs."
        ans = self.client.generate_structured(
            prompt=prompt,
            response_schema=CopilotAnswer,
            model="llama3.2:latest",
            temperature=0.0,
        )
        # Strip any hallucinated or unauthorized citation IDs
        valid_ids = {c["id"] for c in chunks}
        ans.cited_runbook_ids = [cid for cid in ans.cited_runbook_ids if cid in valid_ids]
        # Gate MCP ticket creation on verified citations
        ans.mcp_ticket_created = bool(open_ticket and ans.cited_runbook_ids)
        return ans
