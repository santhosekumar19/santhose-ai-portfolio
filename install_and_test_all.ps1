$ErrorActionPreference = "Stop"
$apps = @(
    "apps/01-invoice-reconciliation",
    "apps/02-k8s-incident-triage",
    "apps/03-finops-anomaly-advisor",
    "apps/04-vendor-soc2-crew",
    "apps/05-db-migration-mcp-auditor",
    "apps/06-runbook-rag-mcp-copilot",
    "apps/07-service-blast-radius-graphrag",
    "apps/08-security-eval-gateway"
)

foreach ($app in $apps) {
    Write-Host "=== Installing $app ===" -ForegroundColor Cyan
    uv pip install -e "$app[dev]"
    Write-Host "=== Testing $app ===" -ForegroundColor Green
    uv run pytest "$app/tests"
}
Write-Host "All 8 projects installed and passed pytest!" -ForegroundColor Green
