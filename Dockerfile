FROM python:3.11-slim

# Install curl, zstd, and Ollama inside the container
RUN apt-get update && apt-get install -y --no-install-recommends curl zstd ca-certificates \
    && curl -fsSL https://ollama.com/install.sh | sh \
    && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs containers as UID 1000
RUN useradd -m -u 1000 user
WORKDIR /home/user/app
COPY --chown=user:user . .

# Install uv and all 8 portfolio apps + FastAPI gateway
RUN pip install --no-cache-dir uv \
    && uv venv /home/user/app/.venv \
    && uv pip install --python /home/user/app/.venv/bin/python \
       -e "packages/core-ai-platform" \
       -e "apps/01-invoice-reconciliation" \
       -e "apps/02-k8s-incident-triage" \
       -e "apps/03-finops-anomaly-advisor" \
       -e "apps/04-vendor-soc2-crew" \
       -e "apps/05-db-migration-mcp-auditor" \
       -e "apps/06-runbook-rag-mcp-copilot" \
       -e "apps/07-service-blast-radius-graphrag" \
       -e "apps/08-security-eval-gateway" \
       fastapi uvicorn

RUN chmod +x entrypoint.sh
USER user
ENV PATH="/home/user/app/.venv/bin:$PATH"
ENV HOME="/home/user"
ENV AI_PLATFORM_ENABLE_INJECTION_GUARD="false"

EXPOSE 7860
CMD ["./entrypoint.sh"]