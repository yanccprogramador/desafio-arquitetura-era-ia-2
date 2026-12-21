# 0005. Capturar conteúdo só em development e redigir dado pessoal no Collector

- Status: aceita
- Data: 2026-12-21
- Nível: corporativa

## Contexto

INC-06: CPF e salário apareciam nos traces de produção, que todo o time de engenharia acessa. O suporte precisa ver o que o assistente recebeu; o DPO precisa que esses dados não se espalhem.

## Opções consideradas

1. Captura por ambiente na aplicação e redação no Collector.
2. Redação só na aplicação.
3. Nunca capturar conteúdo (o suporte perde a investigação).

## Decisão

Opção 1. `APP_ENV=development` é a única chave de captura: pergunta, mensagens e resposta. Em `production` nada disso é gravado, nem mensagens de exceção em spans. A aplicação exporta só para o Collector, que redige CPF, salário rotulado e valores em reais a partir de R$ 1.000,00 em atributos e eventos, em qualquer ambiente.

A aplicação decide o que capturar; o Collector é a última barreira, inclusive contra uma captura feita por engano amanhã. Por isso a redação não é duplicada na aplicação.

## Consequências

- Valores de política a partir de R$ 1.000 também saem redigidos. Os atuais vão até R$ 900,00. Redigir só o rótulo "Salário:" não bastaria, porque a resposta pode repetir o valor sem ele.
- Nome do colaborador não é redigido.
- Em `development`, o conteúdo trafega da aplicação ao Collector sem redação, dentro da rede do compose.
- Se o Collector cair, os traces se perdem; o assistente continua respondendo.
- Vale para qualquer sistema com IA da empresa: captura decidida por ambiente e redação no Collector.

## Evidência

INC-06: `inc06-dado-pessoal-fora-do-jaeger`, `inc06-conteudo-fora-do-trace-em-production`; estrutura dos spans: `obs-spans-por-etapa`. Configuração em `otel/collector.yaml`.
