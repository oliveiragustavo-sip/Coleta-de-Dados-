"""Helpers pra renderizar tabelas estilizadas (HTML) em vez de st.dataframe.

Razão: as tabelas nativas do Streamlit em dark theme ficam contrastantes demais
e não respeitam o tema GapOps. Renderizar como HTML dá controle total e fica
responsivo (overflow-x:auto natural).
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st


TABLE_CSS = """
<style>
.gp-table-wrap {
    background: #11151e;
    border: 1px solid #1f2937;
    border-radius: 10px;
    overflow-x: auto;
    margin-bottom: 1rem;
}
.gp-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 13.5px;
}
.gp-table thead th {
    background: #0f1219;
    color: #9ca3af;
    font-weight: 600;
    font-size: 11px;
    text-transform: uppercase;
    letter-spacing: 0.06em;
    padding: 12px 16px;
    text-align: left;
    border-bottom: 1px solid #1f2937;
    white-space: nowrap;
}
.gp-table tbody td {
    padding: 11px 16px;
    color: #e5e7eb;
    border-bottom: 1px solid #1a1f2b;
    vertical-align: middle;
}
.gp-table tbody tr:last-child td { border-bottom: none; }
.gp-table tbody tr:hover td { background: #161b26; }

.gp-table .num {
    font-variant-numeric: tabular-nums;
    text-align: right;
    color: #d1d5db;
    font-weight: 600;
}
.gp-table .num.crit { color: #fca5a5; }
.gp-table .num.conf { color: #fde68a; }
.gp-table .num.zero { color: #4b5563; font-weight: 400; }
.gp-table .pill-cell {
    text-align: center;
}
.gp-table .pill {
    display: inline-block;
    padding: 3px 9px;
    border-radius: 4px;
    font-size: 10.5px;
    font-weight: 600;
    letter-spacing: 0.04em;
    text-transform: uppercase;
}
.gp-table .pill.crit {
    background: rgba(239, 68, 68, 0.12);
    color: #f87171;
    border: 1px solid rgba(239, 68, 68, 0.3);
}
.gp-table .pill.conf {
    background: rgba(250, 204, 21, 0.12);
    color: #facc15;
    border: 1px solid rgba(250, 204, 21, 0.3);
}
.gp-table .pill.claro {
    background: rgba(34, 197, 94, 0.12);
    color: #4ade80;
    border: 1px solid rgba(34, 197, 94, 0.3);
}
</style>
"""

_INJECTED = False


def _ensure_css() -> None:
    global _INJECTED
    if not _INJECTED:
        st.markdown(TABLE_CSS, unsafe_allow_html=True)
        _INJECTED = True


def render_table(
    df: pd.DataFrame,
    *,
    numeric_cols: tuple[str, ...] = (),
    crit_cols: tuple[str, ...] = (),
    conf_cols: tuple[str, ...] = (),
) -> None:
    """Renderiza um DataFrame como tabela HTML estilizada."""
    _ensure_css()

    if df.empty:
        st.caption("Sem dados.")
        return

    # Header
    headers_html = "".join(
        f"<th>{html.escape(str(c))}</th>" for c in df.columns
    )

    # Body
    rows_html: list[str] = []
    for _, row in df.iterrows():
        cells: list[str] = []
        for col in df.columns:
            val = row[col]
            if col in crit_cols:
                v = int(val) if pd.notna(val) else 0
                cls = "num crit" if v > 0 else "num zero"
                cells.append(f'<td class="{cls}">{v}</td>')
            elif col in conf_cols:
                v = int(val) if pd.notna(val) else 0
                cls = "num conf" if v > 0 else "num zero"
                cells.append(f'<td class="{cls}">{v}</td>')
            elif col in numeric_cols:
                v = int(val) if pd.notna(val) else 0
                cls = "num" if v > 0 else "num zero"
                cells.append(f'<td class="{cls}">{v}</td>')
            else:
                cells.append(f"<td>{html.escape(str(val))}</td>")
        rows_html.append("<tr>" + "".join(cells) + "</tr>")

    st.markdown(
        f'<div class="gp-table-wrap"><table class="gp-table">'
        f"<thead><tr>{headers_html}</tr></thead>"
        f'<tbody>{"".join(rows_html)}</tbody>'
        f"</table></div>",
        unsafe_allow_html=True,
    )
