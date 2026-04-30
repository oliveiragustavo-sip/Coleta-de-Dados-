"""Aba Matriz de Dependências: cruzamento Setor × Setor.

Hipótese: respostas que mencionam outros setores indicam fluxo de comunicação
crítico. A matriz mostra, pra cada setor (linha), quantas vezes cada outro
setor (coluna) é mencionado em respostas com gap.
"""

from __future__ import annotations

import re

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


def _build_matrix(df: pd.DataFrame) -> pd.DataFrame:
    sectors = sorted(df["Setor"].dropna().unique().tolist())
    if not sectors:
        return pd.DataFrame()

    matrix = pd.DataFrame(0, index=sectors, columns=sectors, dtype=int)
    gaps = df[df["status"] != "CLARO"]
    for _, row in gaps.iterrows():
        origin = row["Setor"]
        text = str(row["RESPOSTA LITERAL"]).lower()
        for other in sectors:
            if other == origin:
                continue
            pattern = r"\b" + re.escape(other.lower()) + r"\b"
            if re.search(pattern, text):
                matrix.loc[origin, other] += 1
    return matrix


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra ver a matriz.")
        return

    st.caption(
        "Cada célula mostra quantas vezes o setor da **linha** "
        "(origem da resposta) mencionou o setor da **coluna** "
        "em respostas classificadas como gap."
    )

    matrix = _build_matrix(df)
    if matrix.empty or matrix.values.sum() == 0:
        st.caption("Nenhuma dependência cruzada detectada nos textos.")
        return

    # Tabela completa (heatmap nativo do Streamlit funciona melhor pra matriz)
    st.markdown("### Matriz completa")
    st.dataframe(
        matrix.style.background_gradient(cmap="Reds", axis=None),
        use_container_width=True,
    )

    # Top dependências em formato de lista, estilizado
    st.markdown("### Maiores dependências detectadas")
    pairs = []
    for origin in matrix.index:
        for target in matrix.columns:
            count = int(matrix.loc[origin, target])
            if count > 0:
                pairs.append({"De": origin, "Para": target, "Menções": count})
    if pairs:
        df_pairs = (
            pd.DataFrame(pairs).sort_values("Menções", ascending=False).head(15)
        )
        render_table(df_pairs, numeric_cols=("Menções",))
