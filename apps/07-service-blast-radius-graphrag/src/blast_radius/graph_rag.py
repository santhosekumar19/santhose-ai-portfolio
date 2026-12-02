import json
import re
from pathlib import Path
import networkx as nx
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry

logger = structlog.get_logger(__name__)
_FORBIDDEN_CYPHER = re.compile(r"\b(CREATE|MERGE|DELETE|DETACH|SET|REMOVE|DROP|APOC\.)\b", re.I)


class CypherSecurityError(PermissionError):
    """Raised when a generated Cypher query attempts a write or procedure call."""


class BlastRadiusReport(BaseModel):
    root_service: str
    impacted_nodes: list[str] = Field(default_factory=list)
    impacted_teams: list[str] = Field(default_factory=list)
    mitigation_summary: str


def validate_readonly_cypher(cypher: str) -> None:
    if _FORBIDDEN_CYPHER.search(cypher) or not cypher.strip().upper().startswith("MATCH"):
        raise CypherSecurityError(f"Blocked non-read-only Cypher query: {cypher}")


class BlastRadiusAnalyzer:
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
        validate_readonly_cypher(f"MATCH (n)-[*1..3]->(s {{id: '{failing_service}'}}) RETURN n LIMIT 50")
        # Reverse-edge BFS finds all upstream callers/dependents impacted by failing_service
        impacted = sorted(nx.ancestors(self.graph, failing_service))
        teams = sorted({self.graph.nodes[n]["team"] for n in impacted})
        prompt = (
            f"Failing service: {failing_service}\n"
            f"Impacted downstream/upstream nodes: {impacted}\n"
            f"Impacted teams: {teams}\n"
            "Write a concise BlastRadiusReport JSON."
        )
        report = self.client.generate_structured(
            prompt=prompt,
            response_schema=BlastRadiusReport,
            model="llama3.2:latest",
            temperature=0.0,
        )
        report.impacted_nodes = impacted
        report.impacted_teams = teams
        logger.info("graphrag_blast_radius_computed", service=failing_service, impacted_count=len(impacted))
        return report
