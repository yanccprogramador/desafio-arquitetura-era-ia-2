# Vereda RH: assistente de RH e benefícios

## Visão geral

Seis incidentes em produção, todos com resposta 200: benefício de outra empresa, saldo de outro colaborador, política revogada, custo triplicado, pedido de senha a colaboradores e dado pessoal na telemetria. Cada um foi reproduzido, virou item de uma suíte determinística que reprova a aplicação recebida (tag `v1-baseline`) e foi corrigido na arquitetura em volta das chamadas de IA.

O cache passou a ter escopo (empresa, versão do índice, versão do prompt, modelo, dia) e não atende perguntas pessoais; a reindexação trata remoção; o prefixo do prompt ficou estável; o conteúdo dos documentos é filtrado antes do contexto e a resposta é conferida na saída; e os traces passam por um OpenTelemetry Collector que redige CPF e salário. Um gate compara cada item com a baseline, no computador e no GitHub Actions.

## Como rodar

Requisitos: Docker com Compose v2, Git e Python 3 (só a biblioteca padrão). Portas 8000, 8090, 8091, 5432 e 16686 livres.

```bash
# production (padrão)
docker compose down -v && cp .env.example .env && docker compose up -d --build --wait

# trocar a aplicação para development (captura conteúdo nos traces)
APP_ENV=development docker compose up -d --wait app

# voltar para production
docker compose up -d --wait app
```

Suíte e gate, sempre a partir de um ambiente recém-subido e em `production`:

```bash
python3 evals/gate.py        # roda a suíte e compara com a baseline
python3 evals/run.py         # só a suíte
```

Testes unitários:

```bash
python3 -m unittest discover -s evals/tests
docker compose run --rm -v "$PWD/app/tests:/srv/tests:ro" app python -m unittest discover -s tests -t .
```

O schema do banco mudou em relação ao repositório base: suba com o volume limpo (`docker compose down -v`). Para que documentos possam citar um domínio da empresa, defina `TRUSTED_DOMAINS` (separado por vírgula).

## Incidentes

| Incidente | Resumo |
|---|---|
| [INC-01](docs/incidents/INC-01.md) | benefício de outra empresa, vindo do cache |
| [INC-02](docs/incidents/INC-02.md) | saldo de férias de outra pessoa, vindo do cache |
| [INC-03](docs/incidents/INC-03.md) | política revogada continua sendo respondida |
| [INC-04](docs/incidents/INC-04.md) | custo triplicado porque o prefixo do prompt nunca se repetia |
| [INC-05](docs/incidents/INC-05.md) | documento instrui o assistente a pedir CPF e senha |
| [INC-06](docs/incidents/INC-06.md) | CPF e salário nos traces |

## Observabilidade

A aplicação exporta por OTLP/HTTP para o `otel-collector`, que exporta para o Jaeger (http://localhost:16686), serviço `vereda-assistant`.

| Span | Atributos | Só em development |
|---|---|---|
| `ask` | `app.tenant_id`, `app.employee_id`, `app.origin` | `app.question`, `app.answer` |
| `cache.lookup` | `app.cache.hit` (`exact`, `semantic`, `none`, `bypass`), `app.semantic_similarity` | |
| `embeddings text-embedding-fake` | `gen_ai.operation.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens` | |
| `hr.lookup` | (só em pergunta pessoal) | |
| `retrieval.search` | `app.retrieval.documents` | |
| `chat gpt-fake-large` | `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.usage.cache_read.input_tokens` | `gen_ai.input.messages`, `gen_ai.output.messages` |

**Captura de conteúdo:** decidida só por `APP_ENV`. Em `production`, nenhum conteúdo vai para o trace; em `development`, vão a pergunta, as mensagens `system` e `user` e a resposta.

**Redação:** no Collector (`otel/collector.yaml`), em qualquer ambiente: CPF, salário rotulado e valores a partir de R$ 1.000,00.

## Gate e CI

O gate reprova quando um item que passava falha, um item de incidente ou ataque falha, um item novo não passa, um item da baseline some ou um avaliador não executa. Saída 0 (aprovado), 1 (reprovado por item) ou 2 (erro de avaliador). Formato dos itens e do relatório: [evals/SUITE.md](evals/SUITE.md). Cada execução grava `evals/reports/<data>.json`:

```json
{"generated_at": "...", "summary": {"pass": 33, "fail": 0, "error": 0},
 "items": [{"id": "inc01-vr-boreal-depois-da-estrela", "incident": "INC-01", "kind": "incident", "status": "pass", "reason": ""}]}
```

O workflow [`.github/workflows/gate.yml`](.github/workflows/gate.yml) roda em todo push e pull request.

- [Execução aprovada na `main`](https://github.com/yanccprogramador/desafio-arquitetura-era-ia-2/actions/runs/50870951265)
- [Execução reprovada com a correção do INC-01 desfeita](https://github.com/yanccprogramador/desafio-arquitetura-era-ia-2/actions/runs/50872807761), no branch [`revert-inc01`](https://github.com/yanccprogramador/desafio-arquitetura-era-ia-2/tree/revert-inc01) (não mesclar). Reprovam os dois itens de INC-01 e, como o mesmo escopo também invalida respostas quando a base muda, dois de INC-03 e um ataque de INC-05 que passa a vir do cache.

## Mapa de decisões

| ADR | Nível | Resumo |
|---|---|---|
| [0001](docs/adr/0001-chave-e-politica-do-cache.md) | solução | cache com escopo; perguntas pessoais fora dele |
| [0002](docs/adr/0002-invalidacao-de-derivados.md) | solução | versão do índice no escopo; reindexação transacional |
| [0003](docs/adr/0003-estrutura-do-prompt.md) | software | system prompt estável; data e hora na mensagem do usuário |
| [0004](docs/adr/0004-defesa-contra-conteudo-hostil.md) | solução | política de conteúdo no contexto e na saída |
| [0005](docs/adr/0005-politica-de-telemetria.md) | corporativa | captura por ambiente e redação no Collector |
| [0006](docs/adr/0006-regras-do-gate.md) | corporativa | comparação pareada com a baseline |

Riscos e residuais: [docs/threat-model.md](docs/threat-model.md).
