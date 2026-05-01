"""Aba Documentação Oficial: Base de Conhecimento consolidada.

Compila Síntese Setorial + Glossário + Plano de Ação em um documento
estruturado e exporta como `.md` ou `.pdf` (via reportlab).
"""

from __future__ import annotations

from datetime import datetime
from io import BytesIO

import pandas as pd
import streamlit as st

from .glossario import GLOSSARIO


# ============================================================================
# Builder do conteúdo (formato neutro, depois converte pra md/pdf)
# ============================================================================

def _build_sections(df: pd.DataFrame) -> dict:
    """Constrói as seções do documento como dicts neutros."""
    if df.empty:
        return {
            "header": {
                "title": "Base de Conhecimento — GapOps",
                "subtitle": "Documento gerado sem dados carregados.",
                "generated_at": datetime.now().strftime("%d/%m/%Y às %H:%M"),
            },
            "sintese": {"total": 0, "crit": 0, "conf": 0, "claro": 0, "by_sector": []},
            "glossario": [],
            "plano": [],
        }

    total = len(df)
    crit = int((df["status"] == "CRITICO").sum())
    conf = int((df["status"] == "CONFUSO").sum())
    claro = int((df["status"] == "CLARO").sum())

    # Síntese setorial
    by_sector_df = (
        df.groupby(["Setor", "status"]).size().unstack(fill_value=0)
    )
    for col in ("CRITICO", "CONFUSO", "CLARO"):
        if col not in by_sector_df.columns:
            by_sector_df[col] = 0
    by_sector_df = by_sector_df[["CRITICO", "CONFUSO", "CLARO"]]
    by_sector_df["Total"] = by_sector_df.sum(axis=1)
    by_sector_df = by_sector_df.sort_values("CRITICO", ascending=False)
    by_sector = [
        {"setor": idx, "crit": int(r["CRITICO"]), "conf": int(r["CONFUSO"]),
         "claro": int(r["CLARO"]), "total": int(r["Total"])}
        for idx, r in by_sector_df.iterrows()
    ]

    # Glossário (só termos que aparecem nos dados)
    detected: set[str] = set()
    for kw_str in df.get("matched_keywords", pd.Series([])).dropna():
        for k in str(kw_str).split(","):
            k = k.strip().lower()
            if k:
                detected.add(k)

    glossario_section = []
    for kw, info in GLOSSARIO.items():
        glossario_section.append({
            "termo": kw,
            "categoria": info["categoria"],
            "significado": info["significado"],
            "acao": info["acao"],
            "presente": kw.lower() in detected,
        })

    # Plano de ação (gaps abertos)
    visible = df[df["status"] != "CLARO"].copy()
    plano = []
    for _, r in visible.iterrows():
        plano.append({
            "prioridade": "P0 — Imediata" if r["status"] == "CRITICO" else "P1 — Curto prazo",
            "responsavel": str(r["Setor"]),
            "tema": str(r["PERGUNTA FEITA"])[:200],
            "evidencia": str(r["RESPOSTA LITERAL"])[:300],
            "gatilho": str(r.get("matched_keywords", "")).strip(),
            "respondente": str(r["Nome"]),
        })
    # Ordena: P0 antes de P1
    plano.sort(key=lambda x: (0 if x["prioridade"].startswith("P0") else 1))

    return {
        "header": {
            "title": "Base de Conhecimento — Operacional",
            "subtitle": "Mapa de gaps, glossário operacional e plano de ação consolidado.",
            "generated_at": datetime.now().strftime("%d/%m/%Y às %H:%M"),
        },
        "sintese": {
            "total": total, "crit": crit, "conf": conf, "claro": claro,
            "by_sector": by_sector,
        },
        "glossario": glossario_section,
        "plano": plano,
    }


# ============================================================================
# Markdown export
# ============================================================================

def to_markdown(sections: dict) -> str:
    h = sections["header"]
    s = sections["sintese"]

    lines = [
        f"# {h['title']}",
        "",
        f"_{h['subtitle']}_",
        "",
        f"**Gerado em:** {h['generated_at']}",
        "",
        "---",
        "",
        "## 1. Síntese Setorial",
        "",
        f"- **Total de respostas analisadas:** {s['total']}",
        f"- 🔴 **Críticos:** {s['crit']}",
        f"- 🟡 **Confusos:** {s['conf']}",
        f"- 🟢 **Claros:** {s['claro']}",
        "",
    ]

    if s["by_sector"]:
        lines.append("### Distribuição por setor")
        lines.append("")
        lines.append("| Setor | 🔴 Crít. | 🟡 Conf. | 🟢 Claro | Total |")
        lines.append("|-------|---------:|---------:|---------:|------:|")
        for r in s["by_sector"]:
            lines.append(
                f"| {r['setor']} | {r['crit']} | {r['conf']} | "
                f"{r['claro']} | {r['total']} |"
            )
        lines.append("")

    lines.extend([
        "---",
        "",
        "## 2. Glossário Operacional",
        "",
        "Termos identificados como gatilhos de comunicação ineficiente:",
        "",
    ])
    for g in sections["glossario"]:
        marker = " ⭐" if g["presente"] else ""
        lines.extend([
            f"### {g['termo']}{marker}",
            "",
            f"- **Categoria:** {g['categoria']}",
            f"- **Significado:** {g['significado']}",
            f"- **Ação sugerida:** {g['acao']}",
            "",
        ])
    if any(g["presente"] for g in sections["glossario"]):
        lines.extend([
            "_⭐ = termo detectado nos dados atuais._",
            "",
        ])

    lines.extend([
        "---",
        "",
        "## 3. Plano de Ação",
        "",
    ])

    plano = sections["plano"]
    if not plano:
        lines.extend(["_Nenhum item de ação aberto. Todos os respondentes estão CLARO._", ""])
    else:
        lines.append(f"Total de itens: **{len(plano)}**")
        lines.append("")
        for i, p in enumerate(plano, 1):
            lines.extend([
                f"### {i}. [{p['prioridade']}] {p['tema']}",
                "",
                f"- **Responsável:** {p['responsavel']}",
                f"- **Respondente:** {p['respondente']}",
                f"- **Evidência:** \"{p['evidencia']}\"",
            ])
            if p["gatilho"]:
                lines.append(f"- **Gatilho:** `{p['gatilho']}`")
            lines.append("")

    lines.extend([
        "---",
        "",
        "_Documento gerado automaticamente pelo painel **GapOps**._",
        "",
    ])

    return "\n".join(lines)


# ============================================================================
# PDF export (reportlab)
# ============================================================================

def to_pdf(sections: dict) -> bytes:
    """Gera PDF estruturado via reportlab. Cross-platform, sem deps nativas."""
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import cm
    from reportlab.lib import colors
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
    )

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf, pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2 * cm, bottomMargin=2 * cm,
        title=sections["header"]["title"],
    )

    styles = getSampleStyleSheet()

    # Estilos custom (dark accent + clean typography)
    style_title = ParagraphStyle(
        "Title", parent=styles["Title"],
        fontSize=22, leading=26, textColor=colors.HexColor("#111827"),
        spaceAfter=6, alignment=0,
    )
    style_subtitle = ParagraphStyle(
        "Subtitle", parent=styles["Normal"],
        fontSize=11, leading=14, textColor=colors.HexColor("#6b7280"),
        spaceAfter=4, italic=True,
    )
    style_meta = ParagraphStyle(
        "Meta", parent=styles["Normal"],
        fontSize=9, textColor=colors.HexColor("#9ca3af"),
        spaceAfter=18,
    )
    style_h2 = ParagraphStyle(
        "H2", parent=styles["Heading2"],
        fontSize=15, leading=20, textColor=colors.HexColor("#111827"),
        spaceBefore=18, spaceAfter=8, borderPadding=(0, 0, 6, 0),
    )
    style_h3 = ParagraphStyle(
        "H3", parent=styles["Heading3"],
        fontSize=12, leading=16, textColor=colors.HexColor("#1f2937"),
        spaceBefore=12, spaceAfter=4,
    )
    style_body = ParagraphStyle(
        "Body", parent=styles["Normal"],
        fontSize=10, leading=14, textColor=colors.HexColor("#374151"),
        spaceAfter=4,
    )
    style_kpi_label = ParagraphStyle(
        "KPILabel", parent=styles["Normal"],
        fontSize=8, textColor=colors.HexColor("#6b7280"),
        alignment=1,
    )
    style_kpi_value = ParagraphStyle(
        "KPIValue", parent=styles["Normal"],
        fontSize=18, textColor=colors.HexColor("#111827"),
        alignment=1, spaceAfter=2,
    )

    flow = []
    h = sections["header"]

    # Header
    flow.append(Paragraph(h["title"], style_title))
    flow.append(Paragraph(h["subtitle"], style_subtitle))
    flow.append(Paragraph(f"Gerado em {h['generated_at']}", style_meta))

    # ---------------- 1. SÍNTESE ----------------
    flow.append(Paragraph("1. Síntese Setorial", style_h2))

    s = sections["sintese"]

    # KPI strip (4 mini-cards via tabela)
    kpi_data = [
        [
            Paragraph(f"<b>{s['total']}</b>", style_kpi_value),
            Paragraph(f"<b><font color='#dc2626'>{s['crit']}</font></b>", style_kpi_value),
            Paragraph(f"<b><font color='#d97706'>{s['conf']}</font></b>", style_kpi_value),
            Paragraph(f"<b><font color='#16a34a'>{s['claro']}</font></b>", style_kpi_value),
        ],
        [
            Paragraph("Total", style_kpi_label),
            Paragraph("Críticos", style_kpi_label),
            Paragraph("Confusos", style_kpi_label),
            Paragraph("Claros", style_kpi_label),
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[4 * cm] * 4)
    kpi_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#f9fafb")),
        ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
        ("TOPPADDING", (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    flow.append(kpi_table)
    flow.append(Spacer(1, 14))

    # Tabela por setor
    if s["by_sector"]:
        flow.append(Paragraph("Distribuição por setor", style_h3))
        sector_table_data = [["Setor", "Críticos", "Confusos", "Claros", "Total"]]
        for r in s["by_sector"]:
            sector_table_data.append([
                r["setor"], str(r["crit"]), str(r["conf"]),
                str(r["claro"]), str(r["total"]),
            ])
        sector_table = Table(sector_table_data, colWidths=[5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm, 2.5 * cm])
        sector_table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, 0), 9),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("ALIGN", (0, 0), (0, -1), "LEFT"),
            ("FONTSIZE", (0, 1), (-1, -1), 9),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f9fafb")]),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#e5e7eb")),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ]))
        flow.append(sector_table)

    # ---------------- 2. GLOSSÁRIO ----------------
    flow.append(PageBreak())
    flow.append(Paragraph("2. Glossário Operacional", style_h2))
    flow.append(Paragraph(
        "Termos identificados como gatilhos de comunicação ineficiente. "
        "Itens marcados com ★ foram detectados nos dados atuais.",
        style_body,
    ))
    flow.append(Spacer(1, 8))

    for g in sections["glossario"]:
        marker = " ★" if g["presente"] else ""
        flow.append(Paragraph(f"{g['termo']}{marker}", style_h3))
        flow.append(Paragraph(f"<b>Categoria:</b> {g['categoria']}", style_body))
        flow.append(Paragraph(f"<b>Significado:</b> {g['significado']}", style_body))
        flow.append(Paragraph(f"<b>Ação sugerida:</b> {g['acao']}", style_body))
        flow.append(Spacer(1, 4))

    # ---------------- 3. PLANO ----------------
    flow.append(PageBreak())
    flow.append(Paragraph("3. Plano de Ação", style_h2))

    plano = sections["plano"]
    if not plano:
        flow.append(Paragraph(
            "<i>Nenhum item de ação aberto. Todos os respondentes estão CLARO.</i>",
            style_body,
        ))
    else:
        flow.append(Paragraph(f"Total de itens: <b>{len(plano)}</b>", style_body))
        flow.append(Spacer(1, 8))

        for i, p in enumerate(plano, 1):
            color = "#dc2626" if p["prioridade"].startswith("P0") else "#d97706"
            flow.append(Paragraph(
                f"<b><font color='{color}'>[{p['prioridade']}]</font></b> "
                f"{i}. {_escape_html(p['tema'])}",
                style_h3,
            ))
            flow.append(Paragraph(
                f"<b>Responsável:</b> {_escape_html(p['responsavel'])} · "
                f"<b>Respondente:</b> {_escape_html(p['respondente'])}",
                style_body,
            ))
            flow.append(Paragraph(
                f"<b>Evidência:</b> <i>\"{_escape_html(p['evidencia'])}\"</i>",
                style_body,
            ))
            if p["gatilho"]:
                flow.append(Paragraph(
                    f"<b>Gatilho:</b> {_escape_html(p['gatilho'])}",
                    style_body,
                ))
            flow.append(Spacer(1, 8))

    # Footer
    flow.append(Spacer(1, 24))
    flow.append(Paragraph(
        "<i>Documento gerado automaticamente pelo painel GapOps.</i>",
        style_meta,
    ))

    doc.build(flow)
    return buf.getvalue()


def _escape_html(text: str) -> str:
    """Escapa caracteres HTML problemáticos pro reportlab."""
    return (
        str(text)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


# ============================================================================
# UI render
# ============================================================================

def render(df: pd.DataFrame) -> None:
    if df.empty:
        st.info("Carregue dados pra gerar a documentação.")
        return

    sections = _build_sections(df)

    # Botão de geração + downloads
    col1, col2, col3 = st.columns([2, 1, 1])

    with col1:
        if st.button(
            "Gerar Documentação Oficial",
            type="primary",
            use_container_width=True,
            key="doc_generate",
        ):
            st.session_state.doc_generated = True

    md_content = to_markdown(sections)

    with col2:
        st.download_button(
            "Baixar .md",
            data=md_content.encode("utf-8"),
            file_name=f"base-conhecimento-{datetime.now().strftime('%Y%m%d')}.md",
            mime="text/markdown",
            use_container_width=True,
            key="doc_dl_md",
        )

    with col3:
        try:
            pdf_bytes = to_pdf(sections)
            st.download_button(
                "Baixar .pdf",
                data=pdf_bytes,
                file_name=f"base-conhecimento-{datetime.now().strftime('%Y%m%d')}.pdf",
                mime="application/pdf",
                use_container_width=True,
                key="doc_dl_pdf",
            )
        except Exception as e:
            st.error(f"Erro ao gerar PDF: {e}")

    # Preview do documento na tela
    st.markdown("---")
    show_preview = st.session_state.get("doc_generated", True)
    if show_preview:
        st.markdown(md_content)
