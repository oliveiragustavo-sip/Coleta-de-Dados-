"""Aba Contatos e Cadência: pessoas envolvidas + ritmo de follow-up."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


def _cadencia(crit: int, conf: int) -> str:
    if crit >= 3:
        return "Diária"
    if crit >= 1:
        return "2× por semana"
    if conf >= 3:
        return "Semanal"
    if conf >= 1:
        return "Quinzenal"
    return "Mensal"


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra ver contatos.")
        return

    # ---- Por respondente ----
    st.markdown("### Respondentes com gaps abertos")
    visible = df[df["status"] != "CLARO"]
    if visible.empty:
        st.success("Nenhum respondente com gap aberto.")
    else:
        by_person = (
            visible.groupby(["Nome", "Setor"])
            .agg(
                Críticos=("status", lambda s: int((s == "CRITICO").sum())),
                Confusos=("status", lambda s: int((s == "CONFUSO").sum())),
                Total=("status", "count"),
            )
            .reset_index()
            .sort_values(["Críticos", "Confusos"], ascending=False)
        )
        by_person["Cadência sugerida"] = by_person.apply(
            lambda r: _cadencia(r["Críticos"], r["Confusos"]), axis=1
        )
        render_table(
            by_person,
            crit_cols=("Críticos",),
            conf_cols=("Confusos",),
            numeric_cols=("Total",),
        )

    # ---- Por setor ----
    st.markdown("### Cadência por setor")
    by_sector = (
        df.groupby("Setor")
        .agg(
            Críticos=("status", lambda s: int((s == "CRITICO").sum())),
            Confusos=("status", lambda s: int((s == "CONFUSO").sum())),
            Claros=("status", lambda s: int((s == "CLARO").sum())),
        )
        .reset_index()
    )
    by_sector["Cadência sugerida"] = by_sector.apply(
        lambda r: _cadencia(r["Críticos"], r["Confusos"]), axis=1
    )
    by_sector = by_sector.sort_values("Críticos", ascending=False)
    render_table(
        by_sector,
        crit_cols=("Críticos",),
        conf_cols=("Confusos",),
        numeric_cols=("Claros",),
    )

    st.caption(
        "Cadência sugerida calculada com base no volume de gaps abertos. "
        "Crítico tem peso maior que confuso."
    )
