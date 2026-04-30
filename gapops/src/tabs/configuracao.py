"""Aba Configuração: seleção da fonte de dados.

Escolhi separar isso em uma página própria pra bater com o screenshot
GapOps (que tinha 'Configuracao' como segundo item da sidebar).
"""

from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from ..ingestion import (
    fetch_from_gsheets,
    list_xlsx_sheets,
    parse_csv_bytes,
    parse_xlsx_bytes,
    parse_xml_bytes,
)
from ..normalization import normalize_dataframe


def _store_data(df: pd.DataFrame, origin: str) -> None:
    st.session_state.df_normalized = df
    st.session_state.loaded_at = datetime.now()
    st.session_state.origin = origin


def _gsheets_panel() -> None:
    st.markdown("##### Google Sheets (privada)")
    st.caption(
        "Lê via Service Account. Configure as credenciais em "
        "`.streamlit/secrets.toml` (template: `secrets.toml.example`)."
    )
    if st.button(
        "Carregar / Atualizar planilha",
        type="primary",
        use_container_width=True,
        key="cfg_load_sheets",
    ):
        try:
            with st.spinner("Conectando à planilha..."):
                raw = fetch_from_gsheets()
                normalized = normalize_dataframe(raw)
            if normalized.empty:
                st.warning("Planilha lida, mas sem dados utilizáveis.")
            else:
                _store_data(normalized, "GOOGLE SHEETS")
                st.success(f"✓ {len(normalized)} respostas carregadas.")
                st.rerun()
        except Exception as e:
            st.error(f"Erro: {e}")
            st.caption(
                "Verifique se a Service Account tem acesso à planilha "
                "e se as credenciais em `secrets.toml` estão corretas."
            )


def _upload_panel() -> None:
    st.markdown("##### Upload de arquivo")
    st.caption("Formatos aceitos: `.csv`, `.xlsx`, `.xml`")

    uploaded = st.file_uploader(
        "Arquivo",
        type=["csv", "xlsx", "xml"],
        accept_multiple_files=False,
        label_visibility="collapsed",
        key="cfg_uploader",
    )

    if uploaded is None:
        return

    file_bytes = uploaded.getvalue()
    file_ext = uploaded.name.rsplit(".", 1)[-1].lower()

    sheet_name: str | int | None = None
    if file_ext == "xlsx":
        sheets = list_xlsx_sheets(file_bytes)
        if len(sheets) > 1:
            from ..ingestion import pick_best_sheet
            auto_pick = pick_best_sheet(file_bytes) or sheets[0]
            options = [f"{auto_pick}  (recomendada)"] + [
                s for s in sheets if s != auto_pick
            ]
            choice_label = st.selectbox(
                "Aba do Excel",
                options=options,
                index=0,
                key="cfg_xlsx_sheet",
                help="A aba recomendada é detectada automaticamente. "
                     "Você pode escolher outra se quiser.",
            )
            # Extrai o nome real (remove sufixo "(recomendada)" se for o caso)
            sheet_name = choice_label.replace("  (recomendada)", "")
        elif sheets:
            sheet_name = sheets[0]

    if st.button(
        f"Processar arquivo .{file_ext}",
        type="primary",
        use_container_width=True,
        key="cfg_process_upload",
    ):
        try:
            with st.spinner(f"Processando {file_ext.upper()}..."):
                if file_ext == "xml":
                    raw = parse_xml_bytes(file_bytes)
                    origin_label = "XML UPLOAD"
                elif file_ext == "csv":
                    raw = parse_csv_bytes(file_bytes)
                    origin_label = "CSV UPLOAD"
                elif file_ext == "xlsx":
                    raw = parse_xlsx_bytes(file_bytes, sheet_name=sheet_name)
                    origin_label = "XLSX UPLOAD"
                else:
                    raise ValueError(f"Extensão não suportada: {file_ext}")

                normalized = normalize_dataframe(raw)

            if normalized.empty:
                st.warning(
                    "Arquivo lido, mas sem dados utilizáveis. "
                    "Verifique se as colunas Nome / Setor / "
                    "PERGUNTA FEITA / RESPOSTA LITERAL estão presentes."
                )
            else:
                _store_data(normalized, origin_label)
                manual = int((normalized["classification_source"] == "manual").sum())
                auto = int((normalized["classification_source"] == "auto").sum())
                st.success(
                    f"✓ {len(normalized)} respostas carregadas "
                    f"({manual} já classificadas na planilha, {auto} via keywords)."
                )
                st.rerun()
        except Exception as e:
            st.error(f"Erro: {e}")


def _status_panel() -> None:
    if "df_normalized" not in st.session_state or st.session_state.df_normalized.empty:
        st.info("Nenhum dado carregado ainda. Use uma das fontes acima.")
        return

    df = st.session_state.df_normalized
    origin = st.session_state.get("origin", "—")
    loaded_at = st.session_state.get("loaded_at")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Respostas", len(df))
    col2.metric("Crítico", int((df["status"] == "CRITICO").sum()))
    col3.metric("Confuso", int((df["status"] == "CONFUSO").sum()))
    col4.metric("Claro", int((df["status"] == "CLARO").sum()))

    st.caption(
        f"Fonte: **{origin}** · Carregado em "
        f"{loaded_at.strftime('%d/%m/%Y %H:%M') if loaded_at else '—'}"
    )

    if st.button("Limpar dados carregados", key="cfg_clear"):
        for k in ("df_normalized", "loaded_at", "origin"):
            st.session_state.pop(k, None)
        st.rerun()


def _setup_help() -> None:
    show = st.checkbox(
        "Como configurar Google Sheets (Service Account)",
        value=False,
        key="cfg_show_help",
    )
    if show:
        st.markdown(
            """
1. **Crie uma Service Account** no Google Cloud Console
   (`IAM & Admin → Service Accounts → Create`).
2. **Gere uma chave JSON**
   (`Keys → Add Key → Create new key → JSON`).
3. **Compartilhe** sua planilha com o e-mail da Service Account
   (botão *Compartilhar* → adicione como Leitor).
4. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml`
   e cole as chaves do JSON nos campos correspondentes.
5. Defina `spreadsheet` (URL) e `worksheet` (nome da aba) no mesmo arquivo:
   ```toml
   [connections.gsheets]
   spreadsheet = "https://docs.google.com/spreadsheets/d/SUA_ID/edit"
   worksheet = "Respostas ao formulário 1"
   ```

**No Streamlit Cloud:** vá em *Settings → Secrets* e cole o conteúdo
do `secrets.toml`.
            """
        )


def render(df: pd.DataFrame) -> None:
    """df é ignorado aqui — esta página gerencia o session_state diretamente."""
    del df  # not used

    st.markdown("### Status atual")
    _status_panel()

    st.markdown("### Fonte de dados")

    col_left, col_right = st.columns(2, gap="large")
    with col_left:
        _gsheets_panel()
    with col_right:
        _upload_panel()

    _setup_help()
