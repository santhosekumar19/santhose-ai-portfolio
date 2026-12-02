"""Project 7: GraphRAG Microservice Blast-Radius & Dependency Analyzer.

Demonstrates:
- Multi-hop property-graph traversal (`Service -> CALLS -> API -> Team`) via NetworkX.
- Read-only Cypher validator (`validate_readonly_cypher`) blocking mutating clauses and `apoc.*`.
- Deterministic graph truth overriding LLM node/team lists.
"""

import json
import re
from pathlib import Path
import networkx as nx
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)

# Blocks any Cypher write clauses or dangerous APOC procedure calls
_FORBIDDEN_CYPHER = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|APOC\.)\b", re.I)


class CypherSecurityError(PermissionError):
    """Raised when a Cypher query attempts a write operation or procedure call."""


class BlastRadiusReport(BaseModel):
    """Validated multi-hop impact analysis report."""

    root_service: str
    impacted_nodes: list[str] = Field(default_factory=list)
    impacted_teams: list[str] = Field(default_factory=list)
    mitigation_summary: str


def validate_readonly_cypher(cypher: str) -> None:
    """Ensure generated Cypher queries are strictly read-only `MATCH` statements."""
    if _FORBIDDEN_CYPHER.search(cypher) or not cypher.strip().upper().startswith("MATCH"):
        raise CypherSecurityError(f"Blocked non-read-only Cypher query: {cypher}")


class BlastRadiusAnalyzer:
    """Computes multi-hop microservice blast radius and synthesizes mitigation guidance."""

    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry("service-blast-radius-graphrag")
        self.client = client or SecureOllamaClient()
        raw = json.loads((Path(__file__).resolve().parents[2] / "data" / "service_graph.json").read_text(encoding="utf-8"))
        self.graph = nx.DiGraph()
        for n in raw["nodes"]:
            self.graph.add_node(n["id"], **n)
        for src, dst, rel in raw["edges"]:
            self.graph.add_edge(src, dst, rel=rel)

    def analyze(self, failing_service: str) -> BlastRadiusReport:
        """Validate Cypher pattern, traverse upstream dependents, and generate mitigation brief."""
        validate_readonly_cypher(f"MATCH (n)-[*1..3]->(s {{id: '{failing_service}'}}) RETURN n LIMIT 50")
        impacted = sorted(nx.ancestors(self.graph, failing_service))
        teams = sorted({self.graph.nodes[n]["team"] for n in impacted})
        prompt = (
            f"Failing service: {failing_service}\n"
            f"Impacted callers/dependents: {impacted}\n"
            f"Impacted teams: {teams}\n"
            "Write a concise BlastRadiusReport JSON."
        )
        report = self.client.generate_structured(
            prompt=prompt,
            response_schema=BlastRadiusReport,
            model="llama3.2:latest",
            temperature=0.0,
        )
        # Anchor impacted nodes & teams to exact graph traversal results
        report.impacted_nodes = impacted
        report.impacted_teams = teams
        logger.info("graphrag_blast_radius_computed", service=failing_service, impacted_count=len(impacted))
        return report
