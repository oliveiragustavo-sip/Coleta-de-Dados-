"""Aba Plano de Ação: 3 estágios alinhados ao Documento 4 do projeto.

Doutrina (seções 9.7, 10, 17 do guia):
  "Registre somente ações JÁ DECIDIDAS. Descoberta bruta fica em Achados;
   ação combinada vai para Plano_de_Acao."
  "Erro a evitar: lançar ação antes do achado estar claro
   (plano de ação inflado e confuso)."

Por isso, separamos em 3 estágios:

  1. ACHADOS BRUTOS (do Respostas_Log)
     → descobertas ainda sem decisão
     → critério: status CONFUSO/CRITICO

  2. EM APROFUNDAMENTO (seção 13 do guia)
     → critério automático: vagos demais, baixa frequência,
       ou contradições entre respondentes do mesmo setor
     → sinaliza quando "justifica reunião curta de validação"
       (seção 14 do guia)

  3. AÇÕES DECIDIDAS
     → só entra aqui quando tem clareza + recorrência + impacto
     → critério: CRITICO + frequência ≥ 1, ou CONFUSO + frequência ≥ 2
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


def _priority(status: str) -> str:
    return {"CRITICO": "P0 — Imediata", "CONFUSO": "P1 — Curto prazo"}.get(status, "P2")


def _justifica_reuniao(row: pd.Series, all_gaps: pd.DataFrame) -> tuple[bool, str]:
    """
    Aplica critérios da seção 14 do Doc 4 pra decidir se justifica reunião.

    Justifica quando:
    - ponto crítico ainda confuso (CRITICO)
    - contradição entre respondentes do mesmo setor (mesmo tema, status diferentes)
    - tema central com resposta vaga (resposta curta + CONFUSO)
    - dependência mal descrita (sem canal claro)
    """
    status = row.get("status", "")
    setor = row.get("Setor", "")
    pergunta = row.get("PERGUNTA FEITA", "")
    resposta = str(row.get("RESPOSTA LITERAL", ""))

    if status == "CRITICO":
        return True, "Ponto crítico — sempre justifica"

    # Contradição: mesmo setor + mesma pergunta + status divergente
    same_topic = all_gaps[
        (all_gaps["Setor"] == setor)
        & (all_gaps["PERGUNTA FEITA"] == pergunta)
    ]
    if len(same_topic) > 1:
        statuses = same_topic["status"].unique()
        if len(statuses) > 1:
            return True, "Contradição entre respondentes do mesmo setor"

    # Resposta curta + CONFUSO = vaga demais
    if status == "CONFUSO" and len(resposta.strip()) < 80:
        return True, "Resposta vaga em tema confuso"

    return False, "—"


def _decision_stage(df: pd.DataFrame) -> dict[str, pd.DataFrame]:
    """Separa os achados nos 3 estágios."""
    if df.empty or "status" not in df.columns:
        return {"achados": pd.DataFrame(), "aprofundar": pd.DataFrame(), "acoes": pd.DataFrame()}

    gaps = df[df["status"] != "CLARO"].copy()
    if gaps.empty:
        return {"achados": pd.DataFrame(), "aprofundar": pd.DataFrame(), "acoes": pd.DataFrame()}

    # Frequência por (Setor, Tema)
    gaps["_chave"] = gaps["Setor"].astype(str) + " | " + gaps["PERGUNTA FEITA"].astype(str)
    freq = gaps["_chave"].value_counts()
    gaps["_freq"] = gaps["_chave"].map(freq)

    # Justifica reunião?
    just_data = gaps.apply(lambda r: _justifica_reuniao(r, gaps), axis=1)
    gaps["_just_reuniao"] = just_data.apply(lambda x: x[0])
    gaps["_motivo_reuniao"] = just_data.apply(lambda x: x[1])

    # ESTÁGIO 3: Ações decididas
    # critério: CRITICO (qualquer freq) OU CONFUSO + freq>=2
    acoes_mask = (
        (gaps["status"] == "CRITICO")
        | ((gaps["status"] == "CONFUSO") & (gaps["_freq"] >= 2))
    )
    acoes = gaps[acoes_mask].copy()

    # ESTÁGIO 2: Em aprofundamento
    # critério: justifica reunião OU CONFUSO single-occurrence
    aprofundar_mask = (~acoes_mask) & (
        gaps["_just_reuniao"] | (gaps["status"] == "CONFUSO")
    )
    aprofundar = gaps[aprofundar_mask].copy()

    # ESTÁGIO 1: Achados brutos (resto)
    achados_mask = ~(acoes_mask | aprofundar_mask)
    achados = gaps[achados_mask].copy()

    return {
        "achados": achados,
        "aprofundar": aprofundar,
        "acoes": acoes,
    }


def _format_view(df: pd.DataFrame, *, with_priority: bool = False) -> pd.DataFrame:
    """Formata um stage pra visualização."""
    if df.empty:
        return pd.DataFrame()

    cols: dict = {}
    if with_priority:
        cols["Prioridade"] = df["status"].apply(_priority)
    cols["Setor"] = df["Setor"]
    cols["Tema"] = df["PERGUNTA FEITA"]
    cols["Status"] = df["status"]
    cols["Frequência"] = df["_freq"].astype(int)
    cols["Respondente"] = df.get("Nome", "—")
    if "_motivo_reuniao" in df.columns:
        cols["Motivo de aprofundar"] = df["_motivo_reuniao"]
    cols["Evidência"] = df["RESPOSTA LITERAL"].astype(str).str.slice(0, 130) + "…"
    cols["Gatilho"] = df.get("matched_keywords", "")
    return pd.DataFrame(cols).reset_index(drop=True)


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra gerar plano de ação.")
        return

    st.markdown("### Plano de Ação")
    st.caption(
        "Estruturado em **3 estágios** conforme Documento 4 do projeto: "
        "achado bruto → aprofundamento → ação decidida. "
        "Apenas o estágio final entra como ação oficial — "
        "evita o erro de *plano inflado e confuso*."
    )

    stages = _decision_stage(df)

    if all(s.empty for s in stages.values()):
        st.success("Nenhum gap detectado — todos respondentes estão CLARO.")
        return

    # KPI strip
    col1, col2, col3 = st.columns(3)
    col1.metric("📥 Achados brutos", len(stages["achados"]))
    col2.metric("🔍 Em aprofundamento", len(stages["aprofundar"]))
    col3.metric("✅ Ações decididas", len(stages["acoes"]))

    st.markdown("---")

    # ============ ESTÁGIO 3 — AÇÕES DECIDIDAS ============
    st.markdown("#### ✅ Estágio 3 — Ações decididas")
    st.caption(
        "Itens com clareza suficiente e impacto recorrente para virarem "
        "ação oficial. **Estes são os itens que vão para o plano de execução.**"
    )

    if stages["acoes"].empty:
        st.info(
            "Nenhuma ação ainda foi decidida automaticamente. "
            "Critério: *CRITICO (qualquer frequência)* ou *CONFUSO com 2+ ocorrências do mesmo tema*."
        )
    else:
        view = _format_view(stages["acoes"], with_priority=True)
        view = view.sort_values(["Prioridade", "Frequência"], ascending=[True, False])
        render_table(view, numeric_cols=("Frequência",))

        csv = view.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Exportar ações decididas (CSV)",
            data=csv,
            file_name="plano_de_acao_decidido.csv",
            mime="text/csv",
            key="plano_acoes_csv",
        )

    st.markdown("---")

    # ============ ESTÁGIO 2 — EM APROFUNDAMENTO ============
    st.markdown("#### 🔍 Estágio 2 — Em aprofundamento")
    st.caption(
        "Itens que precisam de validação antes de virarem ação. "
        "A coluna *Motivo de aprofundar* explica por quê — "
        "pode justificar reunião curta (seção 14 do guia)."
    )

    if stages["aprofundar"].empty:
        st.success("Nenhum item pendente de aprofundamento.")
    else:
        view = _format_view(stages["aprofundar"])
        # Ordena: justifica reunião primeiro
        view["_ord"] = view["Motivo de aprofundar"].apply(lambda x: 0 if x != "—" else 1)
        view = view.sort_values(["_ord", "Frequência"], ascending=[True, False]).drop(columns="_ord")
        render_table(view, numeric_cols=("Frequência",))

        # Sub-lista: candidatos a reunião
        reuniao_view = view[view["Motivo de aprofundar"] != "—"]
        if not reuniao_view.empty:
            with st.expander(f"📞 Candidatos a reunião curta ({len(reuniao_view)})"):
                st.caption(
                    "Itens que atendem aos critérios da seção 14 do guia: "
                    "ponto crítico ainda confuso, contradição entre respondentes, "
                    "ou resposta vaga em tema central."
                )
                cols_show = ["Setor", "Tema", "Status", "Motivo de aprofundar", "Respondente"]
                render_table(reuniao_view[cols_show])

    st.markdown("---")

    # ============ ESTÁGIO 1 — ACHADOS BRUTOS ============
    st.markdown("#### 📥 Estágio 1 — Achados brutos")
    st.caption(
        "Descobertas ainda em estado bruto, sem decisão tomada. "
        "Aguardam triagem para subir aos estágios seguintes — "
        "ou serem descartadas como ruído."
    )

    if stages["achados"].empty:
        st.info("Nenhum achado bruto residual — todos foram triados.")
    else:
        view = _format_view(stages["achados"])
        render_table(view, numeric_cols=("Frequência",))

    # ============ Resumo executivo ============
    st.markdown("---")
    with st.expander("📋 Resumo executivo do funil"):
        total = sum(len(s) for s in stages.values())
        if total == 0:
            return

        decided_pct = len(stages["acoes"]) / total * 100
        deepen_pct = len(stages["aprofundar"]) / total * 100
        raw_pct = len(stages["achados"]) / total * 100

        st.markdown(
            f"""
**Distribuição do funil:**

- ✅ {len(stages['acoes'])} ações decididas ({decided_pct:.0f}%)
- 🔍 {len(stages['aprofundar'])} em aprofundamento ({deepen_pct:.0f}%)
- 📥 {len(stages['achados'])} achados brutos ({raw_pct:.0f}%)

**Total:** {total} gaps no pipeline.
            """
        )

        if decided_pct < 30:
            st.warning(
                "⚠️ Funil ainda imaturo: menos de 30% das descobertas viraram ação. "
                "Aprofunde os itens do estágio 2 antes de gerar mais coleta."
            )
        elif decided_pct > 70:
            st.success(
                "✅ Funil maduro: maioria das descobertas já tem decisão. "
                "Foque na execução das ações decididas."
            )
