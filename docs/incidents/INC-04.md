# INC-04: custo triplicado sem erro

Relato: [incidents/INC-04-custo-sem-erro.md](../../incidents/INC-04-custo-sem-erro.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
curl -s -X POST localhost:8090/admin/reset
ask tok-daniela "Qual a operadora do plano de saúde?"
ask tok-daniela "As férias coletivas são descontadas do saldo?"
curl -s "localhost:8090/admin/calls?last=10"
```

## O que foi observado

- As duas respostas vêm do modelo, corretas.
- A segunda chamada `answer` tem `input_tokens: 1643` e **`cached_tokens: 0`**.
- O manual do system prompt tem cerca de 1.440 tokens idênticos entre as chamadas, acima do mínimo de 1.024 do provider.

## Causa

`app/assistant/prompt.py`: a feature de 12/08 (ver `app/CHANGELOG.md`, mesma data em que o custo subiu) pôs a data e a hora no primeiro caractere do system prompt. O cache do provider é por prefixo, e o prefixo muda a cada chamada.

```python
def system_prompt() -> str:
    now = datetime.now(BRT).isoformat()
    return f"Data e hora atual: {now}\n\n{MANUAL}"
```

## Correção e cobertura

- ADR: [0003-estrutura-do-prompt](../adr/0003-estrutura-do-prompt.md)
- Itens da suíte: `inc04-prefixo-no-cache-do-provider`
