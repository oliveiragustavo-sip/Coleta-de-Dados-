"""Aba Glossário: dicionário de keywords + termos auto-descobertos."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from ..term_extraction import (
    DiscoveredTerm,
    extract_bigrams,
    extract_nomes,
    extract_setores_mencionados,
    extract_siglas,
    suggest_action,
)
from ._table_helpers import render_table

# ============================================================================
# Glossário fixo (curado manualmente — keywords usadas pelo classificador)
# ============================================================================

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


# ============================================================================
# Renderização
# ============================================================================

def _format_status_badge(status: str) -> str:
    """Pequeno emoji-prefix por status pra leitura visual rápida."""
    return {
        "CRITICO": "🔴 Crítico",
        "CONFUSO": "🟡 Confuso",
        "CLARO": "🟢 Claro",
        "MISTO": "⚪ Misto",
    }.get(status, status)


def _terms_to_dataframe(
    terms: list[DiscoveredTerm], include_examples: bool = True
) -> pd.DataFrame:
    """Converte lista de DiscoveredTerm em DataFrame pra renderizar."""
    if not terms:
        return pd.DataFrame()

    rows = []
    for t in terms:
        row = {
            "Termo": t.term,
            "Frequência": t.frequency,
            "Status dominante": _format_status_badge(t.dominant_status),
            "Aparece em": ", ".join(t.sectors) if t.sectors else "—",
            "Ação sugerida": suggest_action(t),
        }
        if include_examples and t.examples:
            example = t.examples[0]
            if len(example) > 90:
                example = example[:90] + "…"
            row["Exemplo"] = example
        rows.append(row)
    return pd.DataFrame(rows)


def _render_fixed_glossary(df: pd.DataFrame) -> None:
    """Glossário fixo — termos curados que viram gatilhos do classificador."""
    st.markdown("### 📚 Glossário Fixo (Gatilhos do Classificador)")
    st.caption(
        "Termos curados manualmente que disparam a classificação automática "
        "de gaps. Itens marcados com ⭐ foram detectados nos dados atuais."
    )

    # Frequência observada nos dados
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
            "Termo": ("⭐ " if freq.get(kw.lower(), 0) > 0 else "") + kw,
            "Classificação": info["categoria"],
            "Significado": info["significado"],
            "Ação sugerida": info["acao"],
            "Frequência": freq.get(kw.lower(), 0),
        })

    table = pd.DataFrame(rows).sort_values(
        ["Classificação", "Frequência"], ascending=[True, False]
    )
    render_table(table, numeric_cols=("Frequência",))


def _render_section(
    title: str,
    description: str,
    terms: list[DiscoveredTerm],
    icon: str = "🔍",
) -> None:
    """Renderiza uma seção de termos auto-descobertos."""
    if not terms:
        return

    n = len(terms)
    st.markdown(f"#### {icon} {title}  `{n} detectado{'s' if n != 1 else ''}`")
    st.caption(description)

    table = _terms_to_dataframe(terms)
    render_table(table, numeric_cols=("Frequência",))


def render(df: pd.DataFrame) -> None:
    # ====== 1) Glossário fixo ======
    _render_fixed_glossary(df)

    if df.empty:
        return

    # ====== 2) Auto-descoberta ======
    st.markdown("---")
    st.markdown("### 🤖 Auto-descobertos da Resposta de Log")
    st.caption(
        "Termos extraídos automaticamente das respostas literais. "
        "Útil pra identificar candidatos a novos itens do glossário oficial."
    )

    siglas = extract_siglas(df)
    nomes = extract_nomes(df)
    bigrams = extract_bigrams(df, min_freq=2)
    setores = extract_setores_mencionados(df)

    total = len(siglas) + len(nomes) + len(bigrams) + len(setores)
    if total == 0:
        st.info(
            "Nenhum termo significativo detectado nas respostas. "
            "Pode ser que a base ainda esteja muito pequena."
        )
        return

    # KPI strip
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Siglas", len(siglas))
    col2.metric("Nomes", len(nomes))
    col3.metric("Bigramas", len(bigrams))
    col4.metric("Setores", len(setores))

    _render_section(
        "Siglas e termos técnicos",
        "Acrônimos detectados nas respostas. Quando aparecem em respostas "
        "CRITICO/CONFUSO, são candidatos a entrar no glossário oficial.",
        siglas,
        icon="🔤",
    )

    _render_section(
        "Pessoas e referências",
        "Nomes próprios mencionados — geralmente representam quem é "
        "fonte/destino de informação. Mapear papéis ajuda a documentar processos.",
        nomes,
        icon="👤",
    )

    _render_section(
        "Termos correlacionados (bigramas)",
        "Pares de palavras que aparecem juntas com frequência. "
        "Os que aparecem mais em respostas com gap são bons candidatos "
        "a novos gatilhos do classificador.",
        bigrams,
        icon="🔗",
    )

    _render_section(
        "Setores referenciados",
        "Setores que outros respondentes mencionaram nas respostas. "
        "Cada menção indica uma dependência informacional cross-setor.",
        setores,
        icon="🏢",
    )

    # ====== 3) Sugestões pro glossário oficial ======
    st.markdown("---")
    st.markdown("### 💡 Candidatos a entrar no Glossário Fixo")
    st.caption(
        "Termos auto-descobertos que aparecem em respostas CRITICO ou CONFUSO. "
        "Estes são os candidatos mais fortes pra virarem novos gatilhos do classificador."
    )

    candidates: list[DiscoveredTerm] = []
    for terms in (siglas, nomes, bigrams):
        for t in terms:
            if t.dominant_status in ("CRITICO", "CONFUSO"):
                candidates.append(t)

    if not candidates:
        st.success(
            "Nenhum candidato urgente — os termos auto-descobertos estão "
            "majoritariamente em respostas CLARO."
        )
    else:
        candidates.sort(
            key=lambda t: (
                0 if t.dominant_status == "CRITICO" else 1,
                -t.frequency,
            )
        )
        cand_df = _terms_to_dataframe(candidates)
        render_table(cand_df, numeric_cols=("Frequência",))
