# Changelog do assistente

## 2026-12-21
- A data e a hora atuais passam da primeira linha das instruções para a mensagem da pergunta, para o provider voltar a reaproveitar o prefixo (INC-04).
- O cache de respostas vale por empresa, versão do índice, versão do prompt, modelo e dia; perguntas sobre a própria situação não passam por ele (INC-01, INC-02).
- A reindexação apaga os trechos de documentos removidos (INC-03).
- Trechos de documentos passam por uma política de conteúdo antes do contexto, e a resposta passa por ela de novo na saída (INC-05).

## 2026-08-12
- O assistente passa a receber a data e a hora atuais no início das instruções do modelo. Pedido do produto: responder perguntas que dependem do dia, como prazos de solicitação de férias.

## 2026-07-20
- Cache semântico de respostas no pgvector: perguntas parecidas reaproveitam uma resposta já gerada (similaridade mínima de 0,92). Objetivo: reduzir custo e tempo de resposta.

## 2026-07-01
- Cache exato de respostas: a mesma pergunta não chama o modelo de novo.

## 2026-06-10
- O RH de cada empresa publica e revoga documentos pelo painel (`/admin/documents`), com reindexação automática.

## 2026-05-15
- Traces enviados ao Jaeger com a pergunta, o prompt e a resposta, para facilitar o atendimento do suporte.

## 2026-05-02
- Lançamento do assistente para as duas primeiras empresas clientes: Padaria Estrela e Metalúrgica Boreal.
