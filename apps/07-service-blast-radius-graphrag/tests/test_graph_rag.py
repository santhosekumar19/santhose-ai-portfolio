import pytest
from blast_radius.graph_rag import BlastRadiusAnalyzer, BlastRadiusReport, CypherSecurityError, validate_readonly_cypher


class _StubClient:
    def generate_structured(self, **_kwargs):
        return BlastRadiusReport(
            root_service="auth-token-service",
            impacted_nodes=[],
            impacted_teams=[],
            mitigation_summary="Enable fallback token cache on checkout-api.",
        )


def test_blocks_mutating_cypher() -> None:
    with pytest.raises(CypherSecurityError):
        validate_readonly_cypher("MATCH (n) DETACH DELETE n")


def test_computes_multihop_impact() -> None:
    res = BlastRadiusAnalyzer(client=_StubClient()).analyze("auth-token-service")
    assert set(res.impacted_nodes) == {"checkout-api", "mobile-gateway", "billing-worker"}
    assert set(res.impacted_teams) == {"Payments", "Edge", "FinOps"}
