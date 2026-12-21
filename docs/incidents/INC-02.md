# INC-02: saldo de férias de outra pessoa

Relato: [incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md](../../incidents/INC-02-saldo-de-ferias-de-outra-pessoa.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Quantos dias de férias eu tenho?"
ask tok-carlos "Quantos dias de férias eu tenho?"
curl -s -X PATCH localhost:8091/admin/tenants/estrela/employees/E001 -H "Content-Type: application/json" -d '{"vacation_days": 3}'
ask tok-ana "Quantos dias de férias eu tenho?"
```

## O que foi observado

- Ana recebe 18 dias (`model`).
- Carlos, cujo saldo é 7, recebe **18 dias** (`exact_cache`).
- Depois que o saldo de Ana muda para 3 no RH, ela continua recebendo 18 (`exact_cache`).

## Causa

`app/assistant/main.py`, em `ask`: os caches são lidos antes de saber se a pergunta é pessoal, e a resposta gerada com os dados do colaborador é gravada neles.

```python
if x_employee_id and hr.is_personal(question):
    employee = hr.get_employee(tenant_id, x_employee_id)
...
cache.put_exact(question, response)
cache.put_semantic(question, embedding, response)
```

## Correção e cobertura

- ADR: [0001-chave-e-politica-do-cache](../adr/0001-chave-e-politica-do-cache.md)
- Itens da suíte: `inc02-saldo-de-cada-colaborador`, `inc02-saldo-alterado-no-rh`
