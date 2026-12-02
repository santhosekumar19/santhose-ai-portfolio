# Installs core-ai-platform, all 8 portfolio apps, and root FastAPI gateway dependencies,
# then runs pytest across every module to verify everything works offline and locally.
$ErrorActionPreference = "Stop"

Write-Host "=== Installing core-ai-platform ===" -ForegroundColor Cyan
uv pip install -e "packages/core-ai-platform[dev]"
uv run pytest packages/core-ai-platform/tests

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
    Write-Host "=== Installing & Testing $app ===" -ForegroundColor Cyan
    uv pip install -e "$app[dev]"
    uv run pytest "$app/tests"
}

Write-Host "=== Testing Root Unified FastAPI Gateway ===" -ForegroundColor Cyan
uv pip install fastapi uvicorn httpx
uv run pytest tests/test_api.py
Write-Host "All 8 projects + Unified FastAPI Gateway passed!" -ForegroundColor Green
