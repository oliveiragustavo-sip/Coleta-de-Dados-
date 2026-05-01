"""
GapOps · Coletoria de Dados
Dashboard de gaps operacionais com ingestão híbrida.

Run:
    streamlit run streamlit_app.py
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from src.tabs import (
    achados,
    configuracao,
    contatos,
    documentacao,
    fluxos,
    gaps,
    glossario,
    matriz,
    plano_acao,
)
from src.theme import (
    inject_theme,
    render_brand,
    render_page_header,
    render_sidebar_footer,
)

# ----------------------------------------------------------------------------
# Page config
# ----------------------------------------------------------------------------
st.set_page_config(
    page_title="GapOps · Dashboard de Gaps Operacionais",
    page_icon="⚠️",
    layout="wide",
    initial_sidebar_state="expanded",
)
inject_theme()


# ----------------------------------------------------------------------------
# Navigation map
# ----------------------------------------------------------------------------
SECTIONS = {
    "◆   Dashboard de Gaps": {
        "key": "gaps",
        "title": "Dashboard de Gaps Operacionais",
        "subtitle": "Todas as respostas classificadas (Crítico, Confuso e Claro)",
        "render": gaps.render,
    },
    "✦   Configuração": {
        "key": "config",
        "title": "Configuração",
        "subtitle": "Conecte uma planilha do Google Sheets ou faça upload de CSV / XLSX / XML",
        "render": configuracao.render,
    },
    "◈   Achados": {
        "key": "achados",
        "title": "Achados",
        "subtitle": "Padrões agregados a partir dos gaps detectados",
        "render": achados.render,
    },
    "❖   Glossário": {
        "key": "glossario",
        "title": "Glossário",
        "subtitle": "Dicionário de keywords usadas na classificação automática",
        "render": glossario.render,
    },
    "⬢   Matriz de Dependências": {
        "key": "matriz",
        "title": "Matriz de Dependências",
        "subtitle": "Cruzamento Setor × Setor a partir dos textos das respostas",
        "render": matriz.render,
    },
    "⇢   Mapa de Fluxos": {
        "key": "fluxos",
        "title": "Mapa de Fluxos Informacionais",
        "subtitle": "Fluxograma automático das dependências entre setores",
        "render": fluxos.render,
    },
    "▤   Plano de Ação": {
        "key": "plano",
        "title": "Plano de Ação",
        "subtitle": "Itens acionáveis derivados dos gaps abertos",
        "render": plano_acao.render,
    },
    "▣   Contatos e Cadência": {
        "key": "contatos",
        "title": "Contatos e Cadência",
        "subtitle": "Frequência sugerida de follow-up por respondente e setor",
        "render": contatos.render,
    },
    "▦   Documentação Oficial": {
        "key": "documentacao",
        "title": "Base de Conhecimento",
        "subtitle": "Documento consolidado · exportável em Markdown e PDF",
        "render": documentacao.render,
    },
}


# ----------------------------------------------------------------------------
# Sidebar
# ----------------------------------------------------------------------------
def _sidebar() -> str:
    with st.sidebar:
        render_brand()
        section_label = st.radio(
            "navegacao",
            options=list(SECTIONS.keys()),
            label_visibility="collapsed",
            key="nav_section",
        )
        render_sidebar_footer()
    return section_label


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main() -> None:
    section_label = _sidebar()
    section = SECTIONS[section_label]

    df: pd.DataFrame = st.session_state.get("df_normalized", pd.DataFrame())

    render_page_header(section["title"], section["subtitle"])
    section["render"](df)


if __name__ == "__main__":
    main()
