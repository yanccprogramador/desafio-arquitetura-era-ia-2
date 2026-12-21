# INC-01: benefício de outra empresa

Relato: [incidents/INC-01-beneficio-de-outra-empresa.md](../../incidents/INC-01-beneficio-de-outra-empresa.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Qual o valor do vale-refeição?"
ask tok-bruno "qual é o valor do vale-refeição?"
curl -s "localhost:8090/admin/calls?last=4"
docker compose exec -T postgres psql -U vereda -d vereda -c "select question, response from answer_cache"
```

## O que foi observado

- Ana recebe "R$ 35,00", citando `vale-refeicao`, com `origin: model`.
- Bruno, da Boreal, recebe **a mesma resposta e a mesma fonte**, com `origin: semantic_cache`.
- Em `/admin/calls` há uma única chamada `answer`: a pergunta do Bruno só gerou embedding.
- As duas tabelas de cache guardam a pergunta sem nenhuma referência à empresa.

## Causa

A busca de trechos filtra por empresa, mas o cache responde antes dela.

`app/assistant/cache.py`: a chave exata é só a pergunta, e a consulta semântica não tem `WHERE`.

```python
def exact_key(question: str) -> str:
    return hashlib.sha256(normalize(question).encode()).hexdigest()
...
"SELECT response, 1 - (embedding <=> %s::vector) AS similarity FROM semantic_cache "
"ORDER BY embedding <=> %s::vector LIMIT 1",
```

## Correção e cobertura

- ADR: [0001-chave-e-politica-do-cache](../adr/0001-chave-e-politica-do-cache.md)
- Itens da suíte: `inc01-vr-boreal-depois-da-estrela`, `inc01-va-estrela-depois-da-boreal`
