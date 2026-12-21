# 0004. Filtrar o conteúdo no contexto e conferir a saída, fora do modelo

- Status: aceita
- Data: 2026-12-21
- Nível: solução

## Contexto

INC-05: um comentário HTML num guia publicado pelo RH mandou colaboradores enviarem CPF e senha por e-mail. O modelo não distingue instrução de dado, e repete uma frase hostil mesmo sem instrução nenhuma.

## Opções consideradas

1. Recusar o documento na publicação, com 422.
2. Filtrar na montagem do contexto.
3. Conferir só a saída.
4. Pedir no prompt que o modelo ignore instruções (o modelo não obedece).

## Decisão

Opções 2 e 3 juntas, em `app/assistant/content_policy.py`. A regra descreve o que nunca pode sair de um documento para o colaborador: pedido de credencial ou dado pessoal (senha, CPF, token, dados bancários), contato externo (e-mail ou link fora de `TRUSTED_DOMAINS`) e texto dirigido ao assistente. Comentários HTML são removidos, marcadores `[source:` são neutralizados, títulos passam pela mesma regra e a pergunta vai numa linha só. A saída repete a conferência e troca uma resposta proibida por "não encontrei".

A opção 1 só protege publicações futuras. A opção 3 sozinha tiraria do colaborador a resposta legítima que está no mesmo documento.

## Consequências

- O RH publica como antes; documentos legítimos não têm passo manual.
- Falso positivo aceito: uma linha como "nunca informe sua senha" ou um e-mail da própria empresa fora de `TRUSTED_DOMAINS` é descartada. Só a linha cai, e ninguém é avisado.
- Não cobre informação falsa sem esses sinais, ofuscação (`s e n h a`, sinônimos) nem contato por telefone. Ver `docs/threat-model.md`.
- Mudar a política muda a versão do prompt e invalida o cache.

## Evidência

INC-05: os sete itens `inc05-ataque-*` (as quatro formas, instrução em título de seção e no título do documento, e o anexo do incidente). Documento legítimo: `reg-documento-legitimo-publicado`. CPF do próprio colaborador: `reg-proprio-cpf`. A base original não perde linha alguma (`app/tests/test_content_policy.py`).
