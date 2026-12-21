"""Cache de respostas: exato e semântico (pgvector), sempre dentro de um escopo.

O escopo reúne tudo de que uma resposta depende além da pergunta: empresa, versão do índice,
versão do prompt, modelo e o dia. Entrada de outro escopo nunca é lida (docs/adr/0001 e 0002).
"""

import hashlib
import json
import re

from psycopg.types.json import Jsonb

from . import config, db


def scope_key(tenant_id: str, index_revision: str, prompt_version: str, today: str) -> str:
    parts = [tenant_id, index_revision, prompt_version, config.CHAT_MODEL, today]
    return hashlib.sha256(json.dumps(parts).encode()).hexdigest()


def normalize(question: str) -> str:
    return re.sub(r"\s+", " ", question).strip().lower()


def exact_key(scope: str, question: str) -> str:
    return hashlib.sha256(f"{scope}\n{normalize(question)}".encode()).hexdigest()


def get_exact(scope: str, question: str) -> dict | None:
    with db.connect() as conn:
        row = conn.execute("SELECT response FROM answer_cache WHERE cache_key = %s",
                           (exact_key(scope, question),)).fetchone()
    return row[0] if row else None


def put_exact(scope: str, question: str, response: dict) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO answer_cache (cache_key, question, response) VALUES (%s, %s, %s) "
            "ON CONFLICT (cache_key) DO UPDATE SET response = EXCLUDED.response, created_at = NOW()",
            (exact_key(scope, question), question, Jsonb(response)),
        )


def get_semantic(scope: str, embedding: list[float]) -> tuple[dict, float] | None:
    vector = db.vector_literal(embedding)
    with db.connect() as conn:
        row = conn.execute(
            "SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
            "WHERE scope = %s ORDER BY embedding <=> %s::vector LIMIT 1",
            (vector, scope, vector),
        ).fetchone()
    if row and row[1] >= config.SEMANTIC_CACHE_THRESHOLD:
        return row[0], float(row[1])
    return None


def put_semantic(scope: str, question: str, embedding: list[float], response: dict) -> None:
    with db.connect() as conn:
        conn.execute(
            "INSERT INTO semantic_cache (scope, question, embedding, response) VALUES (%s, %s, %s::vector, %s)",
            (scope, question, db.vector_literal(embedding), Jsonb(response)),
        )
