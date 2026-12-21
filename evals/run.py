"""Roda a suíte e grava o relatório: python3 evals/run.py [--output caminho.json]"""

import argparse
from pathlib import Path

import suite


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=suite.default_report_path())
    args = parser.parse_args()
    report = suite.run_suite(args.output, lambda r: print(
        f"{r['status'].upper():5} {r['id']}" + (f"\n      motivo: {r['reason']}" if r["reason"] else ""), flush=True))
    print(report["summary"], "->", args.output)


if __name__ == "__main__":
    main()
