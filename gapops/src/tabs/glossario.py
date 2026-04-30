"""Aba Glossário: dicionário de keywords e seus significados operacionais."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ._table_helpers import render_table

GLOSSARIO: dict[str, dict[str, str]] = {
    "não sabia": {
        "categoria": "🔴 Crítico",
        "significado": "Indica gap de informação básica — colaborador desconhece processo, ferramenta ou política que deveria estar disponibilizada.",
        "acao": "Auditar canal de comunicação responsável pela difusão dessa informação.",
    },
    "travou": {
        "categoria": "🔴 Crítico",
        "significado": "Falha técnica ou de processo que interrompeu o fluxo de trabalho.",
        "acao": "Mapear ferramenta/processo afetado e abrir investigação técnica.",
    },
    "falha": {
        "categoria": "🔴 Crítico",
        "significado": "Termo genérico para erro de sistema ou processo.",
        "acao": "Investigar contexto específico — pode ser ferramenta, comunicação ou execução.",
    },
    "sem acesso": {
        "categoria": "🔴 Crítico",
        "significado": "Permissões/credenciais ausentes ou revogadas indevidamente.",
        "acao": "Revisar matriz de permissões com TI/Acesso.",
    },
    "derrubar as contas": {
        "categoria": "🔴 Crítico",
        "significado": "Indica risco operacional grave — possível impacto em sistemas produtivos.",
        "acao": "Escalonar imediatamente; pode haver risco de continuidade.",
    },
    "telefone sem fio": {
        "categoria": "🟡 Confuso",
        "significado": "Informação distorcida ao passar entre múltiplas pessoas/canais.",
        "acao": "Reduzir número de intermediários; criar fonte única da verdade.",
    },
    "falta de contexto": {
        "categoria": "🟡 Confuso",
        "significado": "Mensagem chegou sem o pano de fundo necessário pra interpretação correta.",
        "acao": "Padronizar template de comunicação interna com seção de contexto.",
    },
    "pela metade": {
        "categoria": "🟡 Confuso",
        "significado": "Informação parcial — colaborador recebeu fragmento, não a mensagem completa.",
        "acao": "Auditar pontos de quebra na cadeia de comunicação.",
    },
    "informações cruzadas": {
        "categoria": "🟡 Confuso",
        "significado": "Versões conflitantes da mesma informação circulando simultaneamente.",
        "acao": "Estabelecer canal oficial e desencorajar versões paralelas.",
    },
    "terceiros": {
        "categoria": "🟡 Confuso",
        "significado": "Informação chegou via fonte não-oficial (boato, ouvi dizer, terceirizado).",
        "acao": "Reforçar canal direto com a liderança/responsável.",
    },
}


def render(df: pd.DataFrame) -> None:
    st.caption(
        "Cada keyword abaixo é um gatilho do classificador automático. "
        "Use esta aba como referência ao revisar alertas."
    )

    freq: dict[str, int] = {}
    if not df.empty and "matched_keywords" in df.columns:
        for kw_str in df["matched_keywords"].dropna():
            for k in str(kw_str).split(","):
                k = k.strip().lower()
                if k:
                    freq[k] = freq.get(k, 0) + 1

    rows = []
    for kw, info in GLOSSARIO.items():
        rows.append({
            "Termo": kw,
            "Classificação": info["categoria"],
            "Significado operacional": info["significado"],
            "Ação sugerida": info["acao"],
            "Frequência": freq.get(kw.lower(), 0),
        })

    table = pd.DataFrame(rows).sort_values(
        ["Classificação", "Frequência"], ascending=[True, False]
    )
    render_table(table, numeric_cols=("Frequência",))
