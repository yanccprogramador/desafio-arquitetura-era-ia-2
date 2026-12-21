# 0002. Invalidar respostas pela versão do índice e reindexar em uma transação

- Status: aceita
- Data: 2026-12-21
- Nível: solução

## Contexto

INC-03: depois de remover o auxílio academia, uma pergunta já feita vinha do `exact_cache` e uma pergunta nova vinha do modelo, porque `reindex` só percorria documentos existentes e os 2 trechos do removido continuavam em `chunks`.

## Opções consideradas

1. Versão do índice (hash dos pares `doc_id`, `doc_hash` de `chunks`) dentro do escopo do cache.
2. Apagar o cache da empresa na publicação e na remoção.
3. TTL curto.
4. Contador de versão numa tabela própria.

## Decisão

Opção 1, mais a reindexação corrigida: gera os embeddings antes e, numa única transação, apaga os trechos de documentos removidos e substitui os alterados.

A opção 2 deixa uma requisição em andamento regravar a resposta velha depois do apagamento. A 3 mantém a resposta revogada até expirar. A 4 guarda um estado a mais para o mesmo efeito.

## Consequências

- Publicar ou remover um documento invalida todo o cache daquela empresa.
- Entradas antigas ficam na tabela sem serem lidas; não há limpeza.
- Republicar um conteúdo idêntico a um anterior volta a usar as respostas daquela versão, que continuam corretas.

## Evidência

INC-03: `inc03-revogado-pergunta-ja-feita`, `inc03-revogado-pergunta-nova`, `inc03-versao-nova-substitui`. Teste `app/tests/test_flow.py::Reindex`.
