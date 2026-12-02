"""Structured JSON logging (structlog) + OpenTelemetry (OTel) distributed tracing.

Why this matters in production:
- Every log line is machine-parseable JSON rather than unstructured print text.
- Active OpenTelemetry `trace_id` and `span_id` are automatically injected into every log event,
  allowing engineers to correlate multi-agent steps, latencies, and security blocks in one trace.
"""

import logging
import sys
from typing import Any

import structlog
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter, SpanExporter


def _inject_otel_context(
    _logger: Any, _method_name: str, event_dict: dict[str, Any]
) -> dict[str, Any]:
    """Structlog processor that attaches the active OTel trace/span IDs to each log record."""
    span = trace.get_current_span()
    ctx = span.get_span_context()
    if ctx and ctx.is_valid:
        event_dict["trace_id"] = format(ctx.trace_id, "032x")
        event_dict["span_id"] = format(ctx.span_id, "016x")
    return event_dict


def configure_telemetry(
    service_name: str,
    log_level: str = "INFO",
    exporter: SpanExporter | None = None,
) -> trace.Tracer:
    """Initialize OpenTelemetry tracing and structlog JSON formatting for a service."""
    # Attach the service name as an OTel resource attribute for Jaeger / Arize Phoenix filtering
    resource = Resource.create({"service.name": service_name})
    provider = TracerProvider(resource=resource)
    provider.add_span_processor(BatchSpanProcessor(exporter or ConsoleSpanExporter()))
    trace.set_tracer_provider(provider)

    # Route standard library logging to stdout so container/local collectors capture everything
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO),
    )

    # Configure structlog to output UTC ISO timestamps + OTel IDs + JSON payload
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso", utc=True),
            _inject_otel_context,
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(logging, log_level.upper(), logging.INFO)
        ),
        logger_factory=structlog.PrintLoggerFactory(),
        cache_logger_on_first_use=True,
    )
    return trace.get_tracer(service_name)
