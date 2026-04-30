"""Aba Plano de Ação: itens acionáveis derivados dos gaps."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


def _priority(status: str) -> str:
    return {"CRITICO": "P0 — Imediata", "CONFUSO": "P1 — Curto prazo"}.get(status, "P2")


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra gerar plano de ação.")
        return

    visible = df[df["status"] != "CLARO"].copy()
    if visible.empty:
        st.success("Nenhuma ação pendente — todos os respondentes estão CLARO.")
        return

    plano = visible.assign(
        Prioridade=visible["status"].apply(_priority),
        Responsável=visible["Setor"],
        Tema=visible["PERGUNTA FEITA"],
        Evidência=visible["RESPOSTA LITERAL"].str.slice(0, 140) + "…",
    )[["Prioridade", "Responsável", "Tema", "Evidência", "matched_keywords"]]
    plano = plano.rename(columns={"matched_keywords": "Gatilho"})
    plano = plano.sort_values("Prioridade").reset_index(drop=True)

    st.caption(
        f"**{len(plano)}** itens derivados dos gaps."
    )

    render_table(plano)

    csv = plano.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Exportar plano (CSV)",
        data=csv,
        file_name="plano_de_acao.csv",
        mime="text/csv",
    )
