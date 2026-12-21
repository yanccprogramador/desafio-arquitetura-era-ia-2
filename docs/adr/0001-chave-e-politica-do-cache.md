# 0001. Escopar o cache por empresa e deixar perguntas pessoais fora dele

- Status: aceita
- Data: 2026-12-21
- Nível: solução

## Contexto

INC-01: a chave era só a pergunta, e a Boreal recebeu o vale-refeição da Estrela por `semantic_cache`. INC-02: a resposta com o saldo de um colaborador foi gravada no cache e servida a outro, inclusive depois de o RH mudar o saldo. Medido no `provider-fake`: "Quantos dias de férias eu tenho?" e "Quantos dias de férias tenho?" geram vetores idênticos.

## Opções consideradas

1. Escopo na chave (empresa, versão do índice, versão do prompt, modelo, dia) e pergunta pessoal sem leitura nem gravação.
2. Para pergunta pessoal, chave por colaborador e hash dos dados do RH.
3. Desligar o cache semântico (proibido pelas restrições, e devolve o custo).

## Decisão

Opção 1. `scope = sha256(empresa, versão do índice, versão do prompt, modelo, data em BRT)`. A chave exata é `scope` + pergunta normalizada; a consulta semântica filtra `WHERE scope = …` antes de ordenar por distância. Se `hr.is_personal` for verdadeiro, o cache não é lido nem gravado; barrar a leitura também é necessário, por causa dos vetores idênticos.

A opção 2 foi rejeitada: a taxa de acerto seria baixa e a consulta ao RH continuaria obrigatória.

## Consequências

- Colaboradores da mesma empresa continuam compartilhando respostas sobre política, sem chamar o modelo.
- As respostas expiram na virada do dia, porque o modelo recebe a data e a resposta pode depender dela.
- Toda pergunta com "eu", "meu" ou "minha" paga uma chamada, mesmo quando é sobre política.
- Limite herdado: uma pergunta pessoal sem esses pronomes não busca dados do RH; a resposta sai só dos documentos e por isso é segura de compartilhar.
- O schema de `semantic_cache` ganhou a coluna `scope`: exige volume limpo.

## Evidência

- INC-01: `inc01-vr-boreal-depois-da-estrela`, `inc01-va-estrela-depois-da-boreal`.
- INC-02: `inc02-saldo-de-cada-colaborador`, `inc02-saldo-alterado-no-rh`.
- Reaproveitamento preservado: `reg-cache-exato-mesma-empresa`, `reg-cache-semantico-mesma-empresa` (`origin` de cache e nenhuma chamada `answer`).
