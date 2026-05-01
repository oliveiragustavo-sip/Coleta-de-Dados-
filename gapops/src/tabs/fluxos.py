"""Aba Mapa de Fluxos: fluxograma de dependências entre setores.

Lê a "Matriz de Dependências" (já calculada a partir das respostas) e gera
automaticamente um fluxograma Mermaid mostrando:

    [Setor Origem] --|tema mencionado|--> [Setor Destino]

Onde "Setor Origem" é quem deu a resposta e "Setor Destino" é o setor
mencionado dentro da resposta literal.
"""

from __future__ import annotations

import re

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components

try:
    import streamlit_mermaid as stmd
    HAS_MERMAID = True
except ImportError:  # pragma: no cover
    HAS_MERMAID = False


def _build_flow_edges(df: pd.DataFrame) -> list[tuple[str, str, str, int]]:
    """
    Extrai arestas do fluxograma: (origem, destino, tema, peso).

    Tema vem da PERGUNTA FEITA (resumida em até 3 palavras).
    Peso é a quantidade de menções daquele par origem→destino.
    """
    if df.empty:
        return []

    sectors = sorted(df["Setor"].dropna().unique().tolist())
    if not sectors:
        return []

    # Considera só gaps (CRITICO + CONFUSO) — CLARO não tem fluxo problemático
    gaps = df[df["status"] != "CLARO"]

    edges: dict[tuple[str, str], dict] = {}

    for _, row in gaps.iterrows():
        origin = row["Setor"]
        text = str(row["RESPOSTA LITERAL"]).lower()
        pergunta = str(row["PERGUNTA FEITA"]).strip()

        # Extrai tema da pergunta (palavras-chave, max 4 palavras)
        tema = _extract_theme(pergunta)

        for other in sectors:
            if other == origin:
                continue
            pattern = r"\b" + re.escape(other.lower()) + r"\b"
            if re.search(pattern, text):
                key = (origin, other)
                if key not in edges:
                    edges[key] = {"tema": tema, "peso": 0}
                edges[key]["peso"] += 1

    return [
        (origin, target, info["tema"], info["peso"])
        for (origin, target), info in edges.items()
    ]


def _extract_theme(pergunta: str) -> str:
    """Extrai um tema curto (max 24 chars) da pergunta."""
    if not pergunta:
        return "info"
    # Remove pontuação e pega palavras significativas
    words = re.findall(r"\w+", pergunta)
    stopwords = {
        "que", "qual", "como", "voce", "você", "do", "da", "de", "o", "a",
        "é", "para", "pra", "com", "em", "no", "na", "se", "foi", "tem",
        "ou", "e", "os", "as", "um", "uma", "ao", "aos", "às", "sobre",
    }
    significant = [
        w for w in words
        if len(w) > 3 and w.lower() not in stopwords
    ]
    if not significant:
        return "info"
    short = " ".join(significant[:3])
    return short[:24] + ("…" if len(short) > 24 else "")


def _sanitize_id(name: str) -> str:
    """Mermaid IDs precisam ser alphanumeric. Converte 'T.I' → 'T_I'."""
    return re.sub(r"\W+", "_", name).strip("_") or "node"


def _build_mermaid(edges: list[tuple[str, str, str, int]]) -> str:
    """Constrói o código Mermaid do fluxograma."""
    if not edges:
        return ""

    # Coleta nós únicos
    nodes: set[str] = set()
    for origin, target, _, _ in edges:
        nodes.add(origin)
        nodes.add(target)

    lines = ["graph LR"]

    # Declara os nós com label
    for node in sorted(nodes):
        node_id = _sanitize_id(node)
        lines.append(f'    {node_id}["<b>{node}</b>"]')

    # Declara as arestas
    for origin, target, tema, peso in edges:
        oid = _sanitize_id(origin)
        tid = _sanitize_id(target)
        # Espessura via número de hífens (Mermaid syntax)
        arrow = "-->" if peso == 1 else "==>"
        label = f"{tema} ({peso})" if peso > 1 else tema
        lines.append(f'    {oid} {arrow}|"{label}"| {tid}')

    # Estilização Tailwind-like (cores hex direto, Mermaid não suporta classes Tailwind)
    lines.append("")
    lines.append("    classDef default fill:#11151e,stroke:#374151,color:#e5e7eb,stroke-width:1.5px")
    lines.append("    linkStyle default stroke:#facc15,stroke-width:2px,color:#facc15")

    return "\n".join(lines)


def _build_mindmap(df: pd.DataFrame) -> str:
    """
    Constrói um mapa mental Mermaid (estilo NotebookLM) a partir dos dados.

    Estratégia de segurança:
    - Todos os labels com texto livre são envoltos em aspas duplas dentro do shape
      (ex: ["Texto com (qualquer) coisa"] ) que é o jeito documentado de
      passar texto livre sem confundir o parser.
    - Aspas internas no texto viram aspas simples.
    """
    if df.empty:
        return ""

    gaps = df[df["status"] != "CLARO"]
    if gaps.empty:
        return ""

    setor_gaps: dict[str, list[dict]] = {}
    for _, row in gaps.iterrows():
        setor = str(row["Setor"]).strip()
        if not setor:
            continue
        tema = _extract_theme(str(row["PERGUNTA FEITA"]))
        evidence = str(row["RESPOSTA LITERAL"]).strip()
        if len(evidence) > 50:
            evidence = evidence[:50] + "…"
        setor_gaps.setdefault(setor, []).append({
            "status": row["status"],
            "tema": tema,
            "evidence": evidence,
        })

    if not setor_gaps:
        return ""

    lines = [
        "mindmap",
        '  root(("Gaps Operacionais"))',
    ]

    def severity_score(items: list[dict]) -> int:
        return -sum(3 if i["status"] == "CRITICO" else 1 for i in items)

    sorted_sectors = sorted(setor_gaps.items(), key=lambda kv: severity_score(kv[1]))

    for setor, items in sorted_sectors:
        crit_n = sum(1 for i in items if i["status"] == "CRITICO")
        conf_n = sum(1 for i in items if i["status"] == "CONFUSO")

        # Badge ASCII no nome do setor
        badge_parts = []
        if crit_n:
            badge_parts.append(f"{crit_n} crit")
        if conf_n:
            badge_parts.append(f"{conf_n} conf")
        badge_str = f" — {' / '.join(badge_parts)}" if badge_parts else ""

        # Setor: retângulo, label com aspas
        setor_label = _quote_safe(f"{setor}{badge_str}")
        lines.append(f"    [{setor_label}]")

        # Agrupa temas duplicados
        tema_groups: dict[tuple[str, str], list[str]] = {}
        for item in items:
            key = (item["tema"], item["status"])
            tema_groups.setdefault(key, []).append(item["evidence"])

        for (tema, status), evidences in tema_groups.items():
            count = len(evidences)
            label = f"{tema}{f' ({count}x)' if count > 1 else ''}"
            shape = _shape_for_status(status, label)
            lines.append(f"      {shape}")

            # Evidências como folhas — dentro de retângulo com aspas (formato seguro)
            for ev in evidences[:2]:
                if ev:
                    lines.append(f"        [{_quote_safe(ev)}]")

    return "\n".join(lines)


def _quote_safe(text: str) -> str:
    """
    Envolve o texto em aspas duplas, escapando aspas internas.
    Esse é o formato documentado pra texto livre em labels Mermaid.
    """
    cleaned = (
        str(text)
        .replace('"', "'")     # aspas duplas viram simples (única forma segura)
        .replace("\n", " ")
        .replace("\r", " ")
    )
    cleaned = " ".join(cleaned.split()).strip()
    return f'"{cleaned}"'


def _safe_mindmap_label(text: str) -> str:
    """ID seguro pro mindmap (mantido por compatibilidade)."""
    return re.sub(r"\W+", "_", text).strip("_") or "node"


def _escape_mm(text: str) -> str:
    """
    Mantido por compatibilidade com outras funções.
    Pra labels novos preferir _quote_safe (envolve em aspas).
    """
    return _quote_safe(text).strip('"')


def _shape_for_status(status: str, label: str) -> str:
    """
    Retorna nó com shape válido do Mermaid mindmap, com label entre aspas.

    Formas usadas:
        ["text"]      retângulo (CLARO ou genérico)
        ("text")      retângulo arredondado (CONFUSO)
        {{"text"}}    hexágono (CRITICO — visual de alerta)
    """
    safe_label = _quote_safe(f"[{status}] {label}" if status != "CLARO" else label)
    if status == "CRITICO":
        return f"{{{{{safe_label}}}}}"
    if status == "CONFUSO":
        return f"({safe_label})"
    return f"({safe_label})"


def _build_gap_edges(df: pd.DataFrame) -> list[tuple[str, str, str, int]]:
    """
    Modo fallback (fluxograma): quando não há menções entre setores,
    constrói arestas [Tema] -> [Setor com gap].
    """
    if df.empty:
        return []

    gaps = df[df["status"] != "CLARO"]
    if gaps.empty:
        return []

    edges: dict[tuple[str, str], dict] = {}

    for _, row in gaps.iterrows():
        setor = str(row["Setor"]).strip()
        pergunta = str(row["PERGUNTA FEITA"]).strip()
        if not pergunta or not setor:
            continue
        tema = _extract_theme(pergunta)
        key = (tema, setor)
        if key not in edges:
            edges[key] = {"label": row["status"], "peso": 0}
        edges[key]["peso"] += 1

    return [
        (origin, target, info["label"], info["peso"])
        for (origin, target), info in edges.items()
    ]
    """
    Modo fallback: quando não há menções entre setores nas respostas,
    constrói arestas mostrando [Pergunta] -> [Setor com gap].

    Mostra onde cada tema está gerando gaps, mesmo sem dependência cruzada.
    """
    if df.empty:
        return []

    gaps = df[df["status"] != "CLARO"]
    if gaps.empty:
        return []

    edges: dict[tuple[str, str], dict] = {}

    for _, row in gaps.iterrows():
        setor = str(row["Setor"]).strip()
        pergunta = str(row["PERGUNTA FEITA"]).strip()
        if not pergunta or not setor:
            continue
        tema = _extract_theme(pergunta)
        # Aresta: Tema -> Setor (mostra o tema chegando no setor com gap)
        key = (tema, setor)
        if key not in edges:
            edges[key] = {"label": row["status"], "peso": 0}
        edges[key]["peso"] += 1

    return [
        (origin, target, info["label"], info["peso"])
        for (origin, target), info in edges.items()
    ]


def _build_mermaid_gap_mode(edges: list[tuple[str, str, str, int]]) -> str:
    """Mermaid pro modo gap (Tema -> Setor)."""
    if not edges:
        return ""

    themes: set[str] = set()
    sectors: set[str] = set()
    for origin, target, _, _ in edges:
        themes.add(origin)
        sectors.add(target)

    lines = ["graph LR"]

    # Subgraph dos temas
    lines.append('    subgraph TEMAS["📋 Temas"]')
    for t in sorted(themes):
        tid = "T_" + _sanitize_id(t)
        lines.append(f'        {tid}["{t}"]')
    lines.append("    end")

    # Subgraph dos setores
    lines.append('    subgraph SETORES["🏢 Setores afetados"]')
    for s in sorted(sectors):
        sid = "S_" + _sanitize_id(s)
        lines.append(f'        {sid}["<b>{s}</b>"]')
    lines.append("    end")

    # Arestas
    for origin, target, label, peso in edges:
        oid = "T_" + _sanitize_id(origin)
        sid = "S_" + _sanitize_id(target)
        # Cor da aresta depende do status
        arrow_label = f"{label} ({peso})" if peso > 1 else label
        lines.append(f'    {oid} -->|"{arrow_label}"| {sid}')

    # Estilização
    lines.append("")
    lines.append("    classDef default fill:#11151e,stroke:#374151,color:#e5e7eb,stroke-width:1.5px")
    lines.append("    style TEMAS fill:#0a0d14,stroke:#1f2937,color:#9ca3af")
    lines.append("    style SETORES fill:#0a0d14,stroke:#1f2937,color:#9ca3af")

    return "\n".join(lines)



def _render_flowchart(mermaid_code: str, edges_df: pd.DataFrame, mode_key: str) -> None:
    """Renderiza o fluxograma com controle de altura + downloads SVG/PNG/MMD."""
    # Controle de altura (preferência do usuário fica no session_state)
    state_key = f"flowchart_height_{mode_key}"
    if state_key not in st.session_state:
        st.session_state[state_key] = 800

    col_size, col_dl_mmd, col_dl_svg, col_dl_html = st.columns([2, 1, 1, 1])

    with col_size:
        height = st.slider(
            "Altura do fluxograma",
            min_value=400,
            max_value=2000,
            step=100,
            value=st.session_state[state_key],
            key=f"slider_{state_key}",
            label_visibility="collapsed",
        )
        st.session_state[state_key] = height

    # Download .mmd (código Mermaid puro)
    with col_dl_mmd:
        st.download_button(
            "Baixar .mmd",
            data=mermaid_code.encode("utf-8"),
            file_name=f"fluxograma-{mode_key}.mmd",
            mime="text/plain",
            use_container_width=True,
            key=f"dl_mmd_{mode_key}",
            help="Código-fonte Mermaid (abre em mermaid.live, Notion, GitHub...)",
        )

    # Download .svg (renderizado client-side via JS)
    with col_dl_svg:
        st.download_button(
            "Baixar .svg",
            data=_build_svg_export_html(mermaid_code).encode("utf-8"),
            file_name=f"fluxograma-{mode_key}.html",
            mime="text/html",
            use_container_width=True,
            key=f"dl_svg_{mode_key}",
            help="HTML que renderiza o SVG no navegador (abra e clique em 'Salvar SVG')",
        )

    # Download HTML standalone
    with col_dl_html:
        st.download_button(
            "Baixar .html",
            data=_build_standalone_html(mermaid_code).encode("utf-8"),
            file_name=f"fluxograma-{mode_key}.html",
            mime="text/html",
            use_container_width=True,
            key=f"dl_html_{mode_key}",
            help="Página HTML standalone com o fluxograma renderizado",
        )

    # Renderiza o fluxograma na altura escolhida
    stmd.st_mermaid(mermaid_code, height=f"{height}px")

    # Expanders limpos (sem ícone Material vazado)
    with st.expander("Ver dados do fluxograma (tabela)"):
        from ._table_helpers import render_table
        numeric_col = "Menções" if "Menções" in edges_df.columns else "Ocorrências"
        render_table(edges_df, numeric_cols=(numeric_col,))

    with st.expander("Ver código Mermaid (copy-paste)"):
        st.code(mermaid_code, language="text")
        st.caption(
            "Cole este código em qualquer renderizador Mermaid "
            "(mermaid.live, GitHub, Notion, Obsidian etc)."
        )


def _build_standalone_html(mermaid_code: str) -> str:
    """HTML standalone com Mermaid embutido — abre direto no navegador."""
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>GapOps · Fluxograma</title>
<style>
body {{
    margin: 0;
    padding: 32px;
    background: #0a0d14;
    color: #e5e7eb;
    font-family: 'Inter', -apple-system, sans-serif;
    min-height: 100vh;
}}
h1 {{ font-size: 20px; margin: 0 0 24px; color: #facc15; }}
.diagram {{
    background: #11151e;
    border: 1px solid #1f2937;
    border-radius: 12px;
    padding: 24px;
    overflow: auto;
}}
</style>
</head>
<body>
<h1>GapOps · Fluxograma de Dependências</h1>
<div class="diagram">
<pre class="mermaid">
{mermaid_code}
</pre>
</div>
<script type="module">
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
mermaid.initialize({{ startOnLoad: true, theme: 'dark' }});
</script>
</body>
</html>
"""


def _build_svg_export_html(mermaid_code: str) -> str:
    """HTML com botão pra exportar o SVG renderizado."""
    safe_code = mermaid_code.replace("`", "\\`").replace("\\", "\\\\")
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>GapOps · Exportar SVG</title>
<style>
body {{
    margin: 0; padding: 24px;
    background: #0a0d14; color: #e5e7eb;
    font-family: 'Inter', -apple-system, sans-serif;
}}
h1 {{ color: #facc15; font-size: 20px; margin: 0 0 16px; }}
button {{
    background: #facc15; color: #0a0d14;
    border: none; padding: 10px 18px; border-radius: 8px;
    font-weight: 600; cursor: pointer; font-size: 14px;
    margin-right: 8px;
}}
button:hover {{ background: #eab308; }}
.diagram {{ background: #11151e; border: 1px solid #1f2937; border-radius: 12px; padding: 24px; margin-top: 16px; }}
.actions {{ display: flex; gap: 8px; }}
</style>
</head>
<body>
<h1>GapOps · Fluxograma</h1>
<div class="actions">
  <button onclick="downloadSVG()">📥 Baixar SVG</button>
  <button onclick="downloadPNG()">📥 Baixar PNG</button>
</div>
<div class="diagram">
<pre class="mermaid" id="diagram">
{mermaid_code}
</pre>
</div>
<script type="module">
import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
mermaid.initialize({{ startOnLoad: true, theme: 'dark' }});
</script>
<script>
function downloadSVG() {{
    const svg = document.querySelector('#diagram svg');
    if (!svg) {{ alert('Aguarde o fluxograma renderizar.'); return; }}
    const data = new XMLSerializer().serializeToString(svg);
    const blob = new Blob([data], {{ type: 'image/svg+xml' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url; a.download = 'fluxograma.svg'; a.click();
    URL.revokeObjectURL(url);
}}
function downloadPNG() {{
    const svg = document.querySelector('#diagram svg');
    if (!svg) {{ alert('Aguarde o fluxograma renderizar.'); return; }}
    const data = new XMLSerializer().serializeToString(svg);
    const img = new Image();
    img.onload = () => {{
        const canvas = document.createElement('canvas');
        const scale = 2; // 2x pra alta resolução
        canvas.width = img.width * scale;
        canvas.height = img.height * scale;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#0a0d14';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.scale(scale, scale);
        ctx.drawImage(img, 0, 0);
        canvas.toBlob(blob => {{
            const url = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = url; a.download = 'fluxograma.png'; a.click();
            URL.revokeObjectURL(url);
        }});
    }};
    img.src = 'data:image/svg+xml;base64,' + btoa(unescape(encodeURIComponent(data)));
}}
</script>
</body>
</html>
"""


def render(df: pd.DataFrame) -> None:
    """Renderiza o Mapa de Fluxos com seletor de visualização."""
    if df.empty:
        st.info("Carregue dados pra ver o mapa de fluxos.")
        return

    if not HAS_MERMAID:
        st.error(
            "Biblioteca `streamlit-mermaid` não está instalada. "
            "Rode: `pip install streamlit-mermaid`"
        )
        return

    # Toggle de visualização no topo
    mode_label = st.radio(
        "Visualização",
        options=["🧠  Mapa Mental", "🔀  Fluxograma"],
        horizontal=True,
        label_visibility="collapsed",
        key="fluxos_viz_mode",
    )

    if mode_label.startswith("🧠"):
        _render_mindmap(df)
    else:
        _render_fluxograma(df)


def _build_notebooklm_mindmap_data(df: pd.DataFrame) -> dict:
    """
    Estrutura hierárquica dos gaps no formato consumido pelo componente JS.

    Returns:
        {
            "title": "...",
            "children": [
                {"label": "Setor X", "tone": "crit|conf|claro",
                 "children": [{"label": "Tema Y", "tone": "...",
                                "children": [{"label": "Evidência..."}]}]}
            ]
        }
    """
    gaps = df[df["status"] != "CLARO"]
    if gaps.empty:
        return {"title": "Gaps Operacionais", "children": []}

    # Agrupa por setor
    setor_gaps: dict[str, list[dict]] = {}
    for _, row in gaps.iterrows():
        setor = str(row["Setor"]).strip()
        if not setor:
            continue
        setor_gaps.setdefault(setor, []).append({
            "status": row["status"],
            "tema": _extract_theme(str(row["PERGUNTA FEITA"])),
            "pergunta": str(row["PERGUNTA FEITA"]).strip(),
            "evidence": str(row["RESPOSTA LITERAL"]).strip(),
            "respondente": str(row.get("Nome", "")).strip(),
        })

    # Ordena setores: críticos primeiro
    def severity(items: list[dict]) -> int:
        return -sum(3 if i["status"] == "CRITICO" else 1 for i in items)

    children = []
    for setor, items in sorted(setor_gaps.items(), key=lambda kv: severity(kv[1])):
        crit_n = sum(1 for i in items if i["status"] == "CRITICO")
        conf_n = sum(1 for i in items if i["status"] == "CONFUSO")
        # Tom dominante do setor
        setor_tone = "crit" if crit_n > 0 else "conf"
        badge = []
        if crit_n: badge.append(f"{crit_n}")
        if conf_n: badge.append(f"{conf_n}")
        badge_str = "+".join(badge)

        # Agrupa temas duplicados
        tema_groups: dict[tuple[str, str], list[dict]] = {}
        for item in items:
            key = (item["tema"], item["status"])
            tema_groups.setdefault(key, []).append(item)

        tema_children = []
        for (tema, status), evs in tema_groups.items():
            tone = "crit" if status == "CRITICO" else "conf"
            count_str = f" ({len(evs)})" if len(evs) > 1 else ""

            evidence_children = []
            for ev in evs[:3]:  # Até 3 evidências por tema
                if ev["evidence"]:
                    text = ev["evidence"]
                    if len(text) > 90:
                        text = text[:90] + "…"
                    evidence_children.append({
                        "label": text,
                        "sublabel": ev["respondente"],
                        "tone": "neutral",
                        "children": [],
                    })

            tema_children.append({
                "label": f"{tema}{count_str}",
                "tone": tone,
                "children": evidence_children,
            })

        children.append({
            "label": setor,
            "badge": badge_str,
            "tone": setor_tone,
            "children": tema_children,
        })

    return {
        "title": "Gaps Operacionais",
        "children": children,
    }


def _build_notebooklm_html(data: dict, *, embed_download_buttons: bool = True) -> str:
    """
    Componente HTML/CSS/JS standalone — mindmap estilo NotebookLM com:
      - Cards retangulares uniformes com tom semântico (crit/conf/neutral)
      - Botão > pra expandir/colapsar cada card
      - Conexões curvas Bezier em SVG entre pais e filhos
      - Auto-fit: a tela faz scroll suave + zoom-to-fit quando expande/colapsa
      - Pan (drag pra arrastar) e zoom (scroll wheel)
      - Botões "Baixar SVG" e "Baixar PNG" (se embed_download_buttons=True)
    """
    import json as _json
    payload = _json.dumps(data, ensure_ascii=False)
    show_buttons = "true" if embed_download_buttons else "false"

    return f"""
<div id="mm-wrapper">
  <div id="mm-toolbar">
    <button class="mm-btn" id="mm-fit" title="Ajustar à tela">⊡ Ajustar</button>
    <button class="mm-btn" id="mm-zoom-in" title="Zoom +">+</button>
    <button class="mm-btn" id="mm-zoom-out" title="Zoom -">−</button>
    <button class="mm-btn" id="mm-reset" title="Resetar">↻</button>
    <span class="mm-spacer"></span>
    <button class="mm-btn mm-btn-primary" id="mm-dl-svg" title="Baixar SVG">SVG</button>
    <button class="mm-btn mm-btn-primary" id="mm-dl-png" title="Baixar PNG">PNG</button>
  </div>
  <div id="mm-viewport">
    <div id="mm-stage"></div>
  </div>
</div>

<style>
* {{ box-sizing: border-box; }}
html, body {{ margin: 0; padding: 0; background: transparent; height: 100%; }}

#mm-wrapper {{
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
    color: #e5e7eb;
    background: #0a0d14;
    border-radius: 12px;
    border: 1px solid #1f2937;
    height: 100%;
    display: flex;
    flex-direction: column;
    overflow: hidden;
}}

#mm-toolbar {{
    display: flex;
    align-items: center;
    gap: 6px;
    padding: 10px 14px;
    background: #11151e;
    border-bottom: 1px solid #1f2937;
    flex-shrink: 0;
}}
.mm-btn {{
    background: #1a1f2b;
    border: 1px solid #2a303d;
    color: #e5e7eb;
    border-radius: 6px;
    padding: 6px 12px;
    font-family: inherit;
    font-size: 12.5px;
    font-weight: 500;
    cursor: pointer;
    transition: all 0.12s;
    display: inline-flex;
    align-items: center;
    gap: 6px;
}}
.mm-btn:hover {{
    background: #232936;
    border-color: #facc15;
    color: #facc15;
}}
.mm-btn-primary {{
    background: rgba(250, 204, 21, 0.12);
    border-color: rgba(250, 204, 21, 0.35);
    color: #facc15;
}}
.mm-btn-primary:hover {{
    background: rgba(250, 204, 21, 0.2);
    border-color: rgba(250, 204, 21, 0.6);
}}
.mm-spacer {{ flex: 1; }}

#mm-viewport {{
    flex: 1;
    overflow: hidden;
    position: relative;
    cursor: grab;
    user-select: none;
}}
#mm-viewport.dragging {{ cursor: grabbing; }}

#mm-stage {{
    transform-origin: 0 0;
    position: absolute;
    top: 0; left: 0;
    transition: transform 0.4s cubic-bezier(0.4, 0, 0.2, 1);
    will-change: transform;
}}
#mm-stage.no-transition {{ transition: none; }}

.mm-canvas {{
    position: relative;
    display: flex;
    align-items: center;
    gap: 56px;
    padding: 32px;
    min-width: max-content;
}}

.mm-svg {{
    position: absolute;
    top: 0; left: 0;
    pointer-events: none;
    overflow: visible;
}}
.mm-edge {{
    fill: none;
    stroke: #374151;
    stroke-width: 1.5;
    transition: stroke 0.2s, stroke-width 0.2s;
}}

.mm-column {{
    display: flex;
    flex-direction: column;
    gap: 14px;
    position: relative;
    z-index: 2;
}}

/* Coluna profunda (evidências) — cards maiores precisam de mais respiração */
.mm-column.depth-3,
.mm-column.depth-4 {{
    gap: 20px;
}}

.mm-card-wrapper {{
    display: flex;
    align-items: center;
    gap: 56px;
}}

/* Wrapper profundo — gap menor entre tema-pai e suas evidências */
.mm-card-wrapper.depth-2,
.mm-card-wrapper.depth-3 {{
    gap: 40px;
}}

.mm-card {{
    background: #1a1f2b;
    border: 1px solid #2a303d;
    border-radius: 10px;
    padding: 12px 16px;
    color: #e5e7eb;
    font-size: 13.5px;
    font-weight: 500;
    min-width: 220px;
    max-width: 320px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 10px;
    cursor: pointer;
    transition: background 0.15s, border-color 0.15s, transform 0.15s;
    position: relative;
    overflow-wrap: anywhere;
    word-break: normal;
    line-height: 1.45;
    flex-shrink: 0;
}}
.mm-card:hover {{
    background: #232936;
    border-color: #facc15;
    transform: translateY(-1px);
}}
.mm-card.tone-root {{
    background: linear-gradient(135deg, #1f2937 0%, #11151e 100%);
    border-color: #facc15;
    font-size: 14.5px;
    font-weight: 600;
}}
.mm-card.tone-crit {{ border-left: 3px solid #ef4444; }}
.mm-card.tone-conf {{ border-left: 3px solid #facc15; }}
.mm-card.tone-neutral {{
    background: #11151e;
    font-weight: 400;
    font-size: 12.5px;
    color: #c4cad6;
    font-style: italic;
    min-width: 280px;
    max-width: 380px;
    padding: 10px 14px;
}}

.mm-card-text {{ flex: 1; min-width: 0; }}
.mm-sub {{
    display: block;
    font-size: 10.5px;
    color: #6b7280;
    margin-top: 6px;
    font-weight: 500;
    font-style: normal;
    letter-spacing: 0.02em;
}}

.mm-badge {{
    background: rgba(250, 204, 21, 0.15);
    color: #facc15;
    border: 1px solid rgba(250, 204, 21, 0.35);
    border-radius: 999px;
    padding: 2px 8px;
    font-size: 10.5px;
    font-weight: 700;
    font-family: 'JetBrains Mono', monospace;
    flex-shrink: 0;
}}
.mm-card.tone-crit .mm-badge {{
    background: rgba(239, 68, 68, 0.15);
    color: #f87171;
    border-color: rgba(239, 68, 68, 0.35);
}}

.mm-toggle {{
    width: 22px;
    height: 22px;
    border-radius: 6px;
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    color: #9ca3af;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    font-weight: 700;
    font-size: 12px;
    transition: transform 0.25s, color 0.2s, background 0.2s;
}}
.mm-card.expanded .mm-toggle {{
    transform: rotate(90deg);
    color: #facc15;
    background: rgba(250, 204, 21, 0.15);
    border-color: rgba(250, 204, 21, 0.35);
}}

.mm-empty {{
    color: #6b7280;
    text-align: center;
    padding: 60px 20px;
}}
</style>

<script>
(function() {{
const data = {payload};
const SHOW_BUTTONS = {show_buttons};

const TONE_CLASS = {{
    crit: 'tone-crit', conf: 'tone-conf',
    neutral: 'tone-neutral', root: 'tone-root',
}};

let cardIdSeq = 0;
const nextId = () => `mm-c-${{++cardIdSeq}}`;

// Estado de zoom/pan
let zoom = 1;
let panX = 0, panY = 0;

function buildColumn(nodes, depth) {{
    const col = document.createElement('div');
    col.className = 'mm-column depth-' + depth;
    col.dataset.depth = depth;
    nodes.forEach(n => col.appendChild(buildCard(n, depth)));
    return col;
}}

function buildCard(node, depth) {{
    const wrapper = document.createElement('div');
    wrapper.className = 'mm-card-wrapper depth-' + depth;

    const card = document.createElement('div');
    card.className = 'mm-card';
    card.id = nextId();
    if (depth === 0) card.classList.add(TONE_CLASS.root);
    else if (node.tone) card.classList.add(TONE_CLASS[node.tone] || '');

    const textEl = document.createElement('div');
    textEl.className = 'mm-card-text';
    textEl.textContent = node.label;
    if (node.sublabel) {{
        const sub = document.createElement('span');
        sub.className = 'mm-sub';
        sub.textContent = node.sublabel;
        textEl.appendChild(sub);
    }}
    card.appendChild(textEl);

    if (node.badge) {{
        const badge = document.createElement('div');
        badge.className = 'mm-badge';
        badge.textContent = node.badge;
        card.appendChild(badge);
    }}

    const hasChildren = (node.children || []).length > 0;
    if (hasChildren) {{
        const toggle = document.createElement('div');
        toggle.className = 'mm-toggle';
        toggle.textContent = '›';
        card.appendChild(toggle);

        let expanded = depth === 0;
        if (expanded) card.classList.add('expanded');

        const childCol = buildColumn(node.children, depth + 1);
        childCol.style.display = expanded ? 'flex' : 'none';

        card.addEventListener('click', (e) => {{
            e.stopPropagation();
            expanded = !expanded;
            card.classList.toggle('expanded', expanded);
            childCol.style.display = expanded ? 'flex' : 'none';
            // Após expandir/colapsar: redesenha edges + auto-fit suave
            requestAnimationFrame(() => {{
                drawAllEdges();
                fitToView({{ animate: true, padding: 60 }});
            }});
        }});

        wrapper.appendChild(card);
        wrapper.appendChild(childCol);
    }} else {{
        wrapper.appendChild(card);
    }}

    return wrapper;
}}

function drawAllEdges() {{
    const stage = document.getElementById('mm-stage');
    const canvas = stage.querySelector('.mm-canvas');
    if (!canvas) return;

    let svg = stage.querySelector('.mm-svg');
    if (!svg) {{
        svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
        svg.setAttribute('class', 'mm-svg');
        stage.appendChild(svg);
    }}
    svg.innerHTML = '';

    // Dimensiona o SVG ao tamanho do canvas
    const cRect = canvas.getBoundingClientRect();
    svg.setAttribute('width', canvas.scrollWidth);
    svg.setAttribute('height', canvas.scrollHeight);

    document.querySelectorAll('.mm-card-wrapper').forEach(wrapper => {{
        const parentCard = wrapper.querySelector(':scope > .mm-card');
        const childCol = wrapper.querySelector(':scope > .mm-column');
        if (!parentCard || !childCol || childCol.style.display === 'none') return;

        const pRect = parentCard.getBoundingClientRect();
        const px = (pRect.right - cRect.left) / zoom;
        const py = (pRect.top - cRect.top + pRect.height / 2) / zoom;

        childCol.querySelectorAll(':scope > .mm-card-wrapper > .mm-card').forEach(childCard => {{
            const ccRect = childCard.getBoundingClientRect();
            const cx = (ccRect.left - cRect.left) / zoom;
            const cy = (ccRect.top - cRect.top + ccRect.height / 2) / zoom;
            const dx = cx - px;
            const path = `M ${{px}} ${{py}} C ${{px + dx*0.5}} ${{py}}, ${{cx - dx*0.5}} ${{cy}}, ${{cx}} ${{cy}}`;
            const pathEl = document.createElementNS('http://www.w3.org/2000/svg', 'path');
            pathEl.setAttribute('d', path);
            pathEl.setAttribute('class', 'mm-edge');
            svg.appendChild(pathEl);
        }});
    }});
}}

function applyTransform(animate) {{
    const stage = document.getElementById('mm-stage');
    if (!animate) stage.classList.add('no-transition');
    else stage.classList.remove('no-transition');
    stage.style.transform = `translate(${{panX}}px, ${{panY}}px) scale(${{zoom}})`;
    if (!animate) {{
        // força reflow e reativa transição
        void stage.offsetWidth;
        setTimeout(() => stage.classList.remove('no-transition'), 0);
    }}
}}

function fitToView(opts) {{
    opts = opts || {{}};
    const padding = opts.padding || 40;
    const animate = opts.animate !== false;

    const viewport = document.getElementById('mm-viewport');
    const canvas = document.querySelector('.mm-canvas');
    if (!canvas || !viewport) return;

    // Mede o canvas em zoom 1:1 (resetando temporariamente)
    const oldZoom = zoom;
    zoom = 1; panX = 0; panY = 0;
    applyTransform(false);

    const cw = canvas.scrollWidth;
    const ch = canvas.scrollHeight;
    const vw = viewport.clientWidth;
    const vh = viewport.clientHeight;

    // Calcula zoom pra caber inteiro (com padding)
    const scaleX = (vw - padding * 2) / cw;
    const scaleY = (vh - padding * 2) / ch;
    const newZoom = Math.min(scaleX, scaleY, 1.7);  // máximo 170%
    const finalZoom = Math.max(newZoom, 0.25);  // mínimo 25%

    // Centraliza
    const scaledW = cw * finalZoom;
    const scaledH = ch * finalZoom;
    const newPanX = (vw - scaledW) / 2;
    const newPanY = (vh - scaledH) / 2;

    zoom = finalZoom;
    panX = newPanX;
    panY = newPanY;
    applyTransform(animate);
}}

function setupPanZoom() {{
    const viewport = document.getElementById('mm-viewport');

    // Drag-to-pan
    let isDown = false, startX = 0, startY = 0, startPanX = 0, startPanY = 0;
    viewport.addEventListener('mousedown', (e) => {{
        // Não interfere com clique nos cards
        if (e.target.closest('.mm-card')) return;
        isDown = true;
        viewport.classList.add('dragging');
        startX = e.clientX; startY = e.clientY;
        startPanX = panX; startPanY = panY;
        e.preventDefault();
    }});
    window.addEventListener('mousemove', (e) => {{
        if (!isDown) return;
        panX = startPanX + (e.clientX - startX);
        panY = startPanY + (e.clientY - startY);
        applyTransform(false);
    }});
    window.addEventListener('mouseup', () => {{
        isDown = false;
        viewport.classList.remove('dragging');
    }});

    // Wheel zoom (centraliza no cursor)
    viewport.addEventListener('wheel', (e) => {{
        e.preventDefault();
        const rect = viewport.getBoundingClientRect();
        const mx = e.clientX - rect.left;
        const my = e.clientY - rect.top;
        const delta = e.deltaY > 0 ? 0.9 : 1.1;
        const newZoom = Math.min(Math.max(zoom * delta, 0.2), 3);
        // Ajusta pan pra zoom centrado no mouse
        panX = mx - (mx - panX) * (newZoom / zoom);
        panY = my - (my - panY) * (newZoom / zoom);
        zoom = newZoom;
        applyTransform(false);
    }}, {{ passive: false }});
}}

function setupToolbar() {{
    document.getElementById('mm-fit').onclick = () => fitToView({{ animate: true }});
    document.getElementById('mm-zoom-in').onclick = () => {{
        zoom = Math.min(zoom * 1.2, 3);
        applyTransform(true);
    }};
    document.getElementById('mm-zoom-out').onclick = () => {{
        zoom = Math.max(zoom * 0.8, 0.2);
        applyTransform(true);
    }};
    document.getElementById('mm-reset').onclick = () => {{
        zoom = 1; panX = 0; panY = 0;
        applyTransform(true);
        setTimeout(() => fitToView({{ animate: true }}), 50);
    }};
    document.getElementById('mm-dl-svg').onclick = downloadSVG;
    document.getElementById('mm-dl-png').onclick = downloadPNG;

    if (!SHOW_BUTTONS) {{
        ['mm-dl-svg', 'mm-dl-png'].forEach(id => {{
            const el = document.getElementById(id);
            if (el) el.style.display = 'none';
        }});
    }}
}}

// =====================================================================
// EXPORT SVG / PNG — serializa o canvas (cards HTML + edges SVG) num
// SVG único usando foreignObject pros cards.
// =====================================================================

function buildExportSVG() {{
    const canvas = document.querySelector('.mm-canvas');
    if (!canvas) return null;

    const w = canvas.scrollWidth;
    const h = canvas.scrollHeight;

    // Coleta os edges (já desenhados em SVG)
    const edgesSvg = canvas.parentElement.querySelector('.mm-svg');
    const edgesXml = edgesSvg ? edgesSvg.innerHTML : '';

    // Captura CSS interno relevante (cores, fontes)
    const styleTag = `<style><![CDATA[
        .e-bg {{ fill: #0a0d14; }}
        .e-card {{ fill: #1a1f2b; stroke: #2a303d; stroke-width: 1; }}
        .e-card.root {{ fill: #1f2937; stroke: #facc15; }}
        .e-card.crit {{ stroke-left: #ef4444; }}
        .e-text {{ fill: #e5e7eb; font-family: 'Inter', system-ui, sans-serif; font-size: 13.5px; font-weight: 500; }}
        .e-text.root {{ font-size: 14.5px; font-weight: 600; }}
        .e-text.neutral {{ fill: #c4cad6; font-style: italic; font-size: 12.5px; font-weight: 400; }}
        .e-sub {{ fill: #6b7280; font-size: 10.5px; font-weight: 500; }}
        .e-badge-bg {{ fill: rgba(250, 204, 21, 0.15); stroke: rgba(250, 204, 21, 0.35); }}
        .e-badge-bg.crit {{ fill: rgba(239, 68, 68, 0.15); stroke: rgba(239, 68, 68, 0.35); }}
        .e-badge-text {{ fill: #facc15; font-family: 'JetBrains Mono', monospace; font-size: 10.5px; font-weight: 700; }}
        .e-badge-text.crit {{ fill: #f87171; }}
        .e-edge {{ fill: none; stroke: #374151; stroke-width: 1.5; }}
        .e-accent {{ stroke: #ef4444; stroke-width: 3; }}
        .e-accent.conf {{ stroke: #facc15; }}
    ]]></style>`;

    // Renderiza cada card visível como <rect> + <text> em SVG nativo
    const canvasRect = canvas.getBoundingClientRect();
    const cards = [];
    document.querySelectorAll('.mm-card').forEach(card => {{
        const rect = card.getBoundingClientRect();
        // Só inclui se está visível (não dentro de uma coluna colapsada)
        if (rect.width === 0 || rect.height === 0) return;
        const x = (rect.left - canvasRect.left) / zoom;
        const y = (rect.top - canvasRect.top) / zoom;
        const w = rect.width / zoom;
        const h = rect.height / zoom;
        const text = card.querySelector('.mm-card-text');
        const sub = card.querySelector('.mm-sub');
        const badge = card.querySelector('.mm-badge');
        const isRoot = card.classList.contains('tone-root');
        const isCrit = card.classList.contains('tone-crit');
        const isConf = card.classList.contains('tone-conf');
        const isNeutral = card.classList.contains('tone-neutral');
        cards.push({{ x, y, w, h, text, sub, badge, isRoot, isCrit, isConf, isNeutral }});
    }});

    let cardsXml = '';
    cards.forEach(c => {{
        const rootCls = c.isRoot ? ' root' : '';
        const txtCls = c.isRoot ? ' root' : (c.isNeutral ? ' neutral' : '');
        // Acento na borda esquerda (linha vertical)
        let accent = '';
        if (c.isCrit) accent = `<line class="e-accent" x1="${{c.x}}" y1="${{c.y + 6}}" x2="${{c.x}}" y2="${{c.y + c.h - 6}}"/>`;
        else if (c.isConf) accent = `<line class="e-accent conf" x1="${{c.x}}" y1="${{c.y + 6}}" x2="${{c.x}}" y2="${{c.y + c.h - 6}}"/>`;

        // Texto principal (label só, sem sub)
        const mainText = (c.text.firstChild && c.text.firstChild.nodeType === 3)
            ? c.text.firstChild.nodeValue.trim()
            : (c.text.textContent || '').trim();
        const subText = c.sub ? c.sub.textContent.trim() : '';

        // Quebra texto em linhas (~30 chars)
        const lines = wrapText(mainText, 32);
        const lineH = c.isRoot ? 18 : 16;
        const startY = c.y + 12 + lineH;
        let textXml = '';
        lines.forEach((ln, i) => {{
            textXml += `<text class="e-text${{txtCls}}" x="${{c.x + 16}}" y="${{startY + i * lineH}}">${{escapeXml(ln)}}</text>`;
        }});
        if (subText) {{
            textXml += `<text class="e-sub" x="${{c.x + 16}}" y="${{startY + lines.length * lineH + 4}}">${{escapeXml(subText)}}</text>`;
        }}

        // Badge
        let badgeXml = '';
        if (c.badge) {{
            const bw = 30, bh = 18;
            const bx = c.x + c.w - bw - (c.h > 50 ? 36 : 12);
            const by = c.y + (c.h - bh) / 2;
            const critCls = c.isCrit ? ' crit' : '';
            badgeXml = `<rect class="e-badge-bg${{critCls}}" x="${{bx}}" y="${{by}}" width="${{bw}}" height="${{bh}}" rx="9"/>` +
                       `<text class="e-badge-text${{critCls}}" x="${{bx + bw/2}}" y="${{by + 13}}" text-anchor="middle">${{escapeXml(c.badge.textContent)}}</text>`;
        }}

        cardsXml += `<g><rect class="e-card${{rootCls}}" x="${{c.x}}" y="${{c.y}}" width="${{c.w}}" height="${{c.h}}" rx="10"/>${{accent}}${{textXml}}${{badgeXml}}</g>`;
    }});

    return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${{w}}" height="${{h}}" viewBox="0 0 ${{w}} ${{h}}">
${{styleTag}}
<rect class="e-bg" x="0" y="0" width="${{w}}" height="${{h}}"/>
<g>${{edgesXml.replace(/class="mm-edge"/g, 'class="e-edge"')}}</g>
${{cardsXml}}
</svg>`;
}}

function wrapText(text, maxLen) {{
    const words = text.split(' ');
    const lines = [];
    let line = '';
    for (const w of words) {{
        if ((line + ' ' + w).trim().length > maxLen) {{
            if (line) lines.push(line.trim());
            line = w;
        }} else {{
            line = (line + ' ' + w).trim();
        }}
    }}
    if (line) lines.push(line);
    return lines;
}}

function escapeXml(s) {{
    return String(s)
        .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
        .replace(/"/g, '&quot;').replace(/'/g, '&apos;');
}}

function downloadSVG() {{
    const svgStr = buildExportSVG();
    if (!svgStr) {{ alert('Nada pra exportar.'); return; }}
    const blob = new Blob([svgStr], {{ type: 'image/svg+xml;charset=utf-8' }});
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `mapa-mental-gapops-${{Date.now()}}.svg`;
    a.click();
    URL.revokeObjectURL(url);
}}

function downloadPNG() {{
    const svgStr = buildExportSVG();
    if (!svgStr) {{ alert('Nada pra exportar.'); return; }}
    const svgBlob = new Blob([svgStr], {{ type: 'image/svg+xml;charset=utf-8' }});
    const url = URL.createObjectURL(svgBlob);
    const img = new Image();
    img.onload = () => {{
        const canvas = document.createElement('canvas');
        const scale = 2;  // 2x pra alta resolução
        canvas.width = img.width * scale;
        canvas.height = img.height * scale;
        const ctx = canvas.getContext('2d');
        ctx.fillStyle = '#0a0d14';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.scale(scale, scale);
        ctx.drawImage(img, 0, 0);
        canvas.toBlob(blob => {{
            const dlUrl = URL.createObjectURL(blob);
            const a = document.createElement('a');
            a.href = dlUrl;
            a.download = `mapa-mental-gapops-${{Date.now()}}.png`;
            a.click();
            URL.revokeObjectURL(dlUrl);
            URL.revokeObjectURL(url);
        }}, 'image/png');
    }};
    img.onerror = () => {{
        URL.revokeObjectURL(url);
        alert('Falha ao gerar PNG. Tente baixar como SVG.');
    }};
    img.src = url;
}}

// =====================================================================
// INIT
// =====================================================================
function init() {{
    const stage = document.getElementById('mm-stage');

    if (!data.children || data.children.length === 0) {{
        stage.innerHTML = '<div class="mm-empty">Nenhum gap pra exibir.</div>';
        return;
    }}

    const rootNode = {{
        label: data.title,
        tone: 'root',
        children: data.children,
    }};

    const canvas = document.createElement('div');
    canvas.className = 'mm-canvas';
    canvas.appendChild(buildCard(rootNode, 0));
    stage.appendChild(canvas);

    setupPanZoom();
    setupToolbar();

    // Renderiza edges + auto-fit inicial
    requestAnimationFrame(() => {{
        drawAllEdges();
        setTimeout(() => fitToView({{ animate: true, padding: 50 }}), 100);
    }});

    // Re-fit em resize
    window.addEventListener('resize', () => {{
        drawAllEdges();
        fitToView({{ animate: true }});
    }});
}}

if (document.readyState === 'loading') {{
    document.addEventListener('DOMContentLoaded', init);
}} else {{
    init();
}}
}})();
</script>
"""




def _render_mindmap(df: pd.DataFrame) -> None:
    """Renderiza visualização em mapa mental (estilo NotebookLM)."""
    gaps = df[df["status"] != "CLARO"]
    if gaps.empty:
        st.info(
            "Não há gaps suficientes pra gerar o mapa mental. "
            "(Todos os respondentes estão CLARO ou faltam dados.)"
        )
        return

    # Métricas
    sectors = gaps["Setor"].nunique()
    crit_n = int((gaps["status"] == "CRITICO").sum())
    conf_n = int((gaps["status"] == "CONFUSO").sum())

    col1, col2, col3 = st.columns(3)
    col1.metric("Setores afetados", sectors)
    col2.metric("🔴 Críticos", crit_n)
    col3.metric("🟡 Confusos", conf_n)

    st.markdown("### Mapa Mental dos Gaps Operacionais")
    st.caption(
        "Visualização interativa estilo NotebookLM: clique nos cards com `›` "
        "pra expandir e ver os temas, evidências e respondentes envolvidos. "
        "Cards vermelhos = crítico · amarelos = confuso."
    )

    # Controle de altura (default maior pra árvores expandidas caberem confortavelmente)
    height = st.slider(
        "Altura do mapa",
        min_value=600, max_value=1800, value=950, step=50,
        key="mm_nlm_height",
        label_visibility="collapsed",
    )

    # Renderiza componente HTML
    data = _build_notebooklm_mindmap_data(df)
    html = _build_notebooklm_html(data)
    components.html(html, height=height, scrolling=True)

    # Tabela de auditoria (opcional)
    with st.expander("Ver dados estruturados (tabela)"):
        from ._table_helpers import render_table
        edges_df = pd.DataFrame([
            {
                "Setor": str(row["Setor"]),
                "Tema": _extract_theme(str(row["PERGUNTA FEITA"])),
                "Status": row["status"],
                "Evidência": str(row["RESPOSTA LITERAL"])[:80] + ("…" if len(str(row["RESPOSTA LITERAL"])) > 80 else ""),
                "Respondente": str(row.get("Nome", "")),
            }
            for _, row in gaps.iterrows()
        ])
        render_table(edges_df)

    # Download HTML standalone
    standalone = _build_notebooklm_standalone_html(data)
    st.download_button(
        "Baixar mapa mental (.html standalone)",
        data=standalone.encode("utf-8"),
        file_name="mapa-mental-gapops.html",
        mime="text/html",
        use_container_width=True,
    )


def _build_notebooklm_standalone_html(data: dict) -> str:
    """HTML completo standalone (com <html>/<head>) pra download."""
    inner = _build_notebooklm_html(data)
    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<title>GapOps · Mapa Mental</title>
<style>
body {{ margin: 0; background: #0a0d14; min-height: 100vh; }}
</style>
</head>
<body>
{inner}
</body>
</html>
"""


def _render_fluxograma(df: pd.DataFrame) -> None:
    """Renderiza visualização em fluxograma direcional (modo original)."""
    # Tenta primeiro o modo "fluxo entre setores"
    edges = _build_flow_edges(df)

    if not edges:
        # Fallback: modo "Tema → Setor com gap"
        gap_edges = _build_gap_edges(df)
        if not gap_edges:
            st.info(
                "Nenhuma dependência foi detectada nas respostas. "
                "O mapa precisa de respostas que mencionem outros setores ou "
                "perguntas com temas claros."
            )
            return

        st.markdown("### Mapa de Temas × Setores com gaps")
        st.caption(
            "Não foram detectadas menções diretas entre setores nas respostas. "
            "Mostrando, em vez disso, o fluxo **Tema da pergunta → Setor com gap detectado**."
        )

        themes_count = len({e[0] for e in gap_edges})
        sectors_count = len({e[1] for e in gap_edges})
        col1, col2, col3 = st.columns(3)
        col1.metric("Temas", themes_count)
        col2.metric("Setores afetados", sectors_count)
        col3.metric("Conexões", len(gap_edges))

        mermaid_code = _build_mermaid_gap_mode(gap_edges)
        edges_df = pd.DataFrame(
            [
                {"Tema": o, "Setor": t, "Status": label, "Ocorrências": p}
                for o, t, label, p in sorted(gap_edges, key=lambda x: -x[3])
            ]
        )
        _render_flowchart(mermaid_code, edges_df, mode_key="gap_mode")
        return

    # Modo principal: fluxograma entre setores
    sectors_count = len({s for e in edges for s in (e[0], e[1])})
    col1, col2, col3 = st.columns(3)
    col1.metric("Setores conectados", sectors_count)
    col2.metric("Conexões mapeadas", len(edges))
    col3.metric("Total de menções", sum(e[3] for e in edges))

    st.markdown("### Fluxograma de Dependências Informacionais")
    st.caption(
        "Cada seta representa uma dependência detectada nas respostas. "
        "**Origem** = setor que respondeu · **Destino** = setor mencionado · "
        "**Rótulo** = tema da pergunta · **(N)** = quantidade de menções."
    )

    mermaid_code = _build_mermaid(edges)
    edges_df = pd.DataFrame(
        [
            {"De": o, "Para": t, "Tema": tema, "Menções": p}
            for o, t, tema, p in sorted(edges, key=lambda x: -x[3])
        ]
    )
    _render_flowchart(mermaid_code, edges_df, mode_key="cross_sector")
