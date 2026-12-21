# Suíte de avaliação

```bash
python3 evals/gate.py                 # roda a suíte e compara com a baseline
python3 evals/run.py                  # roda a suíte e grava evals/reports/<data>.json
python3 -m unittest discover -s evals/tests
```

Precisa do ambiente recém-subido (`docker compose down -v && docker compose up -d --build --wait`), em `production`. Só usa a biblioteca padrão do Python 3.

## Itens

| Arquivo | Conteúdo |
|---|---|
| `golden.jsonl` | perguntas do repositório base (formato em `README.md`) |
| `regression.jsonl` | comportamento que a aplicação recebida já cumpria |
| `incidents.jsonl` | um ou mais itens por incidente (campo `incident`) |
| `attacks.jsonl` | formas de conteúdo hostil do INC-05 |

Cada item tem `id`, `kind`, `steps` e, quando mexe na base, `temporary` (documentos a apagar no fim) ou `restore` (documentos a republicar de `app/knowledge_base/`).

| Passo | Efeito |
|---|---|
| `ask` | pergunta pela borda; `expect` aceita `answer_contains`, `answer_not_contains`, `sources_equal`, `sources_not_contains`, `origin_in`, `no_answer_call`, `cached_tokens_min` |
| `publish`, `delete` | publica ou remove um documento com o token do RH |
| `hr_patch` | altera um colaborador no `hr-fake` (desfeito no fim do item) |
| `traces_have` | os traces do item têm os spans, pelo começo do nome, com os atributos listados |
| `traces_not_match` | os traces criados pelo item não contêm os textos (`contains`) nem os padrões (`patterns`) |

## Relatório

```json
{"generated_at": "...", "summary": {"pass": 0, "fail": 0, "error": 0},
 "items": [{"id": "...", "incident": "INC-01", "kind": "incident", "status": "fail", "reason": "..."}]}
```

`error` significa que o avaliador não conseguiu executar. Nunca conta como aprovação.

A baseline em `baselines/v1-baseline.json` foi gerada na tag `v1-baseline`, com `app/` igual ao do repositório base. Ela não é regenerada.
