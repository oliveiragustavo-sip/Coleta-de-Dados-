"""Aba Matriz de Dependências: fluxo de informação entre setores.

Alinhada ao Documento 4 do projeto — seção 9.6:
"Registre quem gera o quê, quem recebe e como a informação chega.
Esta aba ajuda a desenhar fluxos e identificar riscos intersetoriais."

Modelo:
  Gerador (origem) → Informação (o quê) → Receptor (destino) → Canal (como) → Maturidade

A matriz é detectada automaticamente das respostas, mas marcada com
maturidade pra indicar qual dependência já está "clara o suficiente
para registro" (princípio do guia).
"""

from __future__ import annotations

import re
import unicodedata

import pandas as pd
import streamlit as st

from ._table_helpers import render_table


# Setores externos comuns que podem aparecer mencionados
EXTRA_SECTORS = [
    "Financeiro", "Marketing", "Vendas", "RH", "Recursos Humanos",
    "Operações", "Operacional", "Atendimento", "Suporte",
    "Tecnologia", "Compras", "Logística", "Comercial",
]

# Pesos por status (alinhados ao classificador)
STATUS_WEIGHTS = {"CLARO": 1, "CONFUSO": 2, "CRITICO": 3}

# Heurística de canal: palavras-chave nas respostas que indicam meio de comunicação
CANAL_KEYWORDS = {
    "WhatsApp": ["whatsapp", "wpp", "zap"],
    "E-mail": ["email", "e-mail", "@"],
    "Slack/Chat": ["slack", "discord", "gchat", "google chat", "chat interno"],
    "Reunião": ["reunião", "reuniao", "call", "meet", "conferência"],
    "Drive/Sheets": ["drive", "sheets", "planilha", "google sheets"],
    "Sistema/Ferramenta": ["sistema", "plataforma", "redtrack", "vturb", "ftp"],
    "Pessoal/Verbal": ["pessoalmente", "verbalmente", "no corredor", "passar na sala"],
}

# Tipos de informação inferidos do tema da pergunta
INFO_TYPES = {
    "Métricas/KPIs": ["roi", "roas", "kpi", "métrica", "metrica", "resultado"],
    "Acessos/Credenciais": ["acesso", "senha", "login", "credencial"],
    "Processos/Estrutura": ["estrutura", "processo", "fluxo", "como funciona"],
    "Documentação": ["documento", "documentação", "instrução", "manual"],
    "Decisões/Aprovações": ["decisão", "aprovação", "autorização", "decidir"],
    "Status de Tarefas": ["status", "andamento", "progresso", "atualização"],
}


def _norm(text: str) -> str:
    if not text:
        return ""
    nfd = unicodedata.normalize("NFD", str(text))
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower().strip()


def _canonical_sector(name: str) -> str:
    """Reduz variantes a uma forma canônica."""
    if not name:
        return ""
    cleaned = re.sub(r"\([^)]*\)", "", str(name)).strip()
    n = _norm(cleaned)
    if n in {"trafego", "trafego youtube"}:
        return "Tráfego"
    if n in {"t.i", "ti", "t.i."}:
        return "T.I"
    return cleaned


def _detect_canal(text: str) -> str:
    """Detecta o canal de comunicação mencionado no texto."""
    text_n = _norm(text)
    for canal, kws in CANAL_KEYWORDS.items():
        for kw in kws:
            if _norm(kw) in text_n:
                return canal
    return "—"


def _detect_info_type(pergunta: str, resposta: str) -> str:
    """Infere o tipo de informação a partir da pergunta + resposta."""
    combined = _norm(f"{pergunta} {resposta}")
    for tipo, kws in INFO_TYPES.items():
        for kw in kws:
            if _norm(kw) in combined:
                return tipo
    return "Geral"


def _maturity(mention_count: int, dominant_status: str) -> str:
    """
    Maturidade da dependência (alinhado ao guia: 'clara o suficiente
    para registro').
    """
    if mention_count >= 3 and dominant_status == "CLARO":
        return "✅ Clara"
    if mention_count >= 2:
        return "🟡 Em formação"
    return "⚪ Suposta"


def _build_dependencies(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """
    Detecta dependências automaticamente das respostas.
    Retorna (matrix_heatmap, fluxos_detalhados, metadata).
    """
    if df.empty or "Setor" not in df.columns or "RESPOSTA LITERAL" not in df.columns:
        return pd.DataFrame(), pd.DataFrame(), {}

    response_sectors = sorted({
        _canonical_sector(s)
        for s in df["Setor"].dropna().unique()
        if _canonical_sector(s)
    })
    all_sectors = set(response_sectors) | set(EXTRA_SECTORS)
    sector_lookup = {s: _norm(s) for s in all_sectors}

    rows = sorted(response_sectors)
    cols = sorted(all_sectors)
    matrix = pd.DataFrame(0, index=rows, columns=cols, dtype=int)

    # Detalhamento por par + tipo de info
    fluxos: dict[tuple[str, str, str], dict] = {}
    metadata = {
        "total_responses": len(df),
        "responses_with_mentions": 0,
        "edges_detected": 0,
    }

    for _, row in df.iterrows():
        origin = _canonical_sector(str(row.get("Setor", "")))
        if not origin or origin not in matrix.index:
            continue

        text = str(row.get("RESPOSTA LITERAL", ""))
        text_norm = _norm(text)
        if not text_norm:
            continue

        pergunta = str(row.get("PERGUNTA FEITA", ""))
        status = str(row.get("status", "CLARO")).upper()
        weight = STATUS_WEIGHTS.get(status, 1)
        respondente = str(row.get("Nome", "")).strip() or "—"

        info_type = _detect_info_type(pergunta, text)
        canal = _detect_canal(text)

        origin_norm = _norm(origin)
        had_mention = False
        for target, target_norm in sector_lookup.items():
            if target == origin or target_norm == origin_norm:
                continue
            pattern = r"\b" + re.escape(target_norm) + r"\b"
            if re.search(pattern, text_norm):
                matrix.loc[origin, target] += weight
                metadata["edges_detected"] += 1
                had_mention = True

                key = (origin, target, info_type)
                entry = fluxos.setdefault(key, {
                    "mentions": 0, "statuses": [], "canais": set(),
                    "respondentes": set(), "evidencias": [],
                })
                entry["mentions"] += 1
                entry["statuses"].append(status)
                if canal != "—":
                    entry["canais"].add(canal)
                entry["respondentes"].add(respondente)
                if len(entry["evidencias"]) < 2:
                    entry["evidencias"].append(text[:120])

        if had_mention:
            metadata["responses_with_mentions"] += 1

    # Filtra colunas zeradas (exceto setores respondentes pra forma quadrada)
    nonzero_cols = matrix.columns[matrix.sum(axis=0) > 0].tolist()
    final_cols = sorted(set(nonzero_cols) | set(response_sectors))
    matrix = matrix[final_cols]

    # Constrói tabela de fluxos detalhados
    fluxo_rows = []
    for (origin, target, info_type), data in fluxos.items():
        worst = "CLARO"
        for s in data["statuses"]:
            if s == "CRITICO":
                worst = "CRITICO"
                break
            if s == "CONFUSO" and worst != "CRITICO":
                worst = "CONFUSO"
        canais = ", ".join(sorted(data["canais"])) if data["canais"] else "—"
        fluxo_rows.append({
            "Gerador": origin,
            "→": "→",
            "Informação": info_type,
            "Receptor": target,
            "Canal": canais,
            "Menções": data["mentions"],
            "Status": worst,
            "Maturidade": _maturity(data["mentions"], worst),
            "Respondentes": ", ".join(sorted(data["respondentes"]))[:50],
        })

    fluxos_df = pd.DataFrame(fluxo_rows)
    if not fluxos_df.empty:
        fluxos_df = fluxos_df.sort_values(
            ["Maturidade", "Menções"], ascending=[True, False]
        ).reset_index(drop=True)

    return matrix, fluxos_df, metadata


def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra ver a matriz.")
        return

    st.markdown("### Matriz de Dependências")
    st.caption(
        "Conforme **Documento 4** do projeto: registra quem gera, quem recebe "
        "e como a informação chega. Detectado **automaticamente** das respostas. "
        "Use a coluna *Maturidade* pra priorizar quais dependências já estão "
        "claras o suficiente para registro oficial."
    )

    matrix, fluxos_df, meta = _build_dependencies(df)

    if matrix.empty:
        st.warning("Não foi possível construir a matriz: dados insuficientes.")
        return

    # KPIs
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Respostas analisadas", meta.get("total_responses", 0))
    col2.metric("Com dependência", meta.get("responses_with_mentions", 0))
    col3.metric("Conexões detectadas", meta.get("edges_detected", 0))
    if not fluxos_df.empty:
        claras = (fluxos_df["Maturidade"].str.contains("Clara")).sum()
        col4.metric("Fluxos claros", int(claras))
    else:
        col4.metric("Fluxos claros", 0)

    if matrix.values.sum() == 0:
        st.info(
            "**Nenhuma dependência cruzada foi detectada nas respostas.**\n\n"
            "Possíveis razões:\n"
            "1. Respostas mencionam pessoas (nomes próprios) em vez de setores.\n"
            "2. A coleta tem poucos respondentes — quanto mais, mais dependências afloram.\n"
            "3. Sua empresa usa outros nomes (ex: 'Adm', 'Galera do design'). "
            "Adicione esses nomes em `EXTRA_SECTORS` no código."
        )
        return

    # ============ Heatmap ============
    st.markdown("#### Mapa de calor (Setor × Setor)")
    st.caption(
        "Linhas = quem **respondeu** (gerador) · Colunas = quem foi **mencionado** (receptor). "
        "Valores ponderados: CONFUSO×2, CRITICO×3."
    )
    st.dataframe(
        matrix.style.background_gradient(cmap="Reds", axis=None).format("{:.0f}"),
        use_container_width=True,
    )

    # ============ Fluxos detalhados ============
    if not fluxos_df.empty:
        st.markdown("#### Fluxos de informação detalhados")
        st.caption(
            "Cada linha é um fluxo: **gerador → tipo de informação → receptor → canal**. "
            "Ordenados por maturidade (claros primeiro)."
        )
        render_table(
            fluxos_df,
            numeric_cols=("Menções",),
        )

        # Export
        csv = fluxos_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            "Exportar fluxos (CSV)",
            data=csv,
            file_name="matriz_dependencias.csv",
            mime="text/csv",
        )

    # ============ Insights ============
    with st.expander("💡 Insights automáticos"):
        out_degree = matrix.sum(axis=1).sort_values(ascending=False)
        in_degree = matrix.sum(axis=0).sort_values(ascending=False)

        if len(out_degree) > 0 and out_degree.iloc[0] > 0:
            st.markdown(
                f"- 🔴 **Setor mais dependente**: `{out_degree.index[0]}` "
                f"({int(out_degree.iloc[0])} pontos de menções a outros)"
            )
        if len(in_degree) > 0 and in_degree.iloc[0] > 0:
            st.markdown(
                f"- 🟡 **Setor mais demandado**: `{in_degree.index[0]}` "
                f"({int(in_degree.iloc[0])} pontos)"
            )

        bidirectional = []
        for origin in matrix.index:
            for target in matrix.columns:
                if origin == target or target not in matrix.index:
                    continue
                if matrix.loc[origin, target] > 0 and matrix.loc[target, origin] > 0:
                    pair = tuple(sorted([origin, target]))
                    if pair not in bidirectional:
                        bidirectional.append(pair)
        if bidirectional:
            st.markdown("- 🔁 **Fluxos recíprocos** (mútua dependência):")
            for a, b in bidirectional:
                st.markdown(f"  - `{a}` ⇄ `{b}`")

        if not fluxos_df.empty:
            sem_canal = (fluxos_df["Canal"] == "—").sum()
            if sem_canal > 0:
                st.markdown(
                    f"- ⚠️ **{int(sem_canal)} fluxos sem canal identificado** — "
                    "vale aprofundar pra entender como a informação está chegando."
                )
