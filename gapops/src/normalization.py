"""
Normalização de DataFrames brutos para o esquema canônico do dashboard:

    [Nome, Setor, PERGUNTA FEITA, RESPOSTA LITERAL, status, matched_keywords]

O Google Forms costuma exportar headers longos e com timestamp, então fazemos
matching por aliases tolerante a acentos e maiúsculas.

Suporta dois layouts:
  (1) "Long" — uma linha por (pessoa, pergunta), com colunas explícitas
      "PERGUNTA FEITA" e "RESPOSTA LITERAL".
  (2) "Wide" — uma linha por respondente, cada pergunta em coluna própria.
      Convertido pra long automaticamente.
"""

from __future__ import annotations

import unicodedata

import pandas as pd

from .classification import classify

ALIAS_NOME = ("nome", "nome completo", "seu nome", "qual seu nome")
ALIAS_SETOR = ("setor", "departamento", "area", "area", "qual seu setor", "time")
ALIAS_PERGUNTA = (
    "pergunta feita",
    "pergunta",
    "questao",
    "pergunta original",
)
ALIAS_RESPOSTA = (
    "reposta literal",  # typo do prompt — mantido pra compat
    "resposta literal",
    "resposta",
    "reposta",
    "sua resposta",
    "resposta dada",
)
ALIAS_CRITERIO = (
    "criterio de classificacao",
    "critério de classificação",
    "classificacao",
    "classificação",
    "criterio",
    "critério",
    "status",
)
IDENTITY_HEADERS = (
    "carimbo de data hora",
    "timestamp",
    "data",
    "email",
    "e mail",
    "endereco de e mail",
    *ALIAS_NOME,
    *ALIAS_SETOR,
    *ALIAS_CRITERIO,
)


def _norm_key(s: str) -> str:
    nfd = unicodedata.normalize("NFD", str(s))
    no_acc = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
    return "".join(ch if ch.isalnum() else " " for ch in no_acc.lower()).strip()


def _find_col(df: pd.DataFrame, aliases: tuple[str, ...]) -> str | None:
    """Encontra o primeiro header do df que casa com algum alias."""
    norm_to_orig = { _norm_key(c): c for c in df.columns }
    for alias in aliases:
        target = _norm_key(alias)
        if target in norm_to_orig:
            return norm_to_orig[target]
    # match parcial
    for alias in aliases:
        target = _norm_key(alias)
        for nk, orig in norm_to_orig.items():
            if target in nk:
                return orig
    return None


def _is_identity(header: str) -> bool:
    nh = _norm_key(header)
    return any(_norm_key(idh) in nh or nh in _norm_key(idh) for idh in IDENTITY_HEADERS)


def _resolve_status(criterio_raw: str, resposta: str) -> tuple[str, str, str]:
    """
    Decide o status final de uma linha.

    Se a planilha já trouxer um Critério explícito (CRITICO/CONFUSO/CLARO),
    respeita esse valor. Senão, usa o motor de keywords sobre a RESPOSTA LITERAL.

    Returns:
        (status, matched_keywords_str, classification_source)
        classification_source ∈ {"manual", "auto"}
    """
    if criterio_raw and str(criterio_raw).strip():
        s = str(criterio_raw).strip().upper()
        # Normaliza variações (CRÍTICO, Critico, etc → CRITICO)
        nfd = unicodedata.normalize("NFD", s)
        s_norm = "".join(c for c in nfd if unicodedata.category(c) != "Mn")
        if "CRITIC" in s_norm:
            return "CRITICO", "", "manual"
        if "CONFUS" in s_norm:
            return "CONFUSO", "", "manual"
        if "CLARO" in s_norm or "OK" in s_norm:
            return "CLARO", "", "manual"
        # Critério presente mas não reconhecido → cai pro auto
    # Auto via keywords
    result = classify(resposta)
    return result.status, ", ".join(result.matched_keywords), "auto"


def normalize_dataframe(raw: pd.DataFrame) -> pd.DataFrame:
    """Devolve um DataFrame com as colunas canônicas + classificação aplicada."""
    if raw is None or raw.empty:
        return _empty()

    # Limpa headers vazios e linhas totalmente vazias
    raw = raw.copy()
    raw.columns = [str(c).strip() for c in raw.columns]
    raw = raw.dropna(how="all").reset_index(drop=True)

    col_pergunta = _find_col(raw, ALIAS_PERGUNTA)
    col_resposta = _find_col(raw, ALIAS_RESPOSTA)
    col_nome = _find_col(raw, ALIAS_NOME)
    col_setor = _find_col(raw, ALIAS_SETOR)
    col_criterio = _find_col(raw, ALIAS_CRITERIO)

    if col_pergunta and col_resposta:
        out = pd.DataFrame({
            "Nome": raw[col_nome].fillna("—").astype(str).str.strip() if col_nome else "—",
            "Setor": raw[col_setor].fillna("—").astype(str).str.strip() if col_setor else "—",
            "PERGUNTA FEITA": raw[col_pergunta].fillna("").astype(str).str.strip(),
            "RESPOSTA LITERAL": raw[col_resposta].fillna("").astype(str).str.strip(),
        })
        criterio_series = (
            raw[col_criterio].fillna("").astype(str)
            if col_criterio
            else pd.Series([""] * len(out))
        )
    else:
        # Wide → long: cada coluna não-identidade vira uma pergunta
        question_cols = [c for c in raw.columns if not _is_identity(c)]
        if not question_cols:
            return _empty()
        records: list[dict] = []
        for _, row in raw.iterrows():
            nome = str(row[col_nome]).strip() if col_nome and pd.notna(row[col_nome]) else "—"
            setor = str(row[col_setor]).strip() if col_setor and pd.notna(row[col_setor]) else "—"
            for qc in question_cols:
                resp = row[qc]
                if pd.isna(resp) or str(resp).strip() == "":
                    continue
                records.append({
                    "Nome": nome or "—",
                    "Setor": setor or "—",
                    "PERGUNTA FEITA": str(qc).strip(),
                    "RESPOSTA LITERAL": str(resp).strip(),
                })
        out = pd.DataFrame.from_records(records)
        criterio_series = pd.Series([""] * len(out))

    if out.empty:
        return _empty()

    # Decide status linha a linha (manual da planilha OU auto via keywords)
    statuses, kws, sources = [], [], []
    for resposta, criterio in zip(out["RESPOSTA LITERAL"], criterio_series):
        s, k, src = _resolve_status(criterio, resposta)
        statuses.append(s)
        kws.append(k)
        sources.append(src)

    out["status"] = statuses
    out["matched_keywords"] = kws
    out["classification_source"] = sources

    return out.reset_index(drop=True)


def _empty() -> pd.DataFrame:
    return pd.DataFrame(columns=[
        "Nome", "Setor", "PERGUNTA FEITA", "RESPOSTA LITERAL",
        "status", "matched_keywords", "classification_source",
    ])


def filter_visible(df: pd.DataFrame) -> pd.DataFrame:
    """Aba principal: oculta CLARO, mostra só CRITICO + CONFUSO."""
    if df.empty:
        return df
    return df[df["status"] != "CLARO"].reset_index(drop=True)
