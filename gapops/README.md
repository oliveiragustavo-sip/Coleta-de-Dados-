# GapOps · Painel de Gaps Operacionais

Painel de gaps operacionais com **layout dark estilo GapOps**, ingestão
híbrida (Google Sheets privada via Service Account + upload de CSV / XLSX / XML)
e classificação automática por palavras-chave.

## Stack

- **Streamlit** (Python) — UI e routing
- **st-gsheets-connection** — leitura de Google Sheets via Service Account
- **pandas** + **openpyxl** — processamento tabular (CSV / XLSX)
- **lxml** (stdlib) — parsing de XML

## Quickstart

```bash
# 1. Ambiente virtual (Python 3.10+)
python3 -m venv .venv
source .venv/bin/activate

# 2. Dependências
pip install -r requirements.txt

# 3. (opcional) Google Sheets
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# edite com seu JSON de Service Account

# 4. Run
streamlit run streamlit_app.py
```

App abre em `http://localhost:8501`.

**Pra testar agora mesmo sem configurar Sheets:**
sidebar → **Configuração** → faça upload de qualquer arquivo em
`data_samples/` (`exemplo.csv`, `exemplo.xlsx` ou `exemplo.xml`).

## Funcionalidades

### Ingestão (4 fontes suportadas)

| Fonte | Como funciona | Quando usar |
|---|---|---|
| **Google Sheets privada** | Service Account JSON em `secrets.toml`. Cache 5 min. | Produção, planilha sigilosa |
| **CSV** | Upload via sidebar. Detecta separador (`,` `;` `\t`) e encoding automaticamente. | Export rápido do Sheets |
| **XLSX** | Upload Excel. Se houver múltiplas abas, dá pra escolher qual ler. | Quando você já tem um Excel local |
| **XML** | Upload XML. Suporta dois layouts (rows planas + `<field name="...">`). | Exports legados |

### Classificação automática (motor de keywords)

Aplica sobre `RESPOSTA LITERAL`, com match tolerante a acentos e maiúsculas:

- 🔴 **CRITICO** — `não sabia`, `travou`, `falha`, `sem acesso`, `derrubar as contas`
- 🟡 **CONFUSO** — `telefone sem fio`, `falta de contexto`, `pela metade`, `informações cruzadas`, `terceiros`
- 🟢 **CLARO** — default (oculto da UI principal)

Precedência: `CRITICO > CONFUSO > CLARO`.

### Navegação (estilo GapOps)

| Seção | Conteúdo |
|---|---|
| **Dashboard de Gaps** | Cards de alerta + 4 KPIs (Total / Crítico / Confuso / Claro) + busca + filtros |
| **Configuração** | Conectar Sheets ou fazer upload (CSV / XLSX / XML) |
| **Achados** | Distribuição por setor, top setores críticos, frequência de keywords |
| **Glossário** | Dicionário de keywords + significado operacional + ação sugerida |
| **Matriz de Dependências** | Cruzamento Setor × Setor (menções nas respostas) |
| **Mapa de Fluxos** ✨ | Fluxograma Mermaid interativo das dependências entre setores |
| **Plano de Ação** | Itens acionáveis com prioridade (P0 / P1), exportável em CSV |
| **Contatos e Cadência** | Cadência de follow-up sugerida por respondente e setor |
| **Documentação Oficial** ✨ | Base de conhecimento consolidada · exporta `.md` e `.pdf` |

## Estrutura

```
.
├── streamlit_app.py           # Entrypoint + navegação
├── src/
│   ├── ingestion.py           # GSheets + CSV + XLSX + XML
│   ├── normalization.py       # Padronização Nome/Setor/PERGUNTA/RESPOSTA
│   ├── classification.py      # Motor de keywords
│   ├── theme.py               # CSS GapOps (dark, amarelo)
│   └── tabs/
│       ├── gaps.py            # Cards de alerta (página principal)
│       ├── configuracao.py    # Sheets + upload
│       ├── achados.py
│       ├── glossario.py
│       ├── matriz.py
│       ├── plano_acao.py
│       └── contatos.py
├── tests/
│   └── test_classification.py
├── data_samples/
│   ├── exemplo.csv
│   ├── exemplo.xlsx
│   └── exemplo.xml
├── .streamlit/
│   ├── config.toml            # Tema dark
│   └── secrets.toml.example   # Template Service Account
├── requirements.txt
└── README.md
```

## Configurando Google Sheets

1. **Google Cloud Console** → IAM & Admin → Service Accounts → **Create**
2. Na conta criada, **Keys → Add Key → Create new key → JSON**. Baixa o arquivo.
3. Abre a planilha → **Compartilhar** → cola o e-mail da Service Account
   (`xxx@projeto.iam.gserviceaccount.com`) com permissão **Leitor**.
4. Copie `.streamlit/secrets.toml.example` → `.streamlit/secrets.toml` e cole as
   chaves do JSON.
5. Defina `spreadsheet` (URL) e `worksheet` (nome da aba — default
   "Respostas ao formulário 1").

**Streamlit Cloud:** *Settings → Secrets* e cole o conteúdo do `secrets.toml`.

## Schema esperado

O dashboard procura colunas com estes nomes (matching tolerante a acento/case):

- `Nome` (alternativas: "Nome completo", "Seu nome")
- `Setor` (alternativas: "Departamento", "Área", "Time")
- `PERGUNTA FEITA` (alternativas: "Pergunta", "Questão")
- `RESPOSTA LITERAL` (alternativas: "Resposta", "Sua resposta")

**Se não houver colunas explícitas de pergunta/resposta**, o normalizador entra
em modo *wide-to-long*: cada coluna que não é identidade vira uma pergunta.
Útil pra Google Forms onde cada pergunta é uma coluna.

## Testes

```bash
pytest tests/ -v
```

15 testes cobrindo classificação (precedência, acentos, case, vazio, múltiplas
keywords).

## Deploy no Streamlit Cloud

1. Push pra um repo GitHub
2. https://share.streamlit.io → New app → conecte o repo
3. *Settings → Secrets* → cole o conteúdo do `secrets.toml` (sem prefixos)
4. Pronto

## Próximos passos sugeridos

- Webhook pra Slack quando um novo CRITICO aparecer
- Histórico (snapshot diário pra detectar tendência)
- Editor de keywords via UI (sem precisar de código)
- Export PDF do plano de ação
