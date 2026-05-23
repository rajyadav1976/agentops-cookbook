"""OpenTelemetry tracer setup for AgentOps Cookbook.

Configures a TracerProvider that exports to any OTLP HTTP endpoint.
Reads OTEL_EXPORTER_OTLP_ENDPOINT from env (default: http://localhost:4318).
"""

from __future__ import annotations

import os

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

_PROVIDER: TracerProvider | None = None


def setup_tracer(service_name: str = "agentops") -> trace.Tracer:
    """Initialize a global TracerProvider once and return a Tracer.

    Idempotent: calling multiple times reuses the same provider.
    """
    global _PROVIDER
    if _PROVIDER is None:
        endpoint = os.getenv(
            "OTEL_EXPORTER_OTLP_ENDPOINT",
            "http://localhost:4318",
        ).rstrip("/")
        traces_endpoint = f"{endpoint}/v1/traces"

        resource = Resource.create({
            "service.name": service_name,
            "service.namespace": "agentops",
            "telemetry.sdk.name": "agentops-cookbook",
        })
        provider = TracerProvider(resource=resource)
        provider.add_span_processor(
            BatchSpanProcessor(OTLPSpanExporter(endpoint=traces_endpoint))
        )
        trace.set_tracer_provider(provider)
        _PROVIDER = provider

    return trace.get_tracer("agentops-cookbook")
