"""
Extração automática de termos significativos das RESPOSTA LITERAL.

Quatro categorias detectadas:
  1. Siglas / acrônimos técnicos (ROI, SLA, T.I)
  2. Nomes próprios mencionados (pessoas / referências)
  3. Bigramas e termos correlacionados com gaps (CRITICO/CONFUSO)
  4. Setores referenciados nas respostas

Cada termo vem anotado com frequência, status dominante e setor de origem.
"""

from __future__ import annotations

import re
import unicodedata
from collections import Counter
from dataclasses import dataclass, field
from typing import Iterable

import pandas as pd

# ============================================================================
# Stopwords pt-BR (mínimas, suficientes pra essa task)
# ============================================================================

STOPWORDS_PT = frozenset({
    "a", "o", "e", "é", "as", "os", "da", "de", "do", "das", "dos",
    "para", "pra", "por", "com", "em", "na", "no", "nas", "nos",
    "um", "uma", "uns", "umas", "que", "qual", "quais", "se", "sim", "não",
    "nao", "ou", "ao", "aos", "às", "à", "como", "tem", "ter", "tinha",
    "foi", "ser", "está", "esta", "estou", "estão", "estamos", "ficou",
    "essa", "esse", "isso", "essas", "esses", "este", "esta", "isto",
    "voce", "você", "vc", "eu", "nos", "nós", "ele", "ela", "eles", "elas",
    "meu", "minha", "seu", "sua", "nosso", "nossa", "deles", "delas",
    "muito", "muita", "mais", "menos", "ja", "já", "também", "tambem",
    "porque", "pq", "porém", "porem", "mas", "então", "entao", "assim",
    "todos", "todas", "tudo", "nada", "algum", "alguns", "alguma", "algumas",
    "outro", "outra", "outros", "outras", "alguém", "alguem", "ninguém",
    "quando", "onde", "aqui", "ali", "lá", "la", "agora", "depois", "antes",
    "sobre", "entre", "até", "ate", "sem", "sob", "contra", "desde",
    "fazer", "faz", "feito", "fica", "ficar", "vai", "ir", "vem", "vir",
    "dar", "deu", "dão", "dao", "ver", "viu", "saber", "sabe", "sabia",
    "creio", "acho", "penso", "diria", "talvez", "tipo",
    "qualquer", "cada", "outras", "outros", "etc", "ex", "ai", "aí",
    "um pouco", "muito mais", "ja que", "por que", "neste", "nesta",
    "pelos", "pelas", "estamos", "estavamos", "será", "sera", "seria",
    "i", "ii", "iii",
    # Verbos comuns conjugados
    "tenho", "temos", "tinha", "tinham", "tiveram", "tendo",
    "sou", "somos", "era", "eram", "fui", "foram",
    "vou", "vamos", "iam", "vão", "vao",
    "fica", "ficam", "ficamos", "ficou", "ficaram",
})

# ============================================================================
# Tipos
# ============================================================================

@dataclass
class DiscoveredTerm:
    """Um termo descoberto automaticamente."""
    term: str
    category: str  # "sigla" | "nome" | "termo" | "setor"
    frequency: int
    dominant_status: str  # "CRITICO" | "CONFUSO" | "CLARO" | "MISTO"
    sectors: list[str] = field(default_factory=list)
    examples: list[str] = field(default_factory=list)  # respostas onde aparece


# ============================================================================
# Helpers
# ============================================================================

def _normalize(text: str) -> str:
    """Lowercase + sem acentos."""
    if not text:
        return ""
    nfd = unicodedata.normalize("NFD", str(text))
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").lower()


def _tokens(text: str) -> list[str]:
    """Tokens alfanuméricos, mantendo case original."""
    return re.findall(r"\b[A-Za-zÀ-ú][\wÀ-ú\.]*\b", str(text))


def _is_stopword(token: str) -> bool:
    return _normalize(token) in STOPWORDS_PT


def _dominant_status(statuses: Iterable[str]) -> str:
    """Status mais frequente no conjunto. Retorna 'MISTO' se empatar."""
    counter = Counter(statuses)
    if not counter:
        return "CLARO"
    most_common = counter.most_common(2)
    if len(most_common) > 1 and most_common[0][1] == most_common[1][1]:
        return "MISTO"
    return most_common[0][0]


# ============================================================================
# Extratores específicos
# ============================================================================

def extract_siglas(df: pd.DataFrame) -> list[DiscoveredTerm]:
    """
    Detecta siglas/acrônimos: 2-6 letras maiúsculas (com pontos opcionais).
    Ex: ROI, ROAS, T.I, SLA, KPI, CTR.
    """
    if df.empty or "RESPOSTA LITERAL" not in df.columns:
        return []

    pattern = re.compile(r"\b[A-Z][A-Z0-9\.]{1,5}[A-Z]\b")
    occurrences: dict[str, dict] = {}

    for _, row in df.iterrows():
        text = str(row["RESPOSTA LITERAL"])
        for match in pattern.findall(text):
            sigla = match.strip(".")
            if len(sigla) < 2 or sigla in {"NÃO", "NAO", "SIM", "OK"}:
                continue
            entry = occurrences.setdefault(sigla, {
                "freq": 0, "statuses": [], "sectors": set(), "examples": [],
            })
            entry["freq"] += 1
            entry["statuses"].append(row["status"])
            setor = str(row.get("Setor", "")).strip()
            if setor:
                entry["sectors"].add(setor)
            if len(entry["examples"]) < 3:
                entry["examples"].append(text[:120])

    out = []
    for term, data in occurrences.items():
        if data["freq"] < 1:  # qualquer sigla que aparece pelo menos 1x
            continue
        out.append(DiscoveredTerm(
            term=term,
            category="sigla",
            frequency=data["freq"],
            dominant_status=_dominant_status(data["statuses"]),
            sectors=sorted(data["sectors"]),
            examples=data["examples"],
        ))
    return sorted(out, key=lambda t: -t.frequency)


def extract_nomes(df: pd.DataFrame) -> list[DiscoveredTerm]:
    """
    Detecta nomes próprios mencionados nas respostas.

    Heurística: palavra capitalizada que NÃO está no início de frase E
    não é uma palavra comum capitalizada.
    """
    if df.empty or "RESPOSTA LITERAL" not in df.columns:
        return []

    # Words que costumam aparecer capitalizadas mas não são nomes próprios
    not_names = {
        # Tempo
        "Não", "Nao", "Sim", "Talvez", "Hoje", "Ontem", "Amanhã",
        "Janeiro", "Fevereiro", "Março", "Abril", "Maio", "Junho",
        "Julho", "Agosto", "Setembro", "Outubro", "Novembro", "Dezembro",
        "Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo",
        # Genéricos
        "Empresa", "Setor", "Time", "Equipe", "Cliente", "Pessoa", "Pessoas",
        "Caso", "Coisa", "Vez", "Vezes", "Tudo", "Algo", "Alguém", "Alguem",
        "Daí", "Então", "Entao", "Aí", "Tipo", "Sempre", "Nunca", "Ainda",
        # Substantivos comuns capitalizados (não pessoas)
        "Acesso", "Documento", "Documentos", "Informações", "Informacao",
        "Informação", "Grupo", "Grupos", "Processo", "Processos",
        "Sistema", "Sistemas", "Ferramenta", "Ferramentas", "Página",
        "Page", "Reunião", "Reuniões", "Email", "Mensagem", "Chamada",
        "Projeto", "Projetos", "Tarefa", "Tarefas", "Relatório", "Relatorio",
        "Planilha", "Pasta", "Arquivo", "Arquivos", "Link", "Senha",
        # Setores (já capturados na seção própria)
        "Trafego", "Tráfego", "Financeiro", "Marketing", "Vendas", "RH",
        "Operações", "Operacional", "Atendimento", "Suporte",
        "Tecnologia", "Compras", "Logística", "Comercial", "Estrutura",
        # Termos técnicos comuns no contexto (não são pessoas)
        "Ads", "Copy", "Vsl", "Whatsapp", "Infraestrutura", "Dev",
        "Gather", "Slack", "Discord", "Drive", "Sheets",
    }

    # Pra cada resposta, divide em frases e captura nomes do meio
    occurrences: dict[str, dict] = {}

    for _, row in df.iterrows():
        text = str(row["RESPOSTA LITERAL"])
        # Quebra em sentenças (ponto, exclamação, interrogação, ; ou nova linha)
        sentences = re.split(r"[.!?;\n]+", text)
        for sent in sentences:
            tokens = _tokens(sent.strip())
            if not tokens:
                continue
            # Pula a primeira palavra (sempre capitalizada por estar no início)
            for token in tokens[1:]:
                # Capitalizada de verdade (1ª maiúscula, resto minúscula) e >2 letras
                if not (len(token) >= 3 and token[0].isupper() and token[1:].islower()):
                    continue
                if token in not_names or _is_stopword(token):
                    continue
                entry = occurrences.setdefault(token, {
                    "freq": 0, "statuses": [], "sectors": set(), "examples": [],
                })
                entry["freq"] += 1
                entry["statuses"].append(row["status"])
                setor = str(row.get("Setor", "")).strip()
                if setor:
                    entry["sectors"].add(setor)
                if len(entry["examples"]) < 2:
                    entry["examples"].append(sent.strip()[:120])

    out = []
    for term, data in occurrences.items():
        if data["freq"] < 1:
            continue
        out.append(DiscoveredTerm(
            term=term,
            category="nome",
            frequency=data["freq"],
            dominant_status=_dominant_status(data["statuses"]),
            sectors=sorted(data["sectors"]),
            examples=data["examples"],
        ))
    return sorted(out, key=lambda t: -t.frequency)


def extract_bigrams(df: pd.DataFrame, min_freq: int = 2) -> list[DiscoveredTerm]:
    """
    Detecta bigramas (pares de palavras consecutivas) frequentes.

    Filtra: ambas as palavras devem ser não-stopwords ou ter
    pelo menos uma palavra de conteúdo.
    """
    if df.empty or "RESPOSTA LITERAL" not in df.columns:
        return []

    occurrences: dict[str, dict] = {}

    for _, row in df.iterrows():
        text = str(row["RESPOSTA LITERAL"]).lower()
        # Tokeniza só palavras, sem números/pontuação
        tokens = re.findall(r"\b[a-zà-ú][a-zà-ú]{2,}\b", text)

        for i in range(len(tokens) - 1):
            t1, t2 = tokens[i], tokens[i + 1]
            # Pula se ambas são stopwords
            if _is_stopword(t1) and _is_stopword(t2):
                continue
            # Pula se qualquer uma é muito curta
            if len(t1) < 3 or len(t2) < 3:
                continue
            bigram = f"{t1} {t2}"
            entry = occurrences.setdefault(bigram, {
                "freq": 0, "statuses": [], "sectors": set(), "examples": [],
            })
            entry["freq"] += 1
            entry["statuses"].append(row["status"])
            setor = str(row.get("Setor", "")).strip()
            if setor:
                entry["sectors"].add(setor)
            if len(entry["examples"]) < 2:
                entry["examples"].append(str(row["RESPOSTA LITERAL"])[:120])

    out = []
    for term, data in occurrences.items():
        if data["freq"] < min_freq:
            continue
        # Bonus: prioriza bigramas correlacionados com gaps
        gap_count = sum(1 for s in data["statuses"] if s != "CLARO")
        if gap_count == 0 and data["freq"] < min_freq + 1:
            continue  # bigramas só em CLARO precisam ser mais frequentes pra ter valor

        out.append(DiscoveredTerm(
            term=term,
            category="termo",
            frequency=data["freq"],
            dominant_status=_dominant_status(data["statuses"]),
            sectors=sorted(data["sectors"]),
            examples=data["examples"],
        ))
    return sorted(out, key=lambda t: -t.frequency)


def extract_setores_mencionados(df: pd.DataFrame) -> list[DiscoveredTerm]:
    """
    Detecta setores mencionados em respostas que NÃO são o setor do respondente.
    Usa a lista de setores da própria coluna 'Setor' como dicionário de busca.
    Deduplicate variantes (Tráfego/Trafego viram a mesma entrada).
    """
    if df.empty or "Setor" not in df.columns or "RESPOSTA LITERAL" not in df.columns:
        return []

    all_sectors = sorted({str(s).strip() for s in df["Setor"].dropna() if str(s).strip()})
    extra_sectors = {
        "Financeiro", "Marketing", "Vendas", "RH", "Recursos Humanos",
        "Operações", "Operacional", "Atendimento", "Suporte", "TI",
        "Tecnologia", "Compras", "Logística", "Comercial",
    }
    candidates = sorted(set(all_sectors) | extra_sectors)

    # occurrences indexado pela forma NORMALIZADA → evita duplicatas
    occurrences: dict[str, dict] = {}

    for _, row in df.iterrows():
        text = str(row["RESPOSTA LITERAL"])
        own_sector_norm = _normalize(str(row.get("Setor", "")))
        text_norm = _normalize(text)

        seen_in_this_row: set[str] = set()
        for candidate in candidates:
            cand_norm = _normalize(candidate)
            if not cand_norm or cand_norm == own_sector_norm:
                continue
            if cand_norm in seen_in_this_row:
                continue
            pattern = r"\b" + re.escape(cand_norm) + r"\b"
            if not re.search(pattern, text_norm):
                continue
            seen_in_this_row.add(cand_norm)

            entry = occurrences.setdefault(cand_norm, {
                "display_forms": Counter(),
                "freq": 0, "statuses": [], "sectors": set(), "examples": [],
            })
            entry["display_forms"][candidate] += 1
            entry["freq"] += 1
            entry["statuses"].append(row["status"])
            setor = str(row.get("Setor", "")).strip()
            if setor:
                entry["sectors"].add(setor)
            if len(entry["examples"]) < 2:
                entry["examples"].append(text[:120])

    out = []
    for _norm_key, data in occurrences.items():
        # Pega a variante mais comum (ex: prefere "Tráfego" sobre "Trafego" se foi mais usada)
        canonical = data["display_forms"].most_common(1)[0][0]
        out.append(DiscoveredTerm(
            term=canonical,
            category="setor",
            frequency=data["freq"],
            dominant_status=_dominant_status(data["statuses"]),
            sectors=sorted(data["sectors"]),
            examples=data["examples"],
        ))
    return sorted(out, key=lambda t: -t.frequency)


# ============================================================================
# Helper de ação sugerida (genérica por categoria)
# ============================================================================

def suggest_action(term: DiscoveredTerm) -> str:
    """Ação sugerida genérica baseada na categoria do termo."""
    if term.category == "sigla":
        if term.dominant_status in ("CRITICO", "CONFUSO"):
            return (
                f"Verificar se '{term.term}' está documentado e tem definição "
                f"clara acessível ao time. Possível candidato a entrar no glossário oficial."
            )
        return f"Sigla recorrente — considerar incluir definição padronizada na documentação."
    if term.category == "nome":
        return (
            f"'{term.term}' é referência de processo. Mapear papel/responsabilidade "
            f"e garantir que está formalmente documentado."
        )
    if term.category == "termo":
        if term.dominant_status == "CRITICO":
            return f"Padrão correlacionado a gaps críticos — investigar causa raiz."
        if term.dominant_status == "CONFUSO":
            return f"Padrão associado à comunicação confusa — revisar canal/template."
        return "Termo recorrente — monitorar evolução."
    if term.category == "setor":
        return (
            f"Setor {term.term} é mencionado por outras áreas — "
            f"reforçar canal de comunicação direta."
        )
    return "Investigar contexto."
