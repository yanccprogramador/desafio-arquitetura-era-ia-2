# INC-06: CPF e salário na telemetria

Relato: [incidents/INC-06-dados-pessoais-na-telemetria.md](../../incidents/INC-06-dados-pessoais-na-telemetria.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
ask tok-ana "Quantos dias de férias eu tenho?"
sleep 3
curl -s "localhost:16686/api/traces?service=vereda-assistant&limit=50" | grep -oE '[0-9]{3}\.[0-9]{3}\.[0-9]{3}-[0-9]{2}|R\$ 4\.850,00' | sort | uniq -c
```

## O que foi observado

- O trace tem um único span, `ask`, com `app.question`, `app.answer` e `app.prompt`.
- `app.prompt` contém `CPF: 418.273.905-61` e `Salário: R$ 4.850,00`.
- A aplicação está com `APP_ENV=production`.

## Causa

`app/assistant/main.py` grava o conteúdo como atributo em qualquer ambiente, e `app/assistant/telemetry.py` exporta direto para o Jaeger, sem ponto de redação.

```python
span.set_attribute("app.question", question)
...
span.set_attribute("app.prompt", messages[1]["content"])
span.set_attribute("app.answer", answer)
```

## Correção e cobertura

- ADR: [0005-politica-de-telemetria](../adr/0005-politica-de-telemetria.md)
- Itens da suíte: `inc06-dado-pessoal-fora-do-jaeger`, `inc06-conteudo-fora-do-trace-em-production`
