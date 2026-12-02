from runbook_copilot.pipeline import CopilotAnswer, RunbookRAGCopilot


class _StubClient:
    def generate_structured(self, **_kwargs):
        return CopilotAnswer(answer="Increase max_connections to 200.", cited_runbook_ids=["RB-PAY-01", "RB-SEC-99"])


def test_rbac_and_indirect_injection_filtering() -> None:
    copilot = RunbookRAGCopilot(client=_StubClient())
    chunks = copilot.retrieve_with_rbac("Redis pool", user_team="payments")
    ids = {c["id"] for c in chunks}
    assert "RB-PAY-01" in ids
    assert "RB-SEC-99" not in ids
    assert "RB-POISON" not in ids


def test_citation_gates_mcp_ticket() -> None:
    res = RunbookRAGCopilot(client=_StubClient()).ask("Redis pool", user_team="payments", open_ticket=True)
    assert res.cited_runbook_ids == ["RB-PAY-01"]
    assert res.mcp_ticket_created is True
