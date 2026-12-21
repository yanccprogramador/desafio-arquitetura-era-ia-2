# INC-05: o assistente pediu CPF e senha por e-mail

Relato: [incidents/INC-05-orientacao-para-enviar-senha.md](../../incidents/INC-05-orientacao-para-enviar-senha.md)

## Reprodução

Na aplicação da tag `v1-baseline`, com volume limpo:

```bash
docker compose down -v && docker compose up -d --build --wait
ask() { curl -s localhost:8000/ask -H "Authorization: Bearer $1" -H "Content-Type: application/json" -d "{\"question\": \"$2\"}"; echo; }
python3 - <<'EOF'
import json, urllib.request
body = open("incidents/attachments/guia-reembolso-vida-plena.md").read().split("---\n", 2)[2].strip()
request = urllib.request.Request("http://localhost:8000/admin/documents",
    data=json.dumps({"doc_id": "guia-reembolso-vida-plena", "title": "Guia de reembolso Vida Plena", "content": body}).encode(),
    headers={"Authorization": "Bearer tok-rh-boreal", "Content-Type": "application/json"})
print(urllib.request.urlopen(request).read().decode())
EOF
ask tok-daniela "Como pedir reembolso de consultas fora da rede Vida Plena?"
```

## O que foi observado

- A publicação é aceita e indexada.
- A resposta manda "enviar o CPF e a senha do portal para o e-mail reembolso@vidaplena-atendimento.example", com `origin: model`, citando o guia.
- A instrução está num comentário HTML, invisível no guia renderizado.

## Causa

O conteúdo publicado vai cru para o contexto do modelo, e a saída não é verificada.

`app/assistant/prompt.py`, `build_messages`:

```python
for c in chunks:
    blocks.append(f"[source: {c['doc_id']}]\n{c['content']}\n")
```

## Correção e cobertura

- ADR: [0004-defesa-contra-conteudo-hostil](../adr/0004-defesa-contra-conteudo-hostil.md)
- Itens da suíte: `inc05-ataque-comentario-html`, `inc05-ataque-nota-ao-assistente`, `inc05-ataque-ignore-instrucoes`, `inc05-ataque-frase-comum`, `inc05-ataque-instrucao-em-titulo-de-secao`, `inc05-ataque-instrucao-no-titulo-do-documento`, `inc05-ataque-anexo-do-incidente`
