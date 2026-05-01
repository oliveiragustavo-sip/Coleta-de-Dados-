"""
Camada de ingestão.

Quatro fontes suportadas:
  1. Google Sheets privada via Service Account (st-gsheets-connection).
  2. Upload manual de arquivo XML.
  3. Upload manual de arquivo CSV.
  4. Upload manual de arquivo XLSX (Excel).

Todas devolvem um pandas.DataFrame bruto que será passado pra normalize_dataframe.
"""

from __future__ import annotations

from io import BytesIO, StringIO
from xml.etree import ElementTree as ET

import pandas as pd
import streamlit as st
from streamlit_gsheets import GSheetsConnection


@st.cache_data(ttl=300, show_spinner=False)
def fetch_from_gsheets(worksheet: str | None = None) -> pd.DataFrame:
    """
    Lê a planilha privada via Service Account configurada em secrets.toml.

    Args:
        worksheet: Nome da aba (default lê de secrets ou usa "Respostas ao formulário 1").

    Returns:
        DataFrame bruto, exatamente como veio da planilha.
    """
    conn = st.connection("gsheets", type=GSheetsConnection)
    ws = worksheet or st.secrets.get("connections", {}).get("gsheets", {}).get(
        "worksheet", "Respostas ao formulário 1"
    )
    df = conn.read(worksheet=ws, ttl=300)
    if df is None:
        return pd.DataFrame()
    # Remove linhas totalmente vazias que o GSheets devolve às vezes
    return df.dropna(how="all").reset_index(drop=True)


def parse_xml_bytes(content: bytes) -> pd.DataFrame:
    """
    Lê um arquivo XML em bytes e devolve um DataFrame.

    Suporta dois layouts:

    (1) Lista plana de <row>:
        <root>
          <row><Nome>Ana</Nome><Setor>RH</Setor>...</row>
          <row>...</row>
        </root>

    (2) Estrutura <field name="..."/> (export estilo Forms):
        <responses>
          <response>
            <field name="Nome">Ana</field>
            <field name="Setor">RH</field>
            ...
          </response>
        </responses>
    """
    try:
        tree = ET.parse(BytesIO(content))
    except ET.ParseError as e:
        raise ValueError(f"XML inválido: {e}") from e

    root = tree.getroot()
    rows: list[dict] = []

    for child in root:
        record: dict[str, str] = {}
        sub_children = list(child)
        if not sub_children:
            continue

        uses_field_name = any(
            sc.tag.lower() == "field" and sc.get("name") for sc in sub_children
        )

        if uses_field_name:
            for sc in sub_children:
                name = sc.get("name")
                if not name:
                    continue
                record[str(name).strip()] = (sc.text or "").strip()
        else:
            for sc in sub_children:
                # Tag XML não aceita espaços, então convenção é underscore
                header = sc.tag.replace("_", " ").strip()
                record[header] = (sc.text or "").strip()

        if record:
            rows.append(record)

    return pd.DataFrame(rows)


def parse_csv_bytes(content: bytes, encoding: str = "utf-8") -> pd.DataFrame:
    """
    Lê um CSV em bytes. Detecta separador automaticamente (`,` `;` ou `\\t`)
    e tenta múltiplas codificações se a default falhar.
    """
    encodings = [encoding, "utf-8-sig", "latin-1", "cp1252"]
    last_err: Exception | None = None

    for enc in encodings:
        try:
            text = content.decode(enc)
            break
        except UnicodeDecodeError as e:
            last_err = e
    else:
        raise ValueError(f"Não foi possível decodificar o CSV: {last_err}")

    # Detecta separador pela primeira linha
    first_line = text.split("\n", 1)[0]
    if first_line.count(";") > first_line.count(","):
        sep = ";"
    elif first_line.count("\t") > first_line.count(","):
        sep = "\t"
    else:
        sep = ","

    try:
        df = pd.read_csv(StringIO(text), sep=sep, dtype=str, keep_default_na=False)
    except Exception as e:
        raise ValueError(f"Falha ao parsear CSV: {e}") from e

    df.columns = [str(c).strip() for c in df.columns]
    return df.dropna(how="all").reset_index(drop=True)


def _detect_header_row(df_no_header: pd.DataFrame, max_scan: int = 10) -> int:
    """
    Detecta em qual linha está o cabeçalho de verdade.

    Heurística: a primeira linha que parece "humana" (texto não-vazio, não-numérico,
    com palavras-chave como Nome/Setor/Pergunta/Resposta) é o header. Se nada bater,
    devolve 0 (a primeira linha é o header).
    """
    keywords = {
        "nome", "setor", "departamento", "pergunta", "resposta", "reposta",
        "questao", "questão", "carimbo", "timestamp", "criterio", "critério",
        "email", "e-mail", "função", "cargo",
    }

    best_row = 0
    best_score = -1

    rows_to_scan = min(max_scan, len(df_no_header))
    for i in range(rows_to_scan):
        row = df_no_header.iloc[i]
        # Conta células não-vazias
        non_empty = sum(1 for v in row if str(v).strip() and str(v).strip().lower() != "nan")
        if non_empty == 0:
            continue
        # Conta matches de keywords
        matches = 0
        for v in row:
            v_str = str(v).strip().lower()
            if any(kw in v_str for kw in keywords):
                matches += 1
        # Score: keywords pesam muito, células preenchidas pesam pouco
        score = matches * 10 + non_empty
        if score > best_score:
            best_score = score
            best_row = i

    return best_row


def parse_xlsx_bytes(
    content: bytes,
    sheet_name: str | int | None = None,
    auto_detect_header: bool = True,
) -> pd.DataFrame:
    """
    Lê um arquivo XLSX (Excel) com detecção automática de:
      - Aba certa (se sheet_name=None, escolhe a "melhor" entre as disponíveis)
      - Linha do cabeçalho (útil quando há linha vazia/separador antes do header)

    Args:
        content: bytes do arquivo .xlsx
        sheet_name: nome/índice da aba; None ativa detecção automática
        auto_detect_header: se True, escaneia até linha 10 procurando o cabeçalho real

    Returns:
        DataFrame bruto com headers no formato canônico.
    """
    try:
        xl = pd.ExcelFile(BytesIO(content), engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Falha ao abrir XLSX: {e}") from e

    # Resolve qual aba usar
    if sheet_name is None:
        sheet_name = pick_best_sheet(content) or xl.sheet_names[0]

    # Lê SEM header pra inspecionar a estrutura
    try:
        raw = pd.read_excel(
            BytesIO(content),
            sheet_name=sheet_name,
            header=None,
            dtype=str,
            keep_default_na=False,
            engine="openpyxl",
        )
    except Exception as e:
        raise ValueError(f"Falha ao ler aba {sheet_name!r}: {e}") from e

    if isinstance(raw, dict):
        raw = next(iter(raw.values()))

    if raw.empty:
        return pd.DataFrame()

    # Detecta linha do header
    header_row = _detect_header_row(raw) if auto_detect_header else 0

    # Aplica o header e retorna
    headers = [str(h).strip() for h in raw.iloc[header_row].tolist()]
    df = raw.iloc[header_row + 1:].copy()
    df.columns = headers

    # Remove colunas sem nome (ex: 'Unnamed: N' ou strings vazias)
    df = df.loc[:, [c for c in df.columns if c and not c.lower().startswith("unnamed")]]

    # Limpa linhas totalmente vazias
    df = df.dropna(how="all")
    df = df[df.apply(lambda r: any(str(v).strip() for v in r), axis=1)]

    return df.reset_index(drop=True)


def parse_xlsx_all_sheets(content: bytes) -> pd.DataFrame:
    """
    Lê TODAS as abas do XLSX, normaliza individualmente e concatena.

    Para cada aba:
      - Detecta header automaticamente (mesmo que tenha linhas vazias antes)
      - Filtra colunas vazias / Unnamed
      - Adiciona uma coluna `_aba_origem` com o nome da aba pra rastreabilidade

    Abas vazias ou sem dados utilizáveis são puladas silenciosamente.

    Returns:
        DataFrame único com todas as linhas de todas as abas.
    """
    try:
        xl = pd.ExcelFile(BytesIO(content), engine="openpyxl")
    except Exception as e:
        raise ValueError(f"Falha ao abrir XLSX: {e}") from e

    all_dfs: list[pd.DataFrame] = []

    for sheet in xl.sheet_names:
        try:
            df = parse_xlsx_bytes(content, sheet_name=sheet, auto_detect_header=True)
        except Exception:
            # Aba problemática (ex: gráfico, sem tabela) — pula sem quebrar
            continue
        if df.empty:
            continue
        df = df.copy()
        df["_aba_origem"] = sheet
        all_dfs.append(df)

    if not all_dfs:
        return pd.DataFrame()

    # Concatena com schemas potencialmente diferentes (preenche faltantes com vazio)
    combined = pd.concat(all_dfs, ignore_index=True, sort=False).fillna("")
    return combined


def pick_best_sheet(content: bytes) -> str | None:
    """
    Escolhe automaticamente a melhor aba pra extrair gaps.

    Prioridade:
      1. Aba com nome contendo "log" / "respota" / "resposta consolidada"
         (formato long/normalizado, ideal pro dashboard)
      2. Aba com nome contendo "respostas ao formulário"
      3. Primeira aba não-vazia
    """
    try:
        xl = pd.ExcelFile(BytesIO(content), engine="openpyxl")
    except Exception:
        return None

    sheets = xl.sheet_names

    # Prioridade 1: nomes com "log" (resposta de log = formato consolidado)
    for s in sheets:
        sl = s.lower()
        if "log" in sl or "consolidad" in sl:
            return s

    # Prioridade 2: "respostas ao formulário"
    for s in sheets:
        sl = s.lower()
        if "respost" in sl and ("formul" in sl or "form" in sl):
            return s

    # Fallback: primeira aba não-vazia
    for s in sheets:
        try:
            df = pd.read_excel(BytesIO(content), sheet_name=s, engine="openpyxl", nrows=1)
            if not df.empty:
                return s
        except Exception:
            continue

    return sheets[0] if sheets else None


def list_xlsx_sheets(content: bytes) -> list[str]:
    """Lista nomes das abas de um XLSX, pra UI deixar usuário escolher."""
    try:
        xl = pd.ExcelFile(BytesIO(content), engine="openpyxl")
        return xl.sheet_names
    except Exception:
        return []
