"""
Motor de classificação de gaps por palavras-chave.

Aplica a coluna `RESPOSTA LITERAL` e devolve um status:
    🔴 CRITICO  — falha de processo/acesso/conhecimento
    🟡 CONFUSO  — comunicação ruim, informação distorcida
    🟢 CLARO    — default (filtrado da UI principal)

Match é tolerante: lowercase + sem acentos. Então 'Não Sabia' e 'nao sabia'
ambos disparam a keyword 'não sabia'.
"""

from __future__ import annotations

import unicodedata
from dataclasses import dataclass
from typing import Literal

GapStatus = Literal["CRITICO", "CONFUSO", "CLARO"]

KEYWORDS_CRITICO: tuple[str, ...] = (
    "não sabia",
    "nao sabia",
    "travou",
    "falha",
    "sem acesso",
    "derrubar as contas",
    "derrubar a conta",
)

KEYWORDS_CONFUSO: tuple[str, ...] = (
    "telefone sem fio",
    "falta de contexto",
    "pela metade",
    "informações cruzadas",
    "informacoes cruzadas",
    "terceiros",
)

STATUS_META: dict[GapStatus, dict[str, str]] = {
    "CRITICO": {"emoji": "🔴", "label": "Crítico", "color": "#ff4d6d"},
    "CONFUSO": {"emoji": "🟡", "label": "Confuso", "color": "#f5a524"},
    "CLARO": {"emoji": "🟢", "label": "Claro", "color": "#22c55e"},
}


@dataclass(frozen=True)
class Classification:
    status: GapStatus
    matched_keywords: tuple[str, ...]


def _normalize(text: str) -> str:
    """Lowercase + remove acentos (NFD)."""
    if not text:
        return ""
    nfd = unicodedata.normalize("NFD", str(text))
    no_accents = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return no_accents.lower().strip()


def _matches(text: str, keywords: tuple[str, ...]) -> tuple[str, ...]:
    norm = _normalize(text)
    return tuple(kw for kw in keywords if _normalize(kw) in norm)


def classify(resposta_literal: str) -> Classification:
    """Classifica uma resposta literal."""
    if not resposta_literal or not str(resposta_literal).strip():
        return Classification(status="CLARO", matched_keywords=())

    crit = _matches(resposta_literal, KEYWORDS_CRITICO)
    if crit:
        return Classification(status="CRITICO", matched_keywords=crit)

    conf = _matches(resposta_literal, KEYWORDS_CONFUSO)
    if conf:
        return Classification(status="CONFUSO", matched_keywords=conf)

    return Classification(status="CLARO", matched_keywords=())
