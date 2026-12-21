import unittest
from unittest import mock

from assistant import cache, db, knowledge, main, prompt

TENANT = "teste-unitario"


class Scope(unittest.TestCase):
    def test_cada_componente_muda_o_escopo(self):
        base = ("estrela", "r1", "p1", "2026-12-21")
        variants = {cache.scope_key(*base)}
        for position, value in enumerate(("boreal", "r2", "p2", "2026-12-22")):
            variants.add(cache.scope_key(*base[:position], value, *base[position + 1:]))
        self.assertEqual(len(variants), 5)


class Personal(unittest.TestCase):
    def test_pergunta_pessoal_nao_le_nem_grava_cache(self):
        with mock.patch.object(main, "cache") as fake_cache, mock.patch.object(main.llm, "embed", return_value=[[0.0]]), \
                mock.patch.object(main.hr, "get_employee", return_value=None), \
                mock.patch.object(main.retrieval, "search", return_value=[]), \
                mock.patch.object(main.llm, "chat", return_value=('{"answer": "a", "sources": []}', {})):
            _, origin = main.answer_question("estrela", "E001", "Quantos dias de férias eu tenho?")
        self.assertEqual(origin, "model")
        self.assertEqual(fake_cache.method_calls, [])


class StablePrefix(unittest.TestCase):
    def test_data_e_hora_fora_do_prefixo(self):
        first = prompt.build_messages("estrela", "a?", [], None)
        second = prompt.build_messages("estrela", "b?", [], None)
        self.assertEqual(first[0], second[0])
        self.assertIn("DATA E HORA ATUAL: ", first[1]["content"])
        self.assertTrue(first[1]["content"].startswith("TASK: answer\n"))


class Reindex(unittest.TestCase):
    """Contra o Postgres do compose, numa empresa que só existe durante o teste."""

    def setUp(self):
        db.init()
        patcher = mock.patch.object(knowledge.llm, "embed", side_effect=lambda texts: [[1.0] * 256 for _ in texts])
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.drop)

    def drop(self):
        with db.connect() as conn:
            conn.execute("DELETE FROM documents WHERE tenant_id = %s", (TENANT,))
            conn.execute("DELETE FROM chunks WHERE tenant_id = %s", (TENANT,))

    def chunks(self):
        with db.connect() as conn:
            return [r[0] for r in conn.execute("SELECT content FROM chunks WHERE tenant_id = %s", (TENANT,))]

    def test_alteracao_e_remocao(self):
        empty = knowledge.index_revision(TENANT)
        knowledge.upsert_document(TENANT, "doc", "Doc", "versão um")
        knowledge.reindex(TENANT)
        first = knowledge.index_revision(TENANT)
        self.assertEqual(knowledge.reindex(TENANT)["unchanged"], ["doc"])
        self.assertEqual(knowledge.index_revision(TENANT), first)

        knowledge.upsert_document(TENANT, "doc", "Doc", "versão dois")
        knowledge.reindex(TENANT)
        self.assertNotEqual(knowledge.index_revision(TENANT), first)
        self.assertEqual(len(self.chunks()), 1)
        self.assertIn("versão dois", self.chunks()[0])

        knowledge.delete_document(TENANT, "doc")
        self.assertEqual(knowledge.reindex(TENANT)["removed"], ["doc"])
        self.assertEqual(self.chunks(), [])
        self.assertEqual(knowledge.index_revision(TENANT), empty)
