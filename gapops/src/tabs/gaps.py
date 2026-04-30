"""Aba principal: Cards de Alerta.

Mostra TODOS os dados — CRITICO + CONFUSO + CLARO.
4 KPIs + filtros + busca. Cards coloridos por status.
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from ..classification import STATUS_META
from ..theme import svg


def _kpis(total: int, crit: int, conf: int, claro: int) -> None:
    st.markdown(
        f"""
        <div class="kpi-grid kpi-grid-4">
          <div class="kpi">
            <div class="kpi-text">
              <div class="kpi-label">Total respostas</div>
              <div class="kpi-value">{total}</div>
            </div>
            <div class="kpi-icon">{svg("bar-chart", 22)}</div>
          </div>
          <div class="kpi crit">
            <div class="kpi-text">
              <div class="kpi-label">Crítico</div>
              <div class="kpi-value">{crit}</div>
            </div>
            <div class="kpi-icon">{svg("octagon-x", 22)}</div>
          </div>
          <div class="kpi conf">
            <div class="kpi-text">
              <div class="kpi-label">Confuso</div>
              <div class="kpi-value">{conf}</div>
            </div>
            <div class="kpi-icon">{svg("alert-circle", 22)}</div>
          </div>
          <div class="kpi clar">
            <div class="kpi-text">
              <div class="kpi-label">Claro</div>
              <div class="kpi-value">{claro}</div>
            </div>
            <div class="kpi-icon">{svg("check-circle", 22)}</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _empty_state(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="empty">
          {svg("grid", 48).replace('class="gp-ico"', 'class="gp-ico empty-icon"')}
          <h3>{html.escape(title)}</h3>
          <p>{html.escape(subtitle)}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _card_html(row: pd.Series) -> str:
    status = row["status"]
    meta = STATUS_META[status]
    status_class = status.lower()

    keywords_html = ""
    if row.get("matched_keywords"):
        pills = "".join(
            f'<span class="kw-pill">{html.escape(k.strip())}</span>'
            for k in str(row["matched_keywords"]).split(",")
            if k.strip()
        )
        keywords_html = f'<div class="gap-card-keywords">{pills}</div>'

    return f"""
    <div class="gap-card {status_class}">
      <div class="gap-card-head">
        <div class="gap-card-meta">
          <strong>{html.escape(str(row["Nome"]))}</strong>
          <span class="sep">·</span>
          {html.escape(str(row["Setor"]))}
        </div>
        <span class="badge {status_class}">{meta["emoji"]} {meta["label"].upper()}</span>
      </div>
      <div class="gap-card-pergunta">{html.escape(str(row["PERGUNTA FEITA"]))}</div>
      <div class="gap-card-resposta">{html.escape(str(row["RESPOSTA LITERAL"]))}</div>
      {keywords_html}
    </div>
    """


def render(df: pd.DataFrame) -> None:
    if df.empty:
        _kpis(0, 0, 0, 0)
        _empty_state(
            "Nenhum dado carregado",
            "Vá em Configuração e carregue uma planilha ou faça upload.",
        )
        return

    total = len(df)
    crit = int((df["status"] == "CRITICO").sum())
    conf = int((df["status"] == "CONFUSO").sum())
    claro = int((df["status"] == "CLARO").sum())

    _kpis(total, crit, conf, claro)

    # ---- Filtros: search + status + setor ----
    col_search, col_status, col_setor = st.columns([2, 1, 1])
    with col_search:
        search = st.text_input(
            "search",
            placeholder="Buscar por nome, pergunta ou resposta...",
            label_visibility="collapsed",
            key="gaps_search",
        )
    with col_status:
        # Default: mostra TUDO (inclusive CLARO)
        status_filter = st.multiselect(
            "Status",
            options=["CRITICO", "CONFUSO", "CLARO"],
            default=["CRITICO", "CONFUSO", "CLARO"],
            placeholder="Todos os Status",
            label_visibility="collapsed",
            key="gaps_status_filter",
        )
    with col_setor:
        sectors = sorted(df["Setor"].dropna().unique().tolist())
        sector_filter = st.multiselect(
            "Setor",
            options=sectors,
            default=sectors,
            placeholder="Todos os Setores",
            label_visibility="collapsed",
            key="gaps_sector_filter",
        )

    # Aplica filtros
    filtered = df.copy()
    if status_filter:
        filtered = filtered[filtered["status"].isin(status_filter)]
    else:
        filtered = filtered.iloc[0:0]
    if sector_filter:
        filtered = filtered[filtered["Setor"].isin(sector_filter)]
    if search:
        s = search.lower()
        mask = (
            filtered["Nome"].str.lower().str.contains(s, na=False)
            | filtered["Setor"].str.lower().str.contains(s, na=False)
            | filtered["PERGUNTA FEITA"].str.lower().str.contains(s, na=False)
            | filtered["RESPOSTA LITERAL"].str.lower().str.contains(s, na=False)
        )
        filtered = filtered[mask]

    if filtered.empty:
        _empty_state(
            "Nenhum resultado",
            "Tente ajustar os filtros ou a busca.",
        )
        return

    # Ordena: CRITICO → CONFUSO → CLARO, depois por setor/nome
    filtered = filtered.assign(
        _order=filtered["status"].map({"CRITICO": 0, "CONFUSO": 1, "CLARO": 2})
    ).sort_values(["_order", "Setor", "Nome"]).drop(columns="_order")

    st.caption(f"**{len(filtered)}** de {total} respostas exibidas")

    st.markdown('<div style="margin-top: 18px;"></div>', unsafe_allow_html=True)

    cards_html = "".join(_card_html(row) for _, row in filtered.iterrows())
    st.markdown(cards_html, unsafe_allow_html=True)
