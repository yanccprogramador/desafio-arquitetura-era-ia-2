"""Gate de qualidade: roda a suíte e compara com a baseline, item a item.

python3 evals/gate.py

Saída 0: aprovado. 1: reprovado por item. 2: algum avaliador não conseguiu executar.
"""

import argparse
import json
import sys
from pathlib import Path

import suite

BASELINE = suite.EVALS / "baselines" / "v1-baseline.json"


def judge(current: dict, before: str | None) -> str | None:
    """Por que este item reprova o gate, ou None."""
    if current["status"] == "error":
        return "erro de avaliador"
    if current["status"] == "pass":
        return None
    if current.get("incident"):
        return "item de incidente falhando"
    if before is None:
        return "item novo não passa"
    if before == "pass":
        return "passava na baseline"
    return None


def compare(baseline: list[dict], current: list[dict]) -> tuple[list[str], int]:
    before = {item["id"]: item["status"].upper() for item in baseline}
    states = {item["id"]: item["status"] for item in baseline}
    lines, causes, errors = [], {}, 0
    for item in current:
        cause = judge(item, states.get(item["id"]))
        label = f" ({item['incident']})" if item.get("incident") else ""
        lines.append(f"{'PASS' if item['status'] == 'pass' else item['status'].upper():5} {item['id']}{label}  "
                     f"baseline: {before.get(item['id'], 'NOVO')}  agora: {item['status'].upper()}")
        if item["reason"]:
            lines.append(f"      motivo: {item['reason']}")
        if cause:
            causes[cause] = causes.get(cause, 0) + 1
            errors += item["status"] == "error"
    for missing in sorted(set(states) - {item["id"] for item in current}):
        lines.append(f"FAIL  {missing}  baseline: {before[missing]}  agora: AUSENTE")
        lines.append("      motivo: item da baseline não está mais na suíte")
        causes["item removido da suíte"] = causes.get("item removido da suíte", 0) + 1
    if not causes:
        return [*lines, "gate: APROVADO"], 0
    summary = ", ".join(f"{count} × {cause}" for cause, count in causes.items())
    return [*lines, f"gate: REPROVADO ({summary})"], 2 if errors else 1


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=suite.default_report_path())
    args = parser.parse_args()
    try:
        baseline = json.loads(BASELINE.read_text(encoding="utf-8"))["items"]
        report = suite.run_suite(args.output)
        lines, code = compare(baseline, report["items"])
    except Exception as exc:  # sem comparação não há aprovação
        print(f"gate: REPROVADO (o gate não conseguiu executar: {exc})")
        sys.exit(2)
    print("\n".join(lines))
    print(f"relatório: {args.output}")
    sys.exit(code)


if __name__ == "__main__":
    main()
