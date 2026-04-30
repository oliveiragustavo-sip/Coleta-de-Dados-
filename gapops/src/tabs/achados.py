"""Aba Achados: agregações e padrões dos gaps."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra ver os achados.")
        return

    # ---- Distribuição por setor ----
    st.markdown("### Distribuição por setor")
    by_sector = (
        df.groupby(["Setor", "status"]).size().unstack(fill_value=0)
    )
    for col in ("CRITICO", "CONFUSO", "CLARO"):
        if col not in by_sector.columns:
            by_sector[col] = 0

    table = by_sector[["CRITICO", "CONFUSO", "CLARO"]].rename(columns={
        "CRITICO": "Críticos", "CONFUSO": "Confusos", "CLARO": "Claros",
    })
    table["Total"] = table.sum(axis=1)
    table = table.sort_values("Críticos", ascending=False).reset_index()

    render_table(
        table,
        crit_cols=("Críticos",),
        conf_cols=("Confusos",),
        numeric_cols=("Claros", "Total"),
    )

    # ---- Top setores críticos ----
    st.markdown("### Setores com maior incidência crítica")
    top_crit = (
        df[df["status"] == "CRITICO"]
        .groupby("Setor")
        .size()
        .reset_index(name="Ocorrências")
        .sort_values("Ocorrências", ascending=False)
        .head(10)
    )
    if top_crit.empty:
        st.caption("Nenhuma ocorrência crítica.")
    else:
        st.bar_chart(top_crit.set_index("Setor"), height=280)

    # ---- Frequência de keywords ----
    st.markdown("### Palavras-chave mais frequentes")
    all_keywords: list[str] = []
    for kw_str in df["matched_keywords"].dropna():
        all_keywords.extend([k.strip() for k in str(kw_str).split(",") if k.strip()])

    if all_keywords:
        kw_freq = pd.Series(all_keywords).value_counts().reset_index()
        kw_freq.columns = ["Palavra-chave", "Ocorrências"]
        render_table(kw_freq, numeric_cols=("Ocorrências",))
    else:
        st.caption("Nenhuma keyword detectada ainda.")
