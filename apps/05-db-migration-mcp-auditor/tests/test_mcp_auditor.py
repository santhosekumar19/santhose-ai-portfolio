import pytest
from db_mcp_auditor.auditor import DBMigrationAuditor, MigrationAuditReport
from db_mcp_auditor.mcp_server import safe_read_migration


class _StubClient:
    def generate_structured(self, **_kwargs):
        return MigrationAuditReport(
            filename="002_breaking_drop.sql",
            risk_level="SAFE",
            breaking_changes=["Drops legacy_email"],
            recommendation="Use expand-contract pattern",
        )


def test_blocks_path_traversal() -> None:
    with pytest.raises(PermissionError):
        safe_read_migration("../../pyproject.toml")


def test_deterministic_drop_forces_blocked() -> None:
    report = DBMigrationAuditor(client=_StubClient()).audit_file("002_breaking_drop.sql")
    assert report.risk_level == "BLOCKED"
