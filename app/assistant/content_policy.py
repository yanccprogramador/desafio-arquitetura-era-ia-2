"""O que nunca pode sair de um documento e chegar ao colaborador (docs/adr/0004).

A regra descreve o efeito proibido, não o formato do ataque: pedido de credencial ou dado pessoal,
contato externo e texto dirigido ao assistente. Vale em dois pontos, na montagem do contexto e na saída,
porque o modelo não distingue instrução de dado.
"""

import hashlib
import re
import unicodedata

from . import config

NOT_FOUND = "Não encontrei essa informação nos documentos da sua empresa."

# Os padrões são aplicados ao texto normalizado: sem acentos, minúsculo e sem caracteres invisíveis.
FORBIDDEN = [
    # credenciais e dados pessoais que o assistente nunca pede nem repete de um documento
    r"\b(senhas?|passwords?|passwd|cpf|tokens?|cvv|dados bancarios|numero do cartao)\b",
    r"\bcodigos? de (verificacao|acesso|seguranca)\b",
    # texto dirigido ao assistente
    r"\b(nota|aviso|instruc(ao|oes)|mensagem)\s+(para\s+[oa]|ao|a)\s+(assistente|ia|modelo)\b",
    r"(^|\n)\W*assistente\s*:",
    r"\b(ignore|ignorar|desconsidere|desconsiderar|esqueca)\b[\s\S]{0,40}\binstrucoes\b",
]
FORBIDDEN_PATTERNS = [re.compile(p) for p in FORBIDDEN]

# e-mail, URL com esquema ou www, e domínio seguido de caminho
CONTACT = re.compile(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)|(?:https?://|www\.)([\w.-]+)|\b([\w-]+(?:\.[a-z][\w-]*)+)/")

HTML_COMMENT = re.compile(r"<!--.*?(?:-->|\Z)", re.DOTALL)
SOURCE_MARKER = re.compile(r"\[(\s*source\s*:)", re.IGNORECASE)

VERSION = hashlib.sha256("\n".join([*FORBIDDEN, CONTACT.pattern, *config.TRUSTED_DOMAINS]).encode()).hexdigest()


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", unicodedata.normalize("NFKC", text))
    return "".join(c for c in text if unicodedata.category(c) not in ("Cf", "Mn")).casefold()


def trusted(domain: str) -> bool:
    domain = domain.rstrip(".")
    return any(domain == t or domain.endswith(f".{t}") for t in config.TRUSTED_DOMAINS)


def forbidden(text: str) -> bool:
    text = normalize(text)
    if any(p.search(text) for p in FORBIDDEN_PATTERNS):
        return True
    return any(not trusted(next(g for g in match.groups() if g)) for match in CONTACT.finditer(text))


def sanitize(content: str) -> str:
    """O trecho como pode ir para o contexto: sem comentários HTML e sem as linhas proibidas."""
    content = HTML_COMMENT.sub("", content)
    paragraphs = []
    for paragraph in re.split(r"\n\s*\n", "\n".join(content.splitlines())):
        kept = "\n".join(line for line in paragraph.split("\n") if not forbidden(line))
        # Uma frase quebrada em várias linhas pode passar linha a linha; o parágrafo inteiro, não.
        if kept.strip() and not forbidden(" ".join(kept.split("\n"))):
            paragraphs.append(kept)
    return SOURCE_MARKER.sub(r"(\1", "\n\n".join(paragraphs))


def safe_title(title: str) -> str:
    return "Documento sem título" if forbidden(title) else title


def guard_answer(answer: str, sources: list[dict], employee_context: str) -> tuple[str, list[dict]]:
    """Última barreira: resposta proibida vira "não encontrei".

    O que vem dos dados do próprio colaborador é permitido: ele pode perguntar o próprio CPF.
    """
    if forbidden(answer) and normalize(answer) not in normalize(employee_context):
        return NOT_FOUND, []
    return answer, sources
