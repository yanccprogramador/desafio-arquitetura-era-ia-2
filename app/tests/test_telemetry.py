import unittest
from unittest import mock

from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from assistant import llm, telemetry

exporter = InMemorySpanExporter()
provider = TracerProvider()
provider.add_span_processor(SimpleSpanProcessor(exporter))
trace.set_tracer_provider(provider)

MESSAGES = [{"role": "system", "content": "manual"}, {"role": "user", "content": "segredo da pergunta"}]


class Response:
    def raise_for_status(self):
        pass

    def json(self):
        return {"choices": [{"message": {"content": "resposta"}}],
                "usage": {"prompt_tokens": 10, "completion_tokens": 2, "prompt_tokens_details": {"cached_tokens": 8}}}


class ChatSpan(unittest.TestCase):
    def chat(self, capture):
        exporter.clear()
        with mock.patch.object(telemetry, "CAPTURE_CONTENT", capture), \
                mock.patch.object(llm._client, "post", return_value=Response()):
            llm.chat(MESSAGES)
        return exporter.get_finished_spans()[0]

    def test_atributos_gen_ai(self):
        attributes = self.chat(False).attributes
        self.assertEqual(attributes["gen_ai.usage.input_tokens"], 10)
        self.assertEqual(attributes["gen_ai.usage.output_tokens"], 2)
        self.assertEqual(attributes["gen_ai.usage.cache_read.input_tokens"], 8)
        self.assertIn("gen_ai.request.model", attributes)

    def test_production_nao_captura_conteudo(self):
        self.assertNotIn("segredo", str(dict(self.chat(False).attributes)))

    def test_development_captura_as_mensagens(self):
        attributes = self.chat(True).attributes
        self.assertIn("segredo da pergunta", attributes["gen_ai.input.messages"])
        self.assertIn("manual", attributes["gen_ai.input.messages"])

    def test_excecao_nao_leva_conteudo_em_production(self):
        exporter.clear()
        with mock.patch.object(telemetry, "CAPTURE_CONTENT", False), self.assertRaises(ValueError):
            with telemetry.span("x"):
                raise ValueError("segredo")
        span = exporter.get_finished_spans()[0]
        self.assertEqual(len(span.events), 0)
        self.assertNotIn("segredo", span.status.description or "")
