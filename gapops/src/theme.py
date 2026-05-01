"""CSS — visual GapOps (dark, acento amarelo) — v2 responsivo.

Mudanças vs v1:
- Footer da sidebar é flow normal (sem position:absolute → fim das sobreposições)
- KPI grid usa auto-fit/minmax pra ser responsivo
- Filtros viram coluna em telas pequenas (<900px)
- Header da página colapsa em mobile
- Ícones SVG inline (Lucide-style) ao invés de emoji
"""

import streamlit as st

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@20..48,100..700,0..1,-50..200&display=swap');

/* Garante que material-symbols não vazem texto enquanto a fonte carrega */
.material-symbols-outlined,
.material-symbols-rounded,
[class*="material-symbols"],
span[class*="material"] {
    font-family: 'Material Symbols Outlined', 'Material Symbols Rounded' !important;
    font-weight: normal;
    font-style: normal;
    line-height: 1;
    letter-spacing: normal;
    text-transform: none;
    display: inline-block;
    white-space: nowrap;
    word-wrap: normal;
    direction: ltr;
    -webkit-font-feature-settings: 'liga';
    -webkit-font-smoothing: antialiased;
    font-feature-settings: 'liga';
}

/* Fallback: se mesmo assim a fonte não carregar (offline/CSP), oculta o span */
@font-face { font-family: 'material-fallback'; src: local('Material Symbols Outlined'); }
.material-symbols-outlined:not([style*="font-family"]) {
    visibility: visible;
}

/* ============================================================================
   FIX agressivo: oculta texto vazado dos ícones internos do Streamlit
   quando a fonte Material Symbols não carrega.
   Estratégia: forçar fonte; se o caractere não bater com glyph,
   limitar largura/overflow pra esconder o nome do ícone.
   ============================================================================ */
[data-testid="stIconMaterial"],
[data-testid*="Icon"][class*="material"],
.stMarkdown [class*="material-symbols"],
span.material-symbols-outlined,
span.material-symbols-rounded {
    font-family: 'Material Symbols Outlined', 'Material Symbols Rounded' !important;
    font-feature-settings: 'liga';
    -webkit-font-feature-settings: 'liga';
    /* Se a fonte falhar, evitar vazamento textual */
    max-width: 24px;
    max-height: 24px;
    overflow: hidden;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    line-height: 1;
}

/* File uploader: ícones internos tratados na seção FILE UPLOADER abaixo */

/* ============================================================================
   GLOBAL
   ============================================================================ */
html, body, [class*="st-"], .stApp {
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif !important;
    color: #e5e7eb;
}
.stApp { background: #0a0d14; }

.main .block-container {
    padding-top: 2rem;
    padding-bottom: 4rem;
    padding-left: 2.5rem;
    padding-right: 2.5rem;
    max-width: 1280px;
    margin-left: auto;
    margin-right: auto;
}

/* Vertical rhythm — espaçamento previsível entre seções */
.main [data-testid="stVerticalBlock"] > [data-testid="stVerticalBlock"] {
    gap: 1rem;
}

/* SVG icon base */
.gp-ico {
    display: inline-block;
    vertical-align: middle;
    flex-shrink: 0;
    stroke-linecap: round;
    stroke-linejoin: round;
    fill: none;
    stroke: currentColor;
    stroke-width: 2;
}

/* ============================================================================
   SIDEBAR — flex column, footer no fim do flow (não absolute)
   ============================================================================ */
section[data-testid="stSidebar"] {
    background: #0a0d14 !important;
    border-right: 1px solid #1f2937;
    width: 260px !important;
    min-width: 260px !important;
}

/* Garante que o container interno da sidebar é flex column de altura cheia */
section[data-testid="stSidebar"] > div:first-child,
section[data-testid="stSidebar"] [data-testid="stSidebarContent"] {
    min-height: 100vh;
    display: flex;
    flex-direction: column;
}

section[data-testid="stSidebar"] .block-container {
    padding-top: 1.5rem;
    padding-left: 1rem;
    padding-right: 1rem;
    padding-bottom: 1rem;
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
    min-height: 0;
}

/* Wrapper da nav cresce, footer vai pro fim */
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:first-child {
    flex: 1 1 auto;
    display: flex;
    flex-direction: column;
}

section[data-testid="stSidebar"] hr {
    border-color: #1f2937;
    margin: 0.75rem 0;
}

/* Brand */
.gp-brand {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 4px 8px 20px 8px;
    margin-bottom: 8px;
}
.gp-brand-mark {
    width: 36px;
    height: 36px;
    border-radius: 8px;
    background: rgba(250, 204, 21, 0.12);
    border: 1px solid rgba(250, 204, 21, 0.3);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #facc15;
    flex-shrink: 0;
}
.gp-brand-name {
    font-weight: 700;
    font-size: 18px;
    color: #f3f4f6;
    letter-spacing: -0.01em;
}

/* Sidebar footer — margin-top auto empurra pro fim do flex container */
.gp-foot {
    margin-top: auto !important;
    color: #4b5563;
    font-size: 11px;
    border-top: 1px solid #1f2937;
    padding-top: 14px;
    padding-bottom: 8px;
    text-align: center;
    width: 100%;
}

/* Nav radio — items com ícone + label */
section[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 4px;
}
section[data-testid="stSidebar"] [role="radiogroup"] > label {
    border-radius: 8px;
    padding: 10px 12px;
    transition: background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
    cursor: pointer;
    display: flex;
    align-items: center;
    width: 100%;
    color: #9ca3af;
    border: 1px solid transparent;
    background: transparent;
}
section[data-testid="stSidebar"] [role="radiogroup"] > label:hover {
    background: #11151e;
    color: #e5e7eb;
}
section[data-testid="stSidebar"] [role="radiogroup"] > label:has(input:checked) {
    background: rgba(250, 204, 21, 0.10);
    color: #facc15;
    border-color: rgba(250, 204, 21, 0.25);
}
section[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child {
    display: none;
}
section[data-testid="stSidebar"] [role="radiogroup"] > label p {
    font-size: 14px;
    font-weight: 500;
    color: inherit;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 11px;
    width: 100%;
}

/* Section headings in sidebar */
section[data-testid="stSidebar"] h2 {
    font-size: 11px !important;
    letter-spacing: 0.1em;
    text-transform: uppercase;
    color: #6b7280 !important;
    font-weight: 600 !important;
    margin: 1rem 0 0.5rem 0.25rem !important;
}

/* ============================================================================
   PAGE HEADER
   ============================================================================ */
.gp-pagehead {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin-bottom: 28px;
    gap: 16px;
    flex-wrap: wrap;
}
.gp-pagehead-left {
    display: flex;
    align-items: center;
    gap: 18px;
    min-width: 0;
    flex: 1 1 auto;
}
.gp-pagehead-icon {
    width: 56px;
    height: 56px;
    border-radius: 12px;
    background: rgba(250, 204, 21, 0.12);
    border: 1px solid rgba(250, 204, 21, 0.28);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #facc15;
    flex-shrink: 0;
}
.gp-pagehead-text { min-width: 0; }
.gp-pagehead-title {
    font-size: 26px;
    font-weight: 700;
    color: #f9fafb;
    margin: 0 0 4px 0;
    letter-spacing: -0.02em;
    line-height: 1.15;
}
.gp-pagehead-sub {
    color: #9ca3af;
    font-size: 14px;
    margin: 0;
    line-height: 1.4;
}

/* ============================================================================
   KPI CARDS — auto-fit responsivo (1/2/3 colunas conforme largura)
   ============================================================================ */
.kpi-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 16px;
    margin-bottom: 28px;
}
/* 4-col variant pro Dashboard de Gaps (Total/Crítico/Confuso/Claro) */
.kpi-grid.kpi-grid-4 {
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    margin-bottom: 32px;
}
.kpi {
    background: #11151e;
    border: 1px solid #1f2937;
    border-radius: 12px;
    padding: 20px 22px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 14px;
    transition: border-color 0.15s, transform 0.15s;
    min-height: 104px;
}
.kpi:hover { border-color: #374151; transform: translateY(-1px); }
.kpi.crit {
    background: linear-gradient(135deg, rgba(220, 38, 38, 0.08) 0%, rgba(220, 38, 38, 0.02) 100%);
    border-color: rgba(220, 38, 38, 0.3);
}
.kpi.conf {
    background: linear-gradient(135deg, rgba(250, 204, 21, 0.08) 0%, rgba(250, 204, 21, 0.02) 100%);
    border-color: rgba(250, 204, 21, 0.3);
}
.kpi.clar {
    background: linear-gradient(135deg, rgba(34, 197, 94, 0.08) 0%, rgba(34, 197, 94, 0.02) 100%);
    border-color: rgba(34, 197, 94, 0.3);
}
.kpi-text { display: flex; flex-direction: column; gap: 8px; min-width: 0; }
.kpi-label {
    font-size: 11px;
    color: #9ca3af;
    font-weight: 600;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.kpi.crit .kpi-label { color: #f87171; }
.kpi.conf .kpi-label { color: #facc15; }
.kpi.clar .kpi-label { color: #4ade80; }
.kpi-value {
    font-size: 36px;
    font-weight: 800;
    color: #f9fafb;
    font-variant-numeric: tabular-nums;
    letter-spacing: -0.03em;
    line-height: 1;
}
.kpi.crit .kpi-value { color: #fca5a5; }
.kpi.conf .kpi-value { color: #fde68a; }
.kpi.clar .kpi-value { color: #86efac; }
.kpi-icon {
    width: 44px;
    height: 44px;
    border-radius: 10px;
    background: rgba(255, 255, 255, 0.04);
    border: 1px solid rgba(255, 255, 255, 0.06);
    display: flex;
    align-items: center;
    justify-content: center;
    color: #9ca3af;
    flex-shrink: 0;
}
.kpi.crit .kpi-icon {
    background: rgba(220, 38, 38, 0.15);
    border-color: rgba(220, 38, 38, 0.3);
    color: #f87171;
}
.kpi.conf .kpi-icon {
    background: rgba(250, 204, 21, 0.15);
    border-color: rgba(250, 204, 21, 0.3);
    color: #facc15;
}
.kpi.clar .kpi-icon {
    background: rgba(34, 197, 94, 0.15);
    border-color: rgba(34, 197, 94, 0.3);
    color: #4ade80;
}

/* ============================================================================
   INPUTS / SELECTS
   ============================================================================ */
[data-testid="stTextInput"] > div > div > input {
    background: #11151e !important;
    border: 1px solid #1f2937 !important;
    color: #e5e7eb !important;
    border-radius: 10px !important;
    padding: 10px 14px !important;
    font-size: 14px !important;
}
[data-testid="stTextInput"] > div > div > input::placeholder { color: #6b7280 !important; }
[data-testid="stTextInput"] > div > div > input:focus {
    border-color: rgba(250, 204, 21, 0.5) !important;
    box-shadow: 0 0 0 3px rgba(250, 204, 21, 0.1) !important;
}
[data-baseweb="select"] > div {
    background: #11151e !important;
    border-color: #1f2937 !important;
    border-radius: 10px !important;
}

/* ============================================================================
   GAP CARDS
   ============================================================================ */
.gap-card {
    background: #11151e;
    border: 1px solid #1f2937;
    border-left: 3px solid #4b5563;
    border-radius: 8px;
    padding: 16px 20px;
    margin-bottom: 10px;
    transition: border-color 0.15s ease, transform 0.15s ease;
}
.gap-card:hover { border-color: #374151; transform: translateX(2px); }
.gap-card.critico { border-left-color: #ef4444; }
.gap-card.confuso { border-left-color: #facc15; }
.gap-card.claro { border-left-color: #22c55e; }
.gap-card-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
    gap: 12px;
    flex-wrap: wrap;
}
.gap-card-meta { font-size: 13px; color: #9ca3af; }
.gap-card-meta strong { color: #f3f4f6; font-weight: 600; }
.gap-card-meta .sep { color: #4b5563; margin: 0 6px; }
.gap-card-pergunta {
    font-size: 12.5px;
    color: #6b7280;
    margin: 4px 0 8px 0;
    font-style: italic;
}
.gap-card-resposta {
    font-size: 14.5px;
    color: #e5e7eb;
    line-height: 1.55;
    word-break: break-word;
}
.gap-card-keywords {
    margin-top: 12px;
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
}
.kw-pill {
    font-family: 'JetBrains Mono', monospace;
    font-size: 10.5px;
    padding: 3px 9px;
    border-radius: 4px;
    background: #1f2937;
    color: #9ca3af;
    border: 1px solid #374151;
}

/* ============================================================================
   BADGES
   ============================================================================ */
.badge {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 4px 10px;
    border-radius: 6px;
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.06em;
    text-transform: uppercase;
    white-space: nowrap;
}
.badge.critico {
    background: rgba(239, 68, 68, 0.12);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.3);
}
.badge.confuso {
    background: rgba(250, 204, 21, 0.12);
    color: #facc15;
    border: 1px solid rgba(250, 204, 21, 0.3);
}
.badge.claro {
    background: rgba(34, 197, 94, 0.12);
    color: #4ade80;
    border: 1px solid rgba(34, 197, 94, 0.3);
}

/* ============================================================================
   EMPTY STATE
   ============================================================================ */
.empty {
    background: transparent;
    padding: 80px 24px;
    text-align: center;
    color: #6b7280;
}
.empty-icon {
    width: 48px;
    height: 48px;
    margin: 0 auto 16px;
    color: #4b5563;
    display: block;
}
.empty h3 {
    color: #d1d5db;
    font-weight: 600;
    margin-bottom: 6px;
    font-size: 17px;
}
.empty p { margin: 0; font-size: 13.5px; color: #6b7280; }

/* ============================================================================
   BUTTONS
   ============================================================================ */
.stButton > button {
    border-radius: 10px;
    font-weight: 500;
    font-size: 13.5px;
    padding: 8px 16px;
    background: #11151e;
    border: 1px solid #1f2937;
    color: #e5e7eb;
    transition: background 0.12s, border-color 0.12s;
    width: 100%;
}
.stButton > button:hover {
    background: #1a1f2b;
    border-color: #374151;
    color: #f9fafb;
}
.stButton > button[kind="primary"] {
    background: rgba(250, 204, 21, 0.15) !important;
    border-color: rgba(250, 204, 21, 0.4) !important;
    color: #facc15 !important;
}
.stButton > button[kind="primary"]:hover {
    background: rgba(250, 204, 21, 0.22) !important;
    border-color: rgba(250, 204, 21, 0.6) !important;
}

/* ============================================================================
   FILE UPLOADER — reconstrói o visual escondendo glyphs vazados
   ============================================================================ */
[data-testid="stFileUploader"] > section {
    background: #11151e;
    border: 1px dashed #374151;
    border-radius: 10px;
    padding: 1.25rem 1rem;
}
[data-testid="stFileUploader"] > section:hover { border-color: rgba(250, 204, 21, 0.4); }

/* Esconde o ícone Material vazado dentro do dropzone */
[data-testid="stFileUploaderDropzoneInstructions"] [data-testid="stIconMaterial"],
[data-testid="stFileUploaderDropzoneInstructions"] span.material-symbols-outlined,
[data-testid="stFileUploaderDropzoneInstructions"] svg + div span:first-child:not(:has(*)) {
    display: none !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] {
    display: flex !important;
    flex-direction: column !important;
    gap: 4px;
    color: #9ca3af;
}
[data-testid="stFileUploaderDropzoneInstructions"] > div {
    display: flex;
    flex-direction: column;
    gap: 2px;
}
[data-testid="stFileUploaderDropzoneInstructions"] small,
[data-testid="stFileUploaderDropzoneInstructions"] [data-testid="stFileUploaderFileSize"] {
    color: #6b7280 !important;
    font-size: 11.5px !important;
}

/* Botão "Browse files" — limpa o conteúdo interno e injeta "Upload" próprio */
[data-testid="stFileUploaderDropzone"] button,
[data-testid="stBaseButton-secondary"][data-testid*="FileUploader"],
[data-testid="stFileUploader"] button {
    position: relative;
    background: #1f2937 !important;
    border: 1px solid #374151 !important;
    border-radius: 8px !important;
    color: transparent !important;          /* esconde label vazado */
    font-size: 0 !important;
    padding: 8px 18px !important;
    min-width: 96px;
    height: 36px;
    overflow: hidden;
    transition: background 0.15s, border-color 0.15s;
}
[data-testid="stFileUploaderDropzone"] button:hover,
[data-testid="stFileUploader"] button:hover {
    background: rgba(250, 204, 21, 0.12) !important;
    border-color: rgba(250, 204, 21, 0.4) !important;
}
[data-testid="stFileUploaderDropzone"] button *,
[data-testid="stFileUploader"] button * {
    display: none !important;
}
[data-testid="stFileUploaderDropzone"] button::before,
[data-testid="stFileUploader"] button::before {
    content: 'Upload';
    position: absolute;
    top: 50%;
    left: 50%;
    transform: translate(-50%, -50%);
    color: #facc15;
    font-family: 'Inter', sans-serif;
    font-size: 13px;
    font-weight: 600;
    letter-spacing: 0.02em;
}

/* ============================================================================
   DATAFRAMES — fix dark theme + table headings
   ============================================================================ */
[data-testid="stDataFrame"] {
    border-radius: 10px;
    border: 1px solid #1f2937;
    overflow: hidden;
    background: #11151e;
}
[data-testid="stDataFrame"] [data-testid="stDataFrameResizable"] {
    background: #11151e;
}
/* Forçar tema dark no dataframe rendering */
[data-testid="stDataFrame"] .glideDataEditor {
    --gdg-bg-cell: #11151e;
    --gdg-bg-cell-medium: #161b26;
    --gdg-bg-header: #0f1219;
    --gdg-bg-header-has-focus: #1a1f2b;
    --gdg-border-color: #1f2937;
    --gdg-text-dark: #e5e7eb;
    --gdg-text-medium: #9ca3af;
    --gdg-text-light: #6b7280;
    --gdg-text-header: #9ca3af;
}

/* st.metric (used in Configuração status panel) */
[data-testid="stMetric"] {
    background: #11151e;
    border: 1px solid #1f2937;
    border-radius: 10px;
    padding: 12px 16px;
}
[data-testid="stMetricLabel"] {
    color: #9ca3af !important;
    font-size: 11px !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    letter-spacing: 0.06em;
}
[data-testid="stMetricValue"] {
    color: #f9fafb !important;
    font-weight: 700 !important;
}

/* st.markdown headings inside main content */
.main h3 {
    color: #f3f4f6 !important;
    font-weight: 600;
    font-size: 18px;
    margin-top: 2rem !important;
    margin-bottom: 1rem !important;
    padding-bottom: 0.5rem;
    border-bottom: 1px solid #1f2937;
}
.main h3:first-child {
    margin-top: 0 !important;
}
.main h5 {
    color: #f3f4f6 !important;
    font-weight: 600;
    font-size: 14px;
    margin-top: 0 !important;
    margin-bottom: 0.5rem !important;
}

/* Expander */
.streamlit-expanderHeader, [data-testid="stExpander"] {
    background: #11151e;
    border-radius: 8px;
    border: 1px solid #1f2937;
}
/* Esconde texto vazado dos ícones Material no header do expander */
[data-testid="stExpander"] summary [data-testid="stIconMaterial"],
[data-testid="stExpander"] details summary svg ~ span:not(:has(*)),
[data-testid="stExpander"] [data-testid="stExpanderToggleIcon"] {
    color: transparent !important;
    fill: transparent !important;
    font-size: 0 !important;
    width: 18px;
    max-width: 18px;
    overflow: hidden;
    position: relative;
}
/* Injeta seta SVG limpa no toggle do expander */
[data-testid="stExpander"] summary::after,
[data-testid="stExpander"] [data-testid="stExpanderToggleIcon"]::before {
    content: '';
    display: inline-block;
    width: 14px;
    height: 14px;
    margin-left: 6px;
    background-color: #9ca3af;
    -webkit-mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='6 9 12 15 18 9'/></svg>") center / contain no-repeat;
    mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='6 9 12 15 18 9'/></svg>") center / contain no-repeat;
    transition: transform 0.15s ease;
}
[data-testid="stExpander"] details[open] summary::after {
    transform: rotate(180deg);
}

/* Alerts */
.stAlert {
    background: #11151e !important;
    border-radius: 8px;
    border: 1px solid #1f2937;
}

/* Tabs */
.stTabs [data-baseweb="tab-list"] { gap: 4px; border-bottom: 1px solid #1f2937; }
.stTabs [data-baseweb="tab"] {
    background: transparent !important;
    border: none !important;
    padding: 10px 14px !important;
    color: #9ca3af !important;
    font-weight: 500 !important;
    border-bottom: 2px solid transparent !important;
    margin-bottom: -1px !important;
}
.stTabs [aria-selected="true"] {
    color: #facc15 !important;
    border-bottom-color: #facc15 !important;
}

.stCaption, [data-testid="stCaptionContainer"] {
    color: #6b7280 !important;
    font-size: 12px !important;
}

/* Hide Streamlit chrome */
#MainMenu { visibility: hidden; }
footer { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }

/* ============================================================================
   FIX: botão de colapso da sidebar — substitui o glyph Material vazado
   por uma seta SVG própria que rotaciona conforme estado.
   ============================================================================ */
[data-testid="stSidebarCollapseButton"],
[data-testid="stSidebarCollapsedControl"],
button[kind="header"][data-testid="baseButton-header"],
[data-testid="collapsedControl"] {
    background: #11151e !important;
    border: 1px solid #1f2937 !important;
    border-radius: 8px !important;
    width: 36px !important;
    height: 36px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    padding: 0 !important;
    overflow: hidden !important;
    color: transparent !important;
    font-size: 0 !important;
    position: relative;
    cursor: pointer !important;
    transition: background 0.15s, border-color 0.15s;
}
[data-testid="stSidebarCollapseButton"]:hover,
[data-testid="stSidebarCollapsedControl"]:hover,
button[kind="header"][data-testid="baseButton-header"]:hover,
[data-testid="collapsedControl"]:hover {
    background: #1a1f2b !important;
    border-color: rgba(250, 204, 21, 0.4) !important;
}
/* Esconde QUALQUER conteúdo interno SEM remover do DOM (preserva hit area pro clique) */
[data-testid="stSidebarCollapseButton"] *,
[data-testid="stSidebarCollapsedControl"] *,
button[kind="header"][data-testid="baseButton-header"] *,
[data-testid="collapsedControl"] * {
    color: transparent !important;
    fill: transparent !important;
    stroke: transparent !important;
    font-size: 0 !important;
    visibility: hidden !important;
    pointer-events: none !important;
}
/* Injeta seta SVG via ::before — sidebar aberta = seta p/ esquerda (fechar) */
[data-testid="stSidebarCollapseButton"]::before,
[data-testid="stSidebarCollapsedControl"]::before,
button[kind="header"][data-testid="baseButton-header"]::before,
[data-testid="collapsedControl"]::before {
    content: '';
    position: absolute;
    top: 50%;
    left: 50%;
    width: 16px;
    height: 16px;
    transform: translate(-50%, -50%);
    background-color: #facc15;
    pointer-events: none;     /* clique passa direto pro botão */
    -webkit-mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='15 18 9 12 15 6'/></svg>") center / contain no-repeat;
    mask: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='15 18 9 12 15 6'/></svg>") center / contain no-repeat;
}
/* Sidebar colapsada = seta p/ direita (abrir) */
[data-testid="stSidebarCollapsedControl"]::before,
[data-testid="collapsedControl"]::before {
    -webkit-mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='9 18 15 12 9 6'/></svg>");
    mask-image: url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='2.5' stroke-linecap='round' stroke-linejoin='round'><polyline points='9 18 15 12 9 6'/></svg>");
}

/* ============================================================================
   RESPONSIVE BREAKPOINTS — agressivo: força quebra de colunas Streamlit
   ============================================================================ */
@media (max-width: 900px) {
    .main .block-container {
        padding-top: 1rem;
        padding-left: 1rem;
        padding-right: 1rem;
    }
    .gp-pagehead-title { font-size: 21px; }
    .gp-pagehead-icon { width: 44px; height: 44px; }
    .kpi { padding: 16px 18px; min-height: 88px; }
    .kpi-value { font-size: 28px; }
    .gap-card { padding: 14px 16px; }

    /* Força colunas do Streamlit a empilhar */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important;
        gap: 8px !important;
    }
    [data-testid="stHorizontalBlock"] > [data-testid="column"] {
        flex: 1 1 100% !important;
        width: 100% !important;
        min-width: 100% !important;
    }

    /* Sidebar vira drawer escondido por default em mobile */
    section[data-testid="stSidebar"] {
        width: 240px !important;
        min-width: 240px !important;
    }
}

@media (max-width: 640px) {
    .gp-pagehead { gap: 10px; }
    .gp-pagehead-left { gap: 12px; }
    .gp-pagehead-icon { width: 40px; height: 40px; }
    .gp-pagehead-title { font-size: 18px; }
    .gp-pagehead-sub { font-size: 12.5px; }
    .kpi-grid { grid-template-columns: 1fr !important; gap: 10px; }
    .kpi { padding: 14px 16px; min-height: 76px; }
    .kpi-value { font-size: 24px; }
    .kpi-icon { width: 36px; height: 36px; }

    .gap-card-head {
        flex-direction: column;
        align-items: flex-start;
        gap: 6px;
    }
    .gap-card-resposta { font-size: 13.5px; }
    .gap-card { padding: 12px 14px; }

    /* Tabelas em mobile: garantir scroll horizontal */
    .gp-table-wrap { border-radius: 8px; }
    .gp-table { font-size: 12.5px; }
    .gp-table thead th { padding: 10px 12px; font-size: 10px; }
    .gp-table tbody td { padding: 9px 12px; }
}

@media (max-width: 480px) {
    .main .block-container { padding-left: 0.75rem; padding-right: 0.75rem; }
    .gp-pagehead-title { font-size: 16px; }
    .gp-pagehead-sub { font-size: 11.5px; }
    .gp-brand-name { font-size: 16px; }
    .gp-brand-mark { width: 32px; height: 32px; }

    section[data-testid="stSidebar"] {
        width: 220px !important;
        min-width: 220px !important;
    }
    section[data-testid="stSidebar"] [role="radiogroup"] > label p {
        font-size: 13px;
    }
}
</style>
"""


# ============================================================================
# SVG icons (Lucide-style, scalable, currentColor)
# ============================================================================
def svg(name: str, size: int = 18) -> str:
    """Retorna o markup SVG de um ícone. Usa currentColor → herda do CSS."""
    paths = ICONS.get(name, ICONS["help"])
    return (
        f'<svg class="gp-ico" width="{size}" height="{size}" '
        f'viewBox="0 0 24 24">{paths}</svg>'
    )


ICONS: dict[str, str] = {
    # Brand / sidebar
    "alert-triangle": '<path d="M10.29 3.86 1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    # Page header / nav
    "layout-dashboard": '<rect x="3" y="3" width="7" height="9" rx="1"/><rect x="14" y="3" width="7" height="5" rx="1"/><rect x="14" y="12" width="7" height="9" rx="1"/><rect x="3" y="16" width="7" height="5" rx="1"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2Z"/><circle cx="12" cy="12" r="3"/>',
    "search": '<circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/>',
    "book-open": '<path d="M2 3h6a4 4 0 0 1 4 4v14a3 3 0 0 0-3-3H2z"/><path d="M22 3h-6a4 4 0 0 0-4 4v14a3 3 0 0 1 3-3h7z"/>',
    "network": '<rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/>',
    "clipboard-list": '<rect x="8" y="2" width="8" height="4" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11h4"/><path d="M12 16h4"/><path d="M8 11h.01"/><path d="M8 16h.01"/>',
    "users": '<path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/>',
    # KPIs
    "bar-chart": '<line x1="12" y1="20" x2="12" y2="10"/><line x1="18" y1="20" x2="18" y2="4"/><line x1="6" y1="20" x2="6" y2="16"/>',
    "octagon-x": '<polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/><line x1="15" y1="9" x2="9" y2="15"/><line x1="9" y1="9" x2="15" y2="15"/>',
    "alert-circle": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>',
    # Empty state
    "grid": '<rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/>',
    # Misc
    "help": '<circle cx="12" cy="12" r="10"/><path d="M9.09 9a3 3 0 0 1 5.83 1c0 2-3 3-3 3"/><line x1="12" y1="17" x2="12.01" y2="17"/>',
    "refresh": '<path d="M21 12a9 9 0 1 1-3-6.7L21 8"/><path d="M21 3v5h-5"/>',
    "trash": '<polyline points="3 6 5 6 21 6"/><path d="M19 6l-2 14a2 2 0 0 1-2 2H9a2 2 0 0 1-2-2L5 6"/><path d="M10 11v6"/><path d="M14 11v6"/>',
    "upload": '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>',
    "info": '<circle cx="12" cy="12" r="10"/><line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/>',
    "check-circle": '<path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><polyline points="22 4 12 14.01 9 11.01"/>',
}


def inject_theme() -> None:
    st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def render_brand() -> None:
    st.markdown(
        f"""
        <div class="gp-brand">
          <div class="gp-brand-mark">{svg("alert-triangle", 20)}</div>
          <div class="gp-brand-name">GapOps</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar_footer() -> None:
    st.markdown(
        '<div class="gp-foot">Gestão de Gaps Operacionais · v1.0</div>',
        unsafe_allow_html=True,
    )


def render_page_header(title: str, subtitle: str) -> None:
    st.markdown(
        f"""
        <div class="gp-pagehead">
          <div class="gp-pagehead-left">
            <div class="gp-pagehead-icon">{svg("alert-triangle", 26)}</div>
            <div class="gp-pagehead-text">
              <div class="gp-pagehead-title">{title}</div>
              <p class="gp-pagehead-sub">{subtitle}</p>
            </div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )
