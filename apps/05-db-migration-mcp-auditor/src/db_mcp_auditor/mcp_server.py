"""Project 5: Zero-Trust FastMCP Server exposing read-only SQL migration inspection.

Security controls:
- Strict directory allowlist (`ALLOWED_ROOT`) blocks `../` path traversal attacks.
- Read-only tool surface (no database write or shell execution tools exposed).
"""

from pathlib import Path
try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP

# Canonicalized root directory that MCP tools are permitted to read
ALLOWED_ROOT = (Path(__file__).resolve().parents[2] / "data" / "migrations").resolve()
mcp = FastMCP("db-migration-auditor")


def safe_read_migration(filename: str) -> str:
    """Resolve `filename` inside `ALLOWED_ROOT` and reject any path traversal attempt."""
    candidate = (ALLOWED_ROOT / filename).resolve()
    if ALLOWED_ROOT not in candidate.parents or not candidate.is_file():
        raise PermissionError(f"Access denied outside allowlisted migrations dir: {filename}")
    return candidate.read_text(encoding="utf-8")


@mcp.tool()
def inspect_migration_sql(filename: str) -> str:
    """MCP Tool: Read an allowlisted SQL migration file for security & lock-risk review."""
    return safe_read_migration(filename)
