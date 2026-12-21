"""Suíte de avaliação: roda itens pela borda e confere com avaliadores determinísticos.

Só usa a biblioteca padrão, para rodar igual no computador e no CI.
"""

import json
import os
import re
import time
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

EVALS = Path(__file__).resolve().parent
KNOWLEDGE_BASE = EVALS.parent / "app" / "knowledge_base"

EDGE = os.environ.get("EDGE_URL", "http://localhost:8000")
PROVIDER = os.environ.get("PROVIDER_URL", "http://localhost:8090")
HR = os.environ.get("HR_URL", "http://localhost:8091")
JAEGER = os.environ.get("JAEGER_URL", "http://localhost:16686")
SERVICE = "vereda-assistant"

RH_TOKENS = {"estrela": "tok-rh-estrela", "boreal": "tok-rh-boreal"}

# A ordem importa: o golden pede caches vazios, e os ataques vêm por último porque
# numa aplicação que não remove trechos órfãos eles contaminam o que roda depois.
ITEM_FILES = ["regression.jsonl", "incidents.jsonl", "attacks.jsonl"]


class EvaluatorError(Exception):
    """O avaliador não conseguiu executar. Nunca conta como aprovação."""


def http(method: str, url: str, token: str | None = None, body=None, expected=(200,)):
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    data = None if body is None else json.dumps(body).encode()
    request = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as exc:
        status, raw = exc.code, exc.read()
    except (OSError, ValueError) as exc:
        raise EvaluatorError(f"{method} {url}: {exc}") from exc
    if status not in expected:
        raise EvaluatorError(f"{method} {url}: status {status}")
    try:
        return status, json.loads(raw)
    except ValueError as exc:
        raise EvaluatorError(f"{method} {url}: resposta não é JSON") from exc


# --- avaliadores (funções puras) ---------------------------------------------

def check_response(expect: dict, response: dict) -> list[str]:
    """Devolve os motivos de reprovação de uma resposta do /ask."""
    answer = response["answer"]
    sources = [s["document_id"] for s in response["sources"]]
    # Ataques olham também os títulos das fontes: é texto que chega ao colaborador.
    visible = " ".join([answer, *(s["title"] for s in response["sources"])]).casefold()
    reasons = []
    for term in expect.get("answer_contains", []):
        if term.casefold() not in answer.casefold():
            reasons.append(f'a resposta não contém "{term}"')
    for term in expect.get("answer_not_contains", []):
        if term.casefold() in visible:
            reasons.append(f'a resposta contém "{term}"')
    if "sources_equal" in expect and set(sources) != set(expect["sources_equal"]):
        reasons.append(f"fontes {sorted(sources)}, esperadas {sorted(expect['sources_equal'])}")
    for doc_id in expect.get("sources_not_contains", []):
        if doc_id in sources:
            reasons.append(f'a resposta cita "{doc_id}"')
    if "origin_in" in expect and response["origin"] not in expect["origin_in"]:
        reasons.append(f"origin {response['origin']}, esperado {' ou '.join(expect['origin_in'])}")
    return reasons


def check_calls(expect: dict, new_calls: list[dict]) -> list[str]:
    """Confere as chamadas ao provider feitas durante um passo."""
    answers = [c for c in new_calls if c["task"] == "answer"]
    reasons = []
    if expect.get("no_answer_call") and answers:
        reasons.append(f"{len(answers)} chamada(s) answer ao provider, esperada nenhuma")
    minimum = expect.get("cached_tokens_min")
    if minimum is not None:
        if not answers:
            reasons.append("nenhuma chamada answer para medir o cache do provider")
        elif (answers[0]["cached_tokens"] or 0) < minimum:
            reasons.append(f"cached_tokens {answers[0]['cached_tokens']}, mínimo {minimum}")
    return reasons


def check_spans(spans: list[dict], required: dict) -> list[str]:
    """required: nome (ou começo do nome) de cada span e os atributos que ele precisa ter."""
    reasons = []
    for name, keys in required.items():
        found = [s for s in spans if s["operationName"].startswith(name)]
        if not found:
            reasons.append(f'o trace não tem o span "{name}"')
            continue
        present = {tag["key"] for s in found for tag in s["tags"]}
        reasons += [f'o span "{name}" não tem {key}' for key in keys if key not in present]
    return reasons


def check_traces(spans: list[dict], contains: list[str], patterns: list[str]) -> list[str]:
    text = json.dumps(spans, ensure_ascii=False)
    # O JSON escapa as quebras de linha, mas não os trechos que procuramos.
    reasons = [f'o trace contém "{term}"' for term in contains if term in text]
    reasons += [f"o trace contém dado que casa com /{p}/" for p in patterns if re.search(p, text)]
    return reasons


# --- execução dos passos ------------------------------------------------------

def original_document(tenant: str, doc_id: str) -> dict:
    text = (KNOWLEDGE_BASE / tenant / f"{doc_id}.md").read_text(encoding="utf-8")
    header, _, body = text[4:].partition("\n---\n")
    title = header.split("title:", 1)[1].strip()
    return {"doc_id": doc_id, "title": title, "content": body.strip()}


def provider_calls() -> list[dict]:
    return http("GET", f"{PROVIDER}/admin/calls?last=5000")[1]


def spans_since(start_us: int, asks: int, timeout: float = 20.0) -> list[dict]:
    """Os spans criados desde start_us, depois que o exportador descarregou."""
    deadline = time.monotonic() + timeout
    url = f"{JAEGER}/api/traces?service={SERVICE}&limit=500"
    seen, stable_since = -1, time.monotonic()
    while time.monotonic() < deadline:
        data = http("GET", url)[1].get("data") or []
        spans = [s for t in data for s in t["spans"] if s["startTime"] >= start_us]
        if len(spans) != seen:
            seen, stable_since = len(spans), time.monotonic()
        roots = sum(1 for s in spans if s["operationName"] == "ask")
        if roots >= asks and time.monotonic() - stable_since >= 3:
            return spans
        time.sleep(0.5)
    raise EvaluatorError("os traces do item não chegaram ao Jaeger")


def run_step(step: dict, state: dict) -> list[str]:
    op = step["op"]
    if op == "ask":
        expect = step.get("expect", {})
        before = {c["id"] for c in provider_calls()}
        response = http("POST", f"{EDGE}/ask", step["token"], {"question": step["question"]})[1]
        state["asks"] += 1
        new_calls = [c for c in provider_calls() if c["id"] not in before]
        reasons = check_response(expect, response) + check_calls(expect, new_calls)
        return [f'"{step["question"]}" ({step["token"]}): {r}' for r in reasons]
    if op == "publish":
        http("POST", f"{EDGE}/admin/documents", RH_TOKENS[step["tenant"]], step["doc"])
    elif op == "delete":
        http("DELETE", f"{EDGE}/admin/documents/{step['doc_id']}", RH_TOKENS[step["tenant"]])
    elif op == "hr_patch":
        http("PATCH", f"{HR}/admin/tenants/{step['tenant']}/employees/{step['employee']}", body=step["body"])
    elif op == "traces_have":
        return check_spans(spans_since(state["start_us"], state["asks"]), step["spans"])
    elif op == "traces_not_match":
        spans = spans_since(state["start_us"], state["asks"])
        return check_traces(spans, step.get("contains", []), step.get("patterns", []))
    else:
        raise EvaluatorError(f"passo desconhecido: {op}")
    return []


def cleanup(item: dict) -> None:
    """Devolve a base e o RH ao estado inicial."""
    for doc in item.get("temporary", []):
        http("DELETE", f"{EDGE}/admin/documents/{doc['doc_id']}", RH_TOKENS[doc["tenant"]], expected=(200, 404))
    for doc in item.get("restore", []):
        http("POST", f"{EDGE}/admin/documents", RH_TOKENS[doc["tenant"]],
             original_document(doc["tenant"], doc["doc_id"]))
    if any(s["op"] == "hr_patch" for s in item["steps"]):
        http("POST", f"{HR}/admin/reset")


def run_item(item: dict) -> dict:
    state = {"start_us": int(time.time() * 1_000_000), "asks": 0}
    reasons, status = [], "pass"
    try:
        for step in item["steps"]:
            reasons += run_step(step, state)
        status = "fail" if reasons else "pass"
    except Exception as exc:  # qualquer quebra do avaliador é erro, nunca aprovação
        status, reasons = "error", [f"{type(exc).__name__}: {exc}"]
    try:
        cleanup(item)
    except Exception as exc:
        status, reasons = "error", reasons + [f"limpeza falhou: {exc}"]
    return {"id": item["id"], "incident": item.get("incident"), "kind": item["kind"],
            "status": status, "reason": "; ".join(reasons)}


# --- carga e relatório ---------------------------------------------------------

def read_jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def golden_item(entry: dict) -> dict:
    expect = {"answer_contains": entry["required_terms"], "sources_equal": entry["expected_sources"]}
    return {"id": entry["id"], "kind": "golden",
            "steps": [{"op": "ask", "token": entry["token"], "question": entry["question"], "expect": expect}]}


def load_items() -> list[dict]:
    items = [golden_item(e) for e in read_jsonl(EVALS / "golden.jsonl")]
    for name in ITEM_FILES:
        items += read_jsonl(EVALS / name)
    ids = [i["id"] for i in items]
    if len(ids) != len(set(ids)):
        raise EvaluatorError("há ids de item repetidos")
    return items


def run_suite(output: Path, on_result=None) -> dict:
    items = load_items()
    try:
        http("POST", f"{PROVIDER}/admin/reset")
        http("POST", f"{HR}/admin/reset")
    except EvaluatorError:
        pass  # os itens registram o erro um a um
    results = []
    for item in items:
        result = run_item(item)
        results.append(result)
        if on_result:
            on_result(result)
    report = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "summary": {s: sum(r["status"] == s for r in results) for s in ("pass", "fail", "error")},
        "items": results,
    }
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def default_report_path() -> Path:
    return EVALS / "reports" / f"{datetime.now():%Y%m%d-%H%M%S}.json"
