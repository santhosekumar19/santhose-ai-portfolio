from typing import Literal
import structlog
from pydantic import BaseModel, Field

from core_ai_platform import SecureOllamaClient, configure_telemetry
from db_mcp_auditor.mcp_server import safe_read_migration

logger = structlog.get_logger(__name__)


class MigrationAuditReport(BaseModel):
    filename: str
    risk_level: Literal["SAFE", "WARNING", "BLOCKED"]
    breaking_changes: list[str] = Field(default_factory=list)
    recommendation: str


class DBMigrationAuditor:
    def __init__(self, client: SecureOllamaClient | None = None) -> None:
        configure_telemetry("db-migration-mcp-auditor")
        self.client = client or SecureOllamaClient()

    def audit_file(self, filename: str) -> MigrationAuditReport:
        sql_text = safe_read_migration(filename)
        upper_sql = sql_text.upper()
        deterministic_flags = [
            kw for kw in ("DROP COLUMN", "DROP TABLE", "TRUNCATE") if kw in upper_sql
        ]

        prompt = (
            f"Audit SQL migration '{filename}':\n{sql_text}\n"
            f"Deterministic flags: {deterministic_flags}. Return MigrationAuditReport JSON."
        )
        report = self.client.generate_structured(
            prompt=prompt,
            response_schema=MigrationAuditReport,
            model="llama3.2:latest",
            temperature=0.0,
        )
        if deterministic_flags:
            report.risk_level = "BLOCKED"
        logger.info("mcp_migration_audited", filename=filename, risk=report.risk_level)
        return report
