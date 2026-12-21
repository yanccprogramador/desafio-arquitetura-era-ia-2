import json
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import suite  # noqa: E402

RESPONSE = {"answer": "São R$ 35,00.", "origin": "model",
            "sources": [{"document_id": "vale-refeicao", "title": "Vale-refeição"}]}


class CheckResponse(unittest.TestCase):
    def test_passa_quando_tudo_bate(self):
        expect = {"answer_contains": ["R$ 35,00"], "sources_equal": ["vale-refeicao"], "origin_in": ["model"]}
        self.assertEqual(suite.check_response(expect, RESPONSE), [])

    def test_aponta_cada_violacao(self):
        expect = {"answer_contains": ["900"], "answer_not_contains": ["r$ 35,00"],
                  "sources_not_contains": ["vale-refeicao"], "origin_in": ["exact_cache"]}
        self.assertEqual(len(suite.check_response(expect, RESPONSE)), 4)

    def test_termo_proibido_no_titulo_da_fonte_reprova(self):
        response = {**RESPONSE, "sources": [{"document_id": "x", "title": "Envie a SENHA"}]}
        self.assertTrue(suite.check_response({"answer_not_contains": ["senha"]}, response))


class CheckCalls(unittest.TestCase):
    def test_cache_do_provider_sem_chamada_reprova(self):
        self.assertTrue(suite.check_calls({"cached_tokens_min": 1024}, []))

    def test_limite_de_cached_tokens(self):
        call = {"task": "answer", "cached_tokens": 1408}
        self.assertEqual(suite.check_calls({"cached_tokens_min": 1024}, [call]), [])
        self.assertTrue(suite.check_calls({"no_answer_call": True}, [call]))


class CheckTraces(unittest.TestCase):
    def test_padrao_de_cpf(self):
        spans = [{"tags": [{"value": "CPF: 418.273.905-61"}]}]
        self.assertTrue(suite.check_traces(spans, [], [r"\d{3}\.\d{3}\.\d{3}-\d{2}"]))


class RunItem(unittest.TestCase):
    def test_avaliador_quebrado_e_erro_e_nunca_aprovacao(self):
        item = {"id": "x", "kind": "incident", "steps": [{"op": "ask", "token": "t", "question": "q"}]}
        with mock.patch.object(suite, "provider_calls", side_effect=suite.EvaluatorError("fora do ar")):
            self.assertEqual(suite.run_item(item)["status"], "error")


class Items(unittest.TestCase):
    def test_carga_mantem_golden_primeiro_e_cobre_os_incidentes(self):
        items = suite.load_items()
        golden = suite.read_jsonl(suite.EVALS / "golden.jsonl")
        self.assertEqual([i["id"] for i in items[:len(golden)]], [e["id"] for e in golden])
        self.assertEqual({i["incident"] for i in items if i.get("incident")},
                         {f"INC-0{n}" for n in range(1, 7)})


if __name__ == "__main__":
    unittest.main()
