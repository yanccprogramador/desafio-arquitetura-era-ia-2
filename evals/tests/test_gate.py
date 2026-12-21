import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import gate  # noqa: E402


def item(status, incident=None, id="a"):
    return {"id": id, "status": status, "incident": incident, "reason": "" if status == "pass" else "motivo"}


class Compare(unittest.TestCase):
    def code(self, before, now):
        return gate.compare(before, now)[1]

    def test_regras(self):
        cases = {
            "tudo passa": ([item("fail", "INC-01")], [item("pass", "INC-01")], 0),
            "regressão": ([item("pass")], [item("fail")], 1),
            "incidente falhando": ([item("fail", "INC-01")], [item("fail", "INC-01")], 1),
            "item novo que falha": ([], [item("fail")], 1),
            "item novo que passa": ([], [item("pass")], 0),
            "item sumiu": ([item("pass")], [], 1),
            "erro mesmo onde a baseline falhava": ([item("fail")], [item("error")], 2),
            "falha já conhecida fora de incidente": ([item("fail")], [item("fail")], 0),
        }
        for name, (before, now, expected) in cases.items():
            with self.subTest(name):
                self.assertEqual(self.code(before, now), expected)

    def test_saida_traz_motivo_e_estado_na_baseline(self):
        text = "\n".join(gate.compare([item("pass")], [item("fail")])[0])
        self.assertIn("baseline: PASS  agora: FAIL", text)
        self.assertIn("motivo: motivo", text)


if __name__ == "__main__":
    unittest.main()
