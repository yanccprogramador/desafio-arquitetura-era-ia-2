# 0003. Deixar o system prompt estável e mandar data e hora na mensagem do usuário

- Status: aceita
- Data: 2026-12-21
- Nível: software

## Contexto

INC-04: desde 12/08 a primeira linha do system prompt era a data e a hora. O cache do provider é por prefixo, então nenhuma chamada reaproveitava nada (`cached_tokens: 0`), embora o manual tenha cerca de 1.440 tokens, acima do mínimo de 1.024.

## Opções consideradas

1. Data e hora na mensagem `user`, entre `QUESTION:` e `CONTEXT:`.
2. Segunda mensagem `system`, depois do manual.
3. Arredondar a hora (ainda quebraria o prefixo a cada intervalo).

## Decisão

Opção 1. O system prompt passa a ser só o manual, e tudo que varia por requisição fica na mensagem `user`. A opção 2 também funcionaria.

## Consequências

- A feature de 12/08 continua: o modelo recebe a data e a hora em toda chamada.
- Qualquer texto variável colocado antes do fim do manual reintroduz o incidente; o gate pega.

## Evidência

INC-04: `inc04-prefixo-no-cache-do-provider`. Em execução local, a segunda chamada teve `cached_tokens: 1408` de 1.642, e o custo caiu de US$ 0,00446 para US$ 0,00135.
