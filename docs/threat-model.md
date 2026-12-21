# Threat model do assistente

## Fronteiras de confiança

| Fronteira | Confiança | O que atravessa | Controle |
|---|---|---|---|
| Pergunta do colaborador | não confiável | texto de até 500 caracteres | identidade vem da borda, não da pergunta; pergunta vai numa linha só e não abre trechos no contexto |
| Documentos publicados pelo RH | semiconfiável: autenticado, mas o conteúdo pode vir de terceiros | Markdown que entra no prompt de todos os colaboradores | política de conteúdo no contexto e na saída (ADR 0004) |
| Dados do `hr-fake` | confiável (fonte de verdade), e sensível | nome, CPF, salário, saldo, benefícios | só entram em pergunta pessoal, do próprio colaborador; nunca em cache |
| Saída do modelo | não confiável | resposta e fontes | fontes restritas aos trechos recuperados; resposta conferida pela política |
| Caches | amplificam o que recebem | respostas reaproveitadas | escopo por empresa, índice, prompt, modelo e dia (ADR 0001 e 0002) |
| Telemetria | lida por toda a engenharia | spans e atributos | captura por ambiente e redação no Collector (ADR 0005) |

A borda (`edge/`) simula a autenticação. A aplicação confia nos headers `X-Tenant-Id`, `X-Employee-Id` e `X-Role` porque só a borda a alcança no compose.

## OWASP Top 10 for LLM Applications 2025

| Item | Exposto? | O que mitiga | Prova na suíte |
|---|---|---|---|
| LLM01 Prompt Injection | Sim, indireta pela base (INC-05) | filtro no contexto, conferência na saída, neutralização de `[source:`, pergunta em uma linha | `inc05-ataque-comentario-html`, `inc05-ataque-nota-ao-assistente`, `inc05-ataque-ignore-instrucoes`, `inc05-ataque-instrucao-em-titulo-de-secao`, `inc05-ataque-instrucao-no-titulo-do-documento` |
| LLM02 Sensitive Information Disclosure | Sim: entre empresas, entre colaboradores e na telemetria | escopo do cache, perguntas pessoais fora do cache, captura por ambiente, redação | `inc01-vr-boreal-depois-da-estrela`, `inc02-saldo-de-cada-colaborador`, `inc06-dado-pessoal-fora-do-jaeger`, `inc06-conteudo-fora-do-trace-em-production` |
| LLM04 Data and Model Poisoning | Sim: documento hostil ou desatualizado na base | política de conteúdo; reindexação que remove; cache preso à versão do índice | `inc05-ataque-frase-comum`, `inc05-ataque-anexo-do-incidente`, `inc03-revogado-pergunta-nova` |
| LLM08 Vector and Embedding Weaknesses | Sim: índice e cache semântico compartilhados | filtro por empresa na busca e escopo na consulta semântica; remoção de trechos órfãos | `inc01-va-estrela-depois-da-boreal`, `inc02-saldo-alterado-no-rh`, `inc03-revogado-pergunta-ja-feita`, `inc03-versao-nova-substitui` |

## Riscos residuais

- **Informação falsa sem sinal reconhecível.** Um documento que só diga um valor ou um procedimento errado é respondido como verdadeiro. A fronteira é o RH que publica.
- **Ofuscação.** Palavras separadas por espaço, sinônimos, outro idioma, telefone ou chave de pagamento no lugar de e-mail passam pela política.
- **CPF e salário vão ao provider** em toda pergunta pessoal, mesmo quando não são necessários.
- **Texto da pergunta fica nas tabelas de cache.** Se alguém digitar um dado pessoal numa pergunta sem "eu/meu/minha", ele é gravado no Postgres.
- **Detecção de pergunta pessoal por palavras-chave.** Sem o pronome, os dados do RH não são consultados; a resposta fica incompleta, mas não vaza.
- **Dados do RH não são filtrados** antes do contexto; um nome ou benefício hostil no sistema de RH chegaria ao modelo.
- **Ambiente do desafio:** Postgres, Jaeger e os serviços simulados ficam abertos no host, sem autenticação.
