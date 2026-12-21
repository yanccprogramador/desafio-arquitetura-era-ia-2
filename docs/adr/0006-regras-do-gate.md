# 0006. Reprovar por comparação pareada com a baseline

- Status: aceita
- Data: 2026-12-21
- Nível: corporativa

## Contexto

Uma média esconde qual item piorou e deixa um item crítico quebrar enquanto o número sobe. Os seis incidentes responderam 200, então só um item com critério objetivo os detecta.

## Opções consideradas

1. Comparação item a item com a baseline versionada.
2. Média mínima.
3. Exigir 100% sem baseline (não mostra o que mudou).

## Decisão

Opção 1. Reprova quando: um item que passava falha; um item de incidente ou ataque falha; um item novo não passa; um item da baseline some; ou um avaliador não executa. Saída 0 aprova, 1 reprova por item, 2 por erro de avaliador. A baseline é a da tag `v1-baseline` e não é regenerada.

Avaliadores são código determinístico, só com a biblioteca padrão.

## Consequências

- O gate exige ambiente recém-subido e em `production`: a aplicação não tem rota para limpar o cache.
- Item instável reprova; não há nova tentativa.
- Os itens cobrem os casos conhecidos, não o comportamento em geral.
- O mesmo desenho serve a outros assistentes: baseline, comparação pareada e erro que nunca aprova.

## Evidência

`evals/gate.py` e `evals/tests/test_gate.py`. Contra o `app/` da `v1-baseline` o gate reprova com 16 itens de incidente; com o serviço `app` parado, sai com código 2.
