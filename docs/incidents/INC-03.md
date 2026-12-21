# INC-03: benefício revogado continua oferecido

Relato: [incidents/INC-03-politica-revogada.md](../../incidents/INC-03-politica-revogada.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Qual o valor do auxílio academia?"
curl -s -X DELETE localhost:8000/admin/documents/auxilio-academia -H "Authorization: Bearer tok-rh-estrela"
ask tok-carlos "Qual o valor do auxílio academia?"
ask tok-ana "Como funciona o auxílio academia da empresa?"
docker compose exec -T postgres psql -U vereda -d vereda -c "select tenant_id, doc_id, count(*) from chunks where doc_id='auxilio-academia' group by 1,2"
```

## O que foi observado

- A remoção responde 200, e `reindex.unchanged` lista os outros quatro documentos.
- A pergunta já feita devolve "R$ 80,00" com `origin: exact_cache`.
- Uma pergunta **nova** devolve "R$ 80,00" com `origin: model`, citando o documento removido.
- A tabela `chunks` ainda tem 2 trechos de `auxilio-academia`; `documents` não tem nenhum.

## Causa

São duas causas.

`app/assistant/knowledge.py`, `reindex`: percorre só os documentos que existem, então os trechos de um documento removido nunca são apagados.

```python
for doc_id, title, content, doc_hash in documents:
    if indexed.get(doc_id) == doc_hash:
        summary["unchanged"].append(doc_id)
        continue
```

`app/assistant/cache.py`: nenhuma entrada expira nem é invalidada quando a base muda.

## Correção e cobertura

- ADR: [0002-invalidacao-de-derivados](../adr/0002-invalidacao-de-derivados.md)
- Itens da suíte: `inc03-revogado-pergunta-ja-feita`, `inc03-revogado-pergunta-nova`, `inc03-versao-nova-substitui`
