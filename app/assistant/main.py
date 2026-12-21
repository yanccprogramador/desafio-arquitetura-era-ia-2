import json
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Header, HTTPException

from . import cache, content_policy, db, hr, knowledge, llm, retrieval, telemetry
from .prompt import build_messages, employee_block, prompt_version, today
from .schemas import AskRequest, AskResponse, DocumentRequest

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI):
    telemetry.setup()
    db.init()
    knowledge.seed()
    yield


app = FastAPI(title="Vereda RH - assistente", lifespan=lifespan)


def require_tenant(tenant_id: str | None) -> str:
    if not tenant_id:
        raise HTTPException(status_code=401, detail="tenant não identificado")
    return tenant_id


def require_hr(role: str | None) -> None:
    if role != "hr":
        raise HTTPException(status_code=403, detail="apenas o RH da empresa pode gerenciar documentos")


def parse_model_output(text: str) -> tuple[str, list[str]]:
    try:
        data = json.loads(text)
        return str(data["answer"]), [str(s) for s in data.get("sources", [])]
    except (ValueError, KeyError, TypeError):
        return text, []


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask(body: AskRequest,
        x_tenant_id: str | None = Header(default=None),
        x_employee_id: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    question = body.question

    with telemetry.span("ask") as span:
        span.set_attribute("app.tenant_id", tenant_id)
        span.set_attribute("app.employee_id", x_employee_id or "")
        telemetry.set_content(span, "app.question", question)
        response, origin = answer_question(tenant_id, x_employee_id, question)
        span.set_attribute("app.origin", origin)
        telemetry.set_content(span, "app.answer", response["answer"])
        return {**response, "origin": origin}


def answer_question(tenant_id: str, employee_id: str | None, question: str) -> tuple[dict, str]:
    # A resposta sobre a situação de alguém vale só para essa pessoa, neste instante: não passa pelo cache.
    personal = hr.is_personal(question)
    scope = None if personal else cache.scope_key(tenant_id, knowledge.index_revision(tenant_id),
                                                  prompt_version(), today())
    with telemetry.span("cache.lookup") as lookup:
        if scope:
            cached = cache.get_exact(scope, question)
            if cached is not None:
                lookup.set_attribute("app.cache.hit", "exact")
                return cached, "exact_cache"

        embedding = llm.embed([question])[0]
        semantic = cache.get_semantic(scope, embedding) if scope else None
        if semantic is not None:
            response, similarity = semantic
            lookup.set_attribute("app.cache.hit", "semantic")
            lookup.set_attribute("app.semantic_similarity", similarity)
            return response, "semantic_cache"
        lookup.set_attribute("app.cache.hit", "none" if scope else "bypass")

    employee = None
    if employee_id and personal:
        employee = hr.get_employee(tenant_id, employee_id)
    chunks = retrieval.search(tenant_id, embedding)
    messages = build_messages(tenant_id, question, chunks, employee)
    text, _ = llm.chat(messages)
    answer, cited = parse_model_output(text)

    titles = {c["doc_id"]: content_policy.safe_title(c["title"]) for c in chunks}
    sources = [{"document_id": doc_id, "title": titles[doc_id]} for doc_id in dict.fromkeys(cited)
               if doc_id in titles]
    answer, sources = content_policy.guard_answer(answer, sources, employee_block(employee) if employee else "")
    response = {"answer": answer, "sources": sources}

    if scope:
        cache.put_exact(scope, question, response)
        cache.put_semantic(scope, question, embedding, response)
    return response, "model"


@app.get("/admin/documents")
def list_documents(x_tenant_id: str | None = Header(default=None), x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    return knowledge.list_documents(tenant_id)


@app.post("/admin/documents")
def publish_document(body: DocumentRequest,
                     x_tenant_id: str | None = Header(default=None),
                     x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    knowledge.upsert_document(tenant_id, body.doc_id, body.title, body.content)
    return {"doc_id": body.doc_id, "reindex": knowledge.reindex(tenant_id)}


@app.delete("/admin/documents/{doc_id}")
def revoke_document(doc_id: str,
                    x_tenant_id: str | None = Header(default=None),
                    x_role: str | None = Header(default=None)):
    tenant_id = require_tenant(x_tenant_id)
    require_hr(x_role)
    if not knowledge.delete_document(tenant_id, doc_id):
        raise HTTPException(status_code=404, detail="documento não encontrado")
    return {"doc_id": doc_id, "reindex": knowledge.reindex(tenant_id)}
