"""Traces da aplicação, exportados por OTLP/HTTP."""

from opentelemetry import trace
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor

from . import config


def setup() -> None:
    resource = Resource.create({"service.name": config.OTEL_SERVICE_NAME,
                                "deployment.environment.name": config.APP_ENV})
    provider = TracerProvider(resource=resource)
    exporter = OTLPSpanExporter(endpoint=f"{config.OTEL_EXPORTER_OTLP_ENDPOINT}/v1/traces")
    provider.add_span_processor(BatchSpanProcessor(exporter, schedule_delay_millis=1000))
    trace.set_tracer_provider(provider)


tracer = trace.get_tracer("assistant")

# Uma configuração só decide se conteúdo (pergunta, mensagens, resposta) vai para o trace.
CAPTURE_CONTENT = config.APP_ENV == "development"


def span(name: str):
    """Span de uma etapa. A mensagem de uma exceção pode carregar conteúdo, então segue a mesma regra."""
    return tracer.start_as_current_span(name, record_exception=CAPTURE_CONTENT,
                                        set_status_on_exception=CAPTURE_CONTENT)


def set_content(current_span, key: str, value: str) -> None:
    if CAPTURE_CONTENT:
        current_span.set_attribute(key, value)
