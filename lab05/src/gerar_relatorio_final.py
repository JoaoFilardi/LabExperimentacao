"""Gerador reproduzível do Relatório Final consolidado do LAB05 (Issue #72 — Parte Escrita).

Segue rigorosamente a estrutura, os estilos tipográficos e a paleta visual do modelo oficial
da disciplina (``Template_Relatorio_Laboratorio.docx``), removendo todos os blocos de
``ORIENTAÇÃO`` e eliminando o parágrafo oculto de injeção de prompt presente no modelo.

Saídas geradas em ``lab05/``:
- ``Relatorio_Lab05_Final.docx``: documento Word completo formatado com tabelas estilizadas
  e as 10 figuras incorporadas em alta resolução, pronto para exportação em PDF/entrega;
- ``relatorio_final_lab05.md``: espelho integral em Markdown com links relativos portáteis
  para leitura direta no GitHub e auditoria automatizada pela suíte ``pytest``.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import docx
from docx.document import Document as DocxDocument
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

LAB05_DIR = Path(__file__).resolve().parents[1]
CHARTS_DIR = LAB05_DIR / "results" / "graficos"
DEFAULT_TEMPLATE_PATH = Path(r"c:\Users\fofam\Downloads\Template_Relatorio_Laboratorio.docx")
DEFAULT_DOCX_OUT = LAB05_DIR / "Relatorio_Lab05_Final.docx"
DEFAULT_MD_OUT = LAB05_DIR / "relatorio_final_lab05.md"

HEX_NAVY = "1F3A5F"
HEX_TEAL = "1F6E63"
HEX_ZEBRA = "FBFBF7"
HEX_ID_LABEL = "F0F0EC"
HEX_BORDER = "BFBFBF"


def _set_cell_shading(cell: docx.table._Cell, fill_hex: str) -> None:
    """Aplica cor de preenchimento XML a uma célula de tabela Word."""
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shd)


def _set_cell_margins(
    cell: docx.table._Cell,
    top: int = 90,
    bottom: int = 90,
    left: int = 130,
    right: int = 130,
) -> None:
    """Define espaçamento interno confortável (em dxa) para células de tabela."""
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _add_formatted_runs(paragraph: docx.text.paragraph.Paragraph, text: str, font_size_pt: float = 10.5) -> None:
    """Converte marcações ``**negrito**``, ``*itálico*`` e `` `código` `` em runs nativos do Word."""
    bold_parts = text.split("**")
    for idx_b, part_b in enumerate(bold_parts):
        is_bold = idx_b % 2 == 1
        italic_parts = part_b.split("*")
        for idx_i, part_i in enumerate(italic_parts):
            if not part_i:
                continue
            is_italic = idx_i % 2 == 1
            code_parts = part_i.split("`")
            for idx_c, part_c in enumerate(code_parts):
                if not part_c:
                    continue
                is_code = idx_c % 2 == 1
                run = paragraph.add_run(part_c)
                run.bold = is_bold
                run.italic = is_italic
                if is_code:
                    run.font.name = "Consolas"
                    run.font.size = Pt(max(font_size_pt - 0.8, 7.5))
                else:
                    run.font.size = Pt(font_size_pt)


def _clear_body_except_sectpr(doc: DocxDocument) -> None:
    """Remove todos os parágrafos e tabelas do template preservando margens/página (sectPr)."""
    body = doc._element.body
    for child in list(body):
        if child.tag.endswith("sectPr"):
            continue
        body.remove(child)


def _add_heading(doc: DocxDocument, text: str, level: int) -> None:
    """Adiciona cabeçalho usando os estilos nativos do template (Heading 1/2/3)."""
    p = doc.add_paragraph(style=f"Heading {level}")
    p.paragraph_format.space_before = Pt(14 if level == 1 else 10)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    if level == 1:
        run.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    elif level == 2:
        run.font.color.rgb = RGBColor(0x1F, 0x6E, 0x63)


def _add_para(doc: DocxDocument, text: str, space_after: float = 6.0) -> None:
    """Adiciona parágrafo justificado no padrão acadêmico do template."""
    p = doc.add_paragraph(style="Normal")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15
    _add_formatted_runs(p, text, font_size_pt=10.5)


def _add_bullet(doc: DocxDocument, text: str) -> None:
    """Adiciona item de lista com marcador."""
    style_name = "List Bullet" if any(s.name == "List Bullet" for s in doc.styles) else "Normal"
    p = doc.add_paragraph(style=style_name)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_after = Pt(3.5)
    p.paragraph_format.line_spacing = 1.12
    prefix = "" if style_name == "List Bullet" else "• "
    _add_formatted_runs(p, prefix + text, font_size_pt=10.2)


def _add_id_table(doc: DocxDocument, rows_data: list[tuple[str, str]]) -> None:
    """Cria a tabela oficial de identificação do cabeçalho no estilo exato do template."""
    tbl = doc.add_table(rows=len(rows_data), cols=2)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = (Inches(2.2), Inches(4.3))
    for r_idx, (k, v) in enumerate(rows_data):
        row = tbl.rows[r_idx]
        c0, c1 = row.cells[0], row.cells[1]
        c0.width, c1.width = widths[0], widths[1]
        _set_cell_shading(c0, HEX_ID_LABEL)
        _set_cell_margins(c0, top=75, bottom=75)
        _set_cell_margins(c1, top=75, bottom=75)
        c0.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        c1.vertical_alignment = WD_ALIGN_VERTICAL.CENTER

        p0 = c0.paragraphs[0]
        p0.paragraph_format.space_after = Pt(0)
        r0 = p0.add_run(k)
        r0.bold = True
        r0.font.size = Pt(10.0)

        p1 = c1.paragraphs[0]
        p1.paragraph_format.space_after = Pt(0)
        _add_formatted_runs(p1, v, font_size_pt=10.0)

    spacer = doc.add_paragraph(style="Normal")
    spacer.paragraph_format.space_after = Pt(6)


def _add_styled_table(
    doc: DocxDocument,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
    font_size_pt: float = 9.0,
) -> None:
    """Adiciona tabela com cabeçalho verde-petróleo (#1F6E63) e linhas zebradas (#FBFBF7)."""
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

    # Cabeçalho (repetido caso a tabela quebre página)
    hdr_row = tbl.rows[0]
    tr_pr = hdr_row._tr.get_or_add_trPr()
    tr_pr.append(OxmlElement("w:tblHeader"))

    for c_idx, h_text in enumerate(headers):
        cell = hdr_row.cells[c_idx]
        if col_widths_in:
            cell.width = Inches(col_widths_in[c_idx])
        _set_cell_shading(cell, HEX_TEAL)
        _set_cell_margins(cell, top=80, bottom=80, left=100, right=100)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        p = cell.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        run = p.add_run(h_text)
        run.bold = True
        run.font.size = Pt(font_size_pt)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, r_vals in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        # Evita quebra de linha no meio de uma célula curta
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        fill = HEX_ZEBRA if r_idx % 2 == 0 else ""
        for c_idx, val in enumerate(r_vals):
            cell = row.cells[c_idx]
            if col_widths_in:
                cell.width = Inches(col_widths_in[c_idx])
            if fill:
                _set_cell_shading(cell, fill)
            _set_cell_margins(cell, top=65, bottom=65, left=100, right=100)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.08
            _add_formatted_runs(p, val, font_size_pt=font_size_pt)

    spacer = doc.add_paragraph(style="Normal")
    spacer.paragraph_format.space_after = Pt(5)


def _add_figure(doc: DocxDocument, image_path: Path, caption: str, width_in: float = 6.2) -> None:
    """Incorpora figura PNG centralizada seguida de legenda numerada."""
    if not image_path.exists():
        raise FileNotFoundError(f"Figura ausente para incorporação no relatório: {image_path}")

    p_img = doc.add_paragraph(style="Normal")
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(6)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    run_img = p_img.add_run()
    run_img.add_picture(str(image_path), width=Inches(width_in))

    cap_style = "Caption" if any(s.name == "Caption" for s in doc.styles) else "Normal"
    p_cap = doc.add_paragraph(style=cap_style)
    p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_cap.paragraph_format.space_after = Pt(8)
    r_cap = p_cap.add_run(caption)
    r_cap.italic = True
    r_cap.font.size = Pt(9.2)
    r_cap.font.color.rgb = RGBColor(0x33, 0x33, 0x33)


# ==============================================================================
# CONTEÚDO ESTRUTURADO ÚNICO (FONTE DA VERDADE PARA DOCX E MARKDOWN)
# ==============================================================================

ID_ROWS: list[tuple[str, str]] = [
    ("Curso", "Engenharia de Software — PUC Minas"),
    ("Disciplina", "Laboratório de Experimentação de Software"),
    ("Turno / Período", "Noite / 6º"),
    ("Professor(a)", "Danilo Maia"),
    (
        "Laboratório",
        "Lab05 — Experimento em Software Real: Desempenho e Consumo de Recursos (PostgreSQL 17.12 × 18.7)",
    ),
    ("Grupo (trio)", "João Victor Filardi Souza Pinto · Kayque Allan · Tiago Boaventura Amaral"),
    (
        "Link do repositório / GitHub Projects",
        "https://github.com/JoaoFilardi/LabExperimentacao | https://github.com/JoaoFilardi/LabExperimentacao/projects",
    ),
    ("Data de entrega", "03/12/2026"),
]

CRITERIA_HEADERS = ["Critério", "Evidência Objetiva e Números Verificados", "Fontes Públicas e Acesso"]
CRITERIA_ROWS = [
    [
        "**Real**",
        "SGBD objeto-relacional open source com **+40 anos de desenvolvimento ativo** (desde 1986, UC Berkeley), conformidade ACID desde 2001, governança pública (*PostgreSQL Global Development Group*) e utilitário oficial `pgbench`. Casos públicos incluem **OpenAI** (ChatGPT: `800 milhões` de usuários e milhões de QPS) e **GitLab.com** (`60.000` a `80.000` TPS em picos), além de Apple, Spotify, Instagram, Reddit e NASA.",
        "postgresql.org/about, postgresql.org/docs/current/pgbench.html, OpenAI Engineering e GitLab Blog (25/11 e 02/12/2026)",
    ],
    [
        "**Em operação**",
        "Política formal de **5 anos de suporte** por versão principal: **PG 17** (`17.12` em `12/11/2026`, suporte até `08/11/2029`) e **PG 18** (`18.7` em `12/11/2026`, suporte até `14/11/2030`). Segundo telemetria da Datadog, **60%** das organizações monitoradas operam ao menos uma instância PostgreSQL em produção (`65%` em nuvem gerenciada e `44,6%` *self-hosted*).",
        "postgresql.org/support/versioning, Docker Hub library/postgres e Datadog State of Postgres (25/11 e 02/12/2026)",
    ],
    [
        "**Alto impacto**",
        "**#1 SGBD mais utilizado** no *Stack Overflow Developer Survey 2026* (**57,9%** entre `6.984` respondentes; alta ante `55,6%` em 2025, superando SQLite `42,1%` e MySQL `35,1%`). **4º lugar geral** no *DB-Engines Ranking* (score **689,69**, 5× *DBMS of the Year*). Na API do Docker Hub, cresceu de `12.728.966.579` (`25/11/2026`) para **12.899.426.545 pulls** (`02/12/2026`), ritmo real de **+170.459.966 pulls em 7 dias (~24,35 milhões/dia)**.",
        "Stack Overflow Survey 2025/2026, DB-Engines Ranking e Docker Hub Official API (25/11 e 02/12/2026)",
    ],
]

REUSE_HEADERS = ["Laboratório", "O que foi reaproveitado no LAB05", "O que foi construído de novo no LAB05"]
REUSE_ROWS = [
    [
        "**Lab01**",
        "Gestão de fluxo em Kanban no GitHub Projects (v2), automação em Python e separação estrita entre dados brutos (`raw/`) e tratados (`processed/`).",
        "Orquestração de benchmark transacional sobre SGBD real (`pgbench`), coleta paralela de recursos (`psutil`/`docker stats`) e auditoria automática de `pg_settings`.",
    ],
    [
        "**Lab02**",
        "Estruturação experimental com modelo GQM (Basili et al., 1994), tratamentos A × B, hipóteses *a priori*, contrabalanceamento de ordem e 4 ameaças à validade (Wohlin et al., 2012).",
        "Delineamento em **12 blocos contrabalanceados ABBA** para software de infraestrutura (índice temporal médio exato `6,5` vs. `6,5`) com sementes determinísticas pareadas.",
    ],
    [
        "**Lab03**",
        "Dicionários de dados auditáveis, foco em métricas operacionais de produção e validação automatizada com suíte `pytest`.",
        "Validador cruzado entre `tps`, duração *wall-clock* e séries temporais de 1 s (`21` testes automatizados aprovados em `lab05/tests/`).",
    ],
    [
        "**Lab04**",
        "Árvore rigorosa de decisão estatística (Shapiro-Wilk e Levene antes da escolha paramétrica/não paramétrica), controle de Erro Tipo I e tamanho do efeito.",
        "Correção de Bonferroni motivada por correlação de Spearman, dupla análise de sensibilidade e modelagem quantitativa de impacto empresarial (`OOMKill`, frotas RDS e UX).",
    ],
]

CATEGORIES_HEADERS = ["#", "Categoria", "Classificação Consolidada", "Justificativa Baseada no Método Executado"]
CATEGORIES_ROWS = [
    [
        "1",
        "**Natureza**",
        "**Aplicada**",
        "Investiga uma decisão prática real de engenharia e operações: migrar bancos de produção do PostgreSQL 17 para o 18, gerando recomendações diretas sobre limites de RAM em containers e `pg_upgrade`.",
    ],
    [
        "2",
        "**Objetivos**",
        "**Explicativa** *(base descritiva)*",
        "Além de caracterizar as distribuições das duas versões, testa relações causais entre o fator manipulado (versão do SGBD) e quatro variáveis de resposta, explicando os efeitos via auditoria de `pg_settings`.",
    ],
    [
        "3",
        "**Abordagem**",
        "**Quantitativa**",
        "Todas as respostas são medidas contínuas em escala de razão (`ms`, `tx/s`, `%`, `MiB`), avaliadas por estatística descritiva, testes de hipótese, tamanho do efeito e projeções paramétricas.",
    ],
    [
        "4",
        "**Procedimentos**",
        "**Experimento controlado**",
        "Manipulação deliberada de 1 fator com 2 níveis (`PG17.12` × `PG18.7`), mantendo fixos hardware, esquema, volume (`scale=10`), concorrência (`8` clientes), `postgresql.conf` base e sementes.",
    ],
    [
        "5",
        "**Tempo**",
        "**Transversal** *(pontual)*",
        "Coleta definitiva realizada em janela contínua de `15 min 14 s` (`25/11/2026`), comparando versões congeladas sem acompanhamento longitudinal de meses.",
    ],
    [
        "6",
        "**Controle**",
        "**Alto controle** *(laboratorial Windows 11)*",
        "Isolamento sequencial estrito, warm-up padronizado e blocos ABBA asseguraram `CV ≤ 3,24%`, reconhecendo-se ruído residual inevitável de processos de fundo do Windows 11.",
    ],
    [
        "7",
        "**Nível de evidência**",
        "**Moderado-alto (interna); baixo (externa)**",
        "Forte evidência causal interna nas condições testadas (`60` execuções válidas, `1,65M` transações), porém baixa generalização direta para servidores Linux com `io_uring` e bases maiores que a RAM.",
    ],
]

SPRINTS_HEADERS = ["Sprint", "Entregas Efetuadas", "Responsável(is) (Assignee)", "Issues"]
SPRINTS_ROWS = [
    [
        "**Lab05S01**",
        "Seleção do PostgreSQL, comprovação verificada dos 3 critérios, RQ, 1ª versão das 7 categorias, modelo GQM, hipóteses e variáveis (`planejamento_metodologico.md`).",
        "João Victor Filardi Souza Pinto",
        "`#63`",
    ],
    [
        "**Lab05S01**",
        "Infraestrutura Docker dual-version (`docker-compose.yml`, `postgresql-baseline.conf`), orquestrador e execução/validação da coleta piloto de 12 rodadas (`planejamento_coleta_ambiente.md`, `coleta_piloto.py`).",
        "Kayque Allan",
        "`#64`",
    ],
    [
        "**Lab05S01**",
        "Contextualização permanente do estudo, definição das escalas de razão, árvore de decisão estatística, Bonferroni, tamanho do efeito e plano visual (`planejamento_analise_estatistica.md`).",
        "Tiago Boaventura Amaral",
        "`#65`",
    ],
    [
        "**Lab05S02**",
        "Execução definitiva de 72 rodadas ABBA (`1.657.378` transações SQL), auditoria completa de `pg_settings`, validador automatizado e testes (`execucao_validacao_coleta.md`, `executar_coleta.py`, `validar_dados.py`).",
        "João Victor Filardi Souza Pinto",
        "`#66`",
    ],
    [
        "**Lab05S02**",
        "Revisão pós-execução da metodologia, atualização das 7 categorias e análise dos 4 domínios de ameaças à validade com mitigações (`metodologia_e_ameacas_validade.md`).",
        "Tiago Boaventura Amaral",
        "`#67`",
    ],
    [
        "**Lab05S02**",
        "Estatística descritiva, Shapiro-Wilk/Levene, Student *t* e Mann-Whitney U, Bonferroni, correlação de Spearman, sensibilidade e gráficos `01`–`06` (`analise_estatistica.md`, `analise_estatistica.py`).",
        "Kayque Allan",
        "`#68`",
    ],
    [
        "**Lab05S03**",
        "Avaliação de relevância prática vs. estatística, levantamento de fontes públicas, modelagem de risco `OOMKill`/frotas RDS e gráficos `07`–`10` (`relatorio_impacto_resultados.md`, `impacto_resultados.py`).",
        "Tiago Boaventura Amaral",
        "`#69`",
    ],
    [
        "**Lab05S03**",
        "Consolidação metodológica S01–S03, matriz de coerência ponta a ponta, síntese teórica, conclusões, limitações e testes de consistência (`documentacao_metodologica_consolidada.md`).",
        "João Victor Filardi Souza Pinto",
        "`#70`",
    ],
    [
        "**Lab05S03**",
        "Preparação do dossiê consolidado, roteiro de demonstração técnica, catálogo de evidências e auditoria automatizada de links/números (`documento_final.md`, `evidencias_e_demonstracao.md`).",
        "Kayque Allan",
        "`#71`",
    ],
    [
        "**Lab05Final**",
        "Consolidação final e geração do Relatório Final no modelo oficial da disciplina (`Relatorio_Lab05_Final.docx` e `relatorio_final_lab05.md`).",
        "João Victor Filardi · Kayque Allan · Tiago Boaventura",
        "`#72`",
    ],
]

METRICS_HEADERS = ["RQ", "Métrica", "Definição Operacional Exata", "Unidade / Escala", "Ferramenta / Fonte"]
METRICS_ROWS = [
    [
        "**RQ1**",
        "Latência média (`latencia_media_ms`)",
        "Razão entre o tempo total gasto nas transações concluídas da rodada e `transacoes_processadas` (`latency average` reportado pelo `pgbench`).",
        "`ms` (Razão)",
        "`pgbench` → `benchmark_validado.csv`",
    ],
    [
        "**RQ2**",
        "Vazão sustentada (`tps`)",
        "`transacoes_processadas / duracao_liquida_s` excluindo o tempo inicial de abertura de conexões (`tps = ... without initial connection time`).",
        "`tx/s` (Razão)",
        "`pgbench` → `benchmark_validado.csv`",
    ],
    [
        "**RQ3**",
        "Consumo médio de CPU (`cpu_media_pct`)",
        "Média aritmética das amostras de `1,0 s` da soma de uso de CPU da árvore de processos da instância (`postmaster` + backends + workers; `100% = 1 núcleo lógico`).",
        "`%` (Razão)",
        "`psutil` (`1,0 s`) / equivalente `docker stats`",
    ],
    [
        "**RQ4**",
        "Memória RAM média (`memoria_media_mib`)",
        "Média aritmética das amostras de `1,0 s` da soma da memória residente física (RSS / `MEM USAGE`) de todos os processos da instância ativa.",
        "`MiB` (Razão)",
        "`psutil` (`1,0 s`) → `resource_timeseries_validado.csv`",
    ],
    [
        "**RQ4-Pico** *(Inov.)*",
        "Pico de memória (`memoria_pico_mib`)",
        "Valor máximo observado da soma de memória RSS da árvore de processos ao longo da janela de `10 s` de cada repetição (avaliação de *headroom* / `OOMKill`).",
        "`MiB` (Razão)",
        "`psutil` (`1,0 s`) → `benchmark_validado.csv`",
    ],
    [
        "**RQ4-Proc** *(Inov.)*",
        "Processos ativos (`num_processos_pg`)",
        "Contagem instantânea a cada `1,0 s` do processo principal `postgres.exe` somado a todos os seus processos filhos ativos durante o benchmark.",
        "Contagem (Razão)",
        "`psutil` → `resource_timeseries_validado.csv`",
    ],
    [
        "**Controle** *(Inov.)*",
        "Tempo de conexão (`tempo_conexao_inicial_ms`) e `pg_settings`",
        "Tempo de *handshake* inicial das 8 sessões (`initial connection time`) e *diff* estruturado de `SELECT name, setting FROM pg_settings` (`380` vs. `400` parâmetros).",
        "`ms` / Chave-valor",
        "`pgbench` / `psql` → `metadata_ambiente.json`",
    ],
]

PG_SETTINGS_HEADERS = ["Parâmetro", "PostgreSQL 17.12", "PostgreSQL 18.7", "Significado Arquitetural e Efeito nos Resultados"]
PG_SETTINGS_ROWS = [
    [
        "`data_checksums`",
        "`off`",
        "**`on`**",
        "Habilitado por padrão no `initdb` do PG18: calcula/valida checksums CRC em páginas de dados contra corrupção silenciosa (*bit rot*), adicionando leve custo (~1–2%) em leitura/escrita.",
    ],
    [
        "`io_method` *(novo)*",
        "*(inexistente)*",
        "**`worker`**",
        "Novo subsistema nativo de I/O Assíncrono (AIO) ativo de fábrica em plataformas sem `io_uring` (como Windows).",
    ],
    [
        "`io_workers` *(novo)*",
        "*(inexistente)*",
        "**`3`**",
        "Aloca 3 processos *background workers* dedicados a requisições de I/O, explicando o salto exato de `14` para `17` processos ativos na instância.",
    ],
    [
        "`effective_io_concurrency` / `maintenance_io_concurrency`",
        "`0` / `0`",
        "**`16` / `16`**",
        "Novos padrões de pré-busca e concorrência de I/O alinhados ao subsistema AIO do PostgreSQL 18.",
    ],
    [
        "`shared_memory_size`",
        "`279 MB`",
        "**`286 MB`**",
        "Crescimento automático de `+7 MB` na memória compartilhada sob o mesmo `shared_buffers = 256MB`, acomodando filas e estruturas de controle do AIO.",
    ],
]

DESC_HEADERS = ["RQ", "Métrica", "Versão", "n", "Média", "Mediana", "DP", "CV (%)", "Mín – Máx", "IQR", "P95"]
DESC_ROWS = [
    ["RQ1", "Latência (`ms`)", "PG17.12", "30", "2,8355", "2,8245", "0,0701", "2,47%", "2,7290 – 3,0020", "0,0935", "2,9625"],
    ["RQ1", "Latência (`ms`)", "PG18.7", "30", "2,8848", "2,8715", "0,0760", "2,64%", "2,7730 – 3,0960", "0,0850", "3,0250"],
    ["RQ2", "TPS (`tx/s`)", "PG17.12", "30", "2.820,48", "2.830,30", "68,94", "2,44%", "2.661,96 – 2.928,42", "93,38", "2.914,50"],
    ["RQ2", "TPS (`tx/s`)", "PG18.7", "30", "2.772,61", "2.783,93", "71,34", "2,57%", "2.581,64 – 2.882,20", "82,20", "2.863,00"],
    ["RQ3", "CPU (`%`)", "PG17.12", "30", "489,18", "488,27", "15,38", "3,14%", "441,80 – 512,42", "13,23", "508,84"],
    ["RQ3", "CPU (`%`)", "PG18.7", "30", "493,97", "496,78", "16,02", "3,24%", "439,49 – 521,81", "14,45", "513,06"],
    ["RQ4", "Memória (`MiB`)", "PG17.12", "30", "496,58", "500,33", "15,86", "3,19%", "443,83 – 512,47", "9,79", "511,81"],
    ["RQ4", "Memória (`MiB`)", "PG18.7", "30", "536,93", "541,64", "15,88", "2,96%", "490,75 – 551,18", "14,05", "550,49"],
]

HYP_HEADERS = [
    "RQ",
    "Shapiro-Wilk (p PG17 / PG18)",
    "Teste Selecionado",
    "Estatística",
    "p bruto / p Bonf.",
    "Rejeita H₀ (α_adj=0,0125)?",
    "Dif. PG18 − PG17 (IC 95%)",
    "Tamanho do Efeito",
]
HYP_ROWS = [
    [
        "**RQ1**",
        "`0,1887` / `0,0565`",
        "Teste *t* de Student",
        "`t = 2,6091`",
        "`0,0115` / `0,0461`",
        "**Sim**",
        "`+0,0493 ms` (`+1,74%`) `[+0,0115; +0,0871]`",
        "`d = +0,6737` (**médio**)",
    ],
    [
        "**RQ2**",
        "`0,2693` / `0,1307`",
        "Teste *t* de Student",
        "`t = -2,6427`",
        "`0,0106` / `0,0422`",
        "**Sim**",
        "`-47,87 tx/s` (`-1,70%`) `[-84,13; -11,61]`",
        "`d = -0,6823` (**médio**)",
    ],
    [
        "**RQ3**",
        "`0,00012` / `0,00968`",
        "Mann-Whitney U",
        "`U = 559,0`",
        "`0,1087` / `0,4348`",
        "**Não**",
        "`+4,79 pp` (`+0,98%`) `[-3,33; +12,91]`",
        "`r = +0,2422` (**pequeno**)",
    ],
    [
        "**RQ4**",
        "`1,50e-6` / `5,57e-6`",
        "Mann-Whitney U",
        "`U = 837,0`",
        "`1,10e-8` / `4,41e-8`",
        "**Sim**",
        "`+40,35 MiB` (`+8,13%`) `[+32,15; +48,55]`",
        "`r = +0,8600` (**grande**)",
    ],
]

FLEET_HEADERS = [
    "Cenário de Escala Corporativa",
    "Instâncias",
    "RAM Média Extra (IC 95%)",
    "Workers Extras",
    "Custo Anual Equiv. AWS RDS (db.t4g – db.m6i)",
]
FLEET_ROWS = [
    ["Aplicação única / monolito pequeno", "1", "`+0,04 GiB` (`[0,03; 0,05]`)", "`+3`", "`US$ 5,56 – US$ 7,68`"],
    ["Pequena empresa (dev + staging + prod)", "10", "`+0,39 GiB` (`[0,31; 0,47]`)", "`+30`", "`US$ 55,56 – US$ 76,79`"],
    ["Médio porte (arquitetura de microsserviços)", "50", "`+1,97 GiB` (`[1,57; 2,37]`)", "`+150`", "`US$ 277,79 – US$ 383,94`"],
    ["Fintech / SaaS multi-serviço", "250", "`+9,85 GiB` (`[7,85; 11,85]`)", "`+750`", "`US$ 1.388,96 – US$ 1.919,72`"],
    ["Grande plataforma SaaS / provedor DBaaS", "1.000", "**`+39,40 GiB`** (`[31,39; 47,41]`)", "**`+3.000`**", "**`US$ 5.555,83 – US$ 7.678,86`**"],
]

THREATS_HEADERS = ["Domínio (Wohlin et al., 2012)", "Ameaças Identificadas", "Status Final e Mitigação Aplicada"]
THREATS_ROWS = [
    [
        "**Validade de Conclusão**",
        "Tamanho amostral (`C1`), violação de normalidade (`C2`), múltiplas comparações (`C3`), variabilidade (`C4`) e `autovacuum` (`C5`).",
        "**Mitigada (`C1–C4`) / Parcial (`C5`):** `n = 30` repetições por versão (`CV ≤ 3,24%`), seleção guiada por Shapiro-Wilk e Levene, correção de Bonferroni (`α_adj = 0,0125`) e preservação integral de outliers com dupla análise de sensibilidade.",
    ],
    [
        "**Validade Interna**",
        "Processos de fundo no Windows (`I1`), deriva térmica/ordem (`I2`), cache frio (`I3`), mudanças padrão em `pg_settings` (`I4`) e disputa entre instâncias (`I5`).",
        "**Mitigada (`I2, I3, I5`) / Controlada (`I1, I4`):** 12 blocos ABBA com índice médio exato `6,5` vs. `6,5`, `5 s` de warm-up descartado, execução estritamente sequencial e auditoria de `pg_settings` distinguindo comportamento nativo do PG18 de erro de configuração.",
    ],
    [
        "**Validade de Construto**",
        "Lei de Goodhart (`Co1`), carga sintética TPC-B (`Co2`), medição RSS via `psutil` vs. cgroups (`Co3`) e tempo de abertura de conexões (`Co4`).",
        "**Mitigada (`Co1, Co4`) / Delimitada (`Co2, Co3`):** avaliação conjunta de 4 métricas primárias + pico/processos, padronização de TPS sem handshake inicial e aplicação idêntica do monitor `psutil` nas duas versões.",
    ],
    [
        "**Validade Externa**",
        "Estação única Windows 11 sem `io_uring` (`E1`), binários nativos em vez de containers Linux (`E2`), base `scale=10` menor que a RAM (`E3`) e degraus discretos de preço em nuvem (`E4`).",
        "**Delimitada explicitamente:** conclusões restritas ao perfil OLTP residente em memória no Windows 11; projeções financeiras tratadas como custo proporcional de oportunidade, evitando generalização para cargas limitadas por disco em Linux.",
    ],
]

BOUNDARY_HEADERS = ["O que o estudo PERMITE afirmar com segurança", "O que o estudo NÃO PERMITE afirmar (generalizações inválidas)"]
BOUNDARY_ROWS = [
    [
        "Sob carga OLTP sintética residente em memória (`scale=10`, `8` clientes) no Windows 11 *out-of-the-box*, o PG18.7 consumiu em média **`+40,35 MiB` (`+8,13%`)** mais RAM (`+70,56 MiB` no pico máximo) e manteve **`+3` processos ativos** (`io_workers = 3`).",
        "Que o PostgreSQL 18 seja *\"mais lento\"* em qualquer cenário de produção: bancos maiores que a RAM em servidores Linux (`io_method = io_uring`) podem obter ganhos expressivos de leitura assíncrona não exercitados numa base de `~150 MB`.",
    ],
    [
        "O acréscimo médio de latência (`+0,0493 ms` = `49,3 µs`) é **imperceptível para usuários humanos** (`0,049%` do limiar de `100 ms`), e abaixo de `~95%` de ocupação não há perda de vazão entregue (`0 tx/h`).",
        "Que atualizar para o PostgreSQL 18 aumente o uso de CPU dos servidores (`+0,98%`, `p = 0,1087`, hipótese nula não rejeitada).",
    ],
    [
        "Containers enxutos dimensionados próximos a `650–700 MiB` correm risco real de **`OOMKill`** (`103,87%` no pico), e migrações via `pg_upgrade` exigem alinhamento prévio de `data_checksums`.",
        "Que toda empresa pagará exatamente `US$ 0,46–0,64/mês` extras por banco: planos gerenciados em nuvem são faturados em degraus discretos de capacidade.",
    ],
]

REFERENCES_LIST = [
    "AMAZON WEB SERVICES. Amazon RDS for PostgreSQL Pricing (US East — N. Virginia, On-Demand). Disponível em: https://aws.amazon.com/rds/postgresql/pricing/. Acesso em: 02 dez. 2026.",
    "BASILI, Victor R.; CALDIERA, Gianluigi; ROMBACH, H. Dieter. The Goal Question Metric Approach. In: Encyclopedia of Software Engineering. New York: John Wiley & Sons, 1994. p. 528–532.",
    "CAMPBELL, Donald T. Assessing the impact of planned social change. Evaluation and Program Planning, v. 2, n. 1, p. 67–90, 1979.",
    "DATADOG. State of Postgres Report. Disponível em: https://www.datadoghq.com/state-of-postgres/. Acesso em: 02 dez. 2026.",
    "DB-ENGINES. DB-Engines Ranking — relational DBMS popularity. Disponível em: https://db-engines.com/en/ranking. Acesso em: 25 nov. 2026.",
    "DOCKER HUB. Official Repository API — library/postgres. Disponível em: https://hub.docker.com/v2/repositories/library/postgres/. Acesso em: 25 nov. 2026 e 02 dez. 2026.",
    "GITLAB ENGINEERING. Scaling PostgreSQL at GitLab. Disponível em: https://about.gitlab.com/blog/. Acesso em: 02 dez. 2026.",
    "GOODHART, Charles A. E. Problems of Monetary Management: The U.K. Experience. In: Papers in Monetary Economics. Sydney: Reserve Bank of Australia, 1975.",
    "NIELSEN, Jakob. Response Times: The 3 Important Limits. Nielsen Norman Group, 1993 (atualizado). Disponível em: https://www.nngroup.com/articles/response-times-3-important-limits/. Acesso em: 02 dez. 2026.",
    "OPENAI ENGINEERING. Scaling PostgreSQL to power 800 million ChatGPT users. Disponível em: https://openai.com/index/scaling-postgresql/. Acesso em: 02 dez. 2026.",
    "POSTGRESQL GLOBAL DEVELOPMENT GROUP. PostgreSQL 17.12 & 18.7 Documentation, Versioning Policy and pgbench Reference. Disponível em: https://www.postgresql.org/docs/ e https://www.postgresql.org/support/versioning/. Acesso em: 25 nov. 2026.",
    "STACK OVERFLOW. 2025 & 2026 Stack Overflow Developer Survey — Most Popular Technologies (Databases). Disponível em: https://survey.stackoverflow.co/2026/technology/. Acesso em: 02 dez. 2026.",
    "STEVENS, Stanley Smith. On the Theory of Scales of Measurement. Science, v. 103, n. 2684, p. 677–680, 1946.",
    "WOHLIN, Claes et al. Experimentation in Software Engineering. Berlin, Heidelberg: Springer, 2012.",
    "ZUSE, Horst. A Framework of Software Measurement. Berlin: Walter de Gruyter, 2013.",
]


def build_docx_report(template_path: Path, out_docx: Path) -> Path:
    """Constrói o arquivo .docx final seguindo fielmente o template oficial."""
    doc = docx.Document(str(template_path)) if template_path.exists() else docx.Document()
    _clear_body_except_sectpr(doc)

    # Título e Subtítulo (fiel ao cabeçalho do Template_Relatorio_Laboratorio.docx)
    title_style = "Title" if any(s.name == "Title" for s in doc.styles) else "Heading 1"
    p_title = doc.add_paragraph(style=title_style)
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_title = p_title.add_run("Relatório de Laboratório")
    r_title.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)

    p_sub = doc.add_paragraph(style="Normal")
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_sub.paragraph_format.space_after = Pt(10)
    r_sub = p_sub.add_run(
        "Laboratório 05 — Experimento em Software Real: PostgreSQL 17.12 × PostgreSQL 18.7"
    )
    r_sub.italic = True
    r_sub.font.size = Pt(12.0)
    r_sub.font.color.rgb = RGBColor(0x1F, 0x6E, 0x63)

    _add_id_table(doc, ID_ROWS)

    # ==========================================================================
    # 1. INTRODUÇÃO
    # ==========================================================================
    _add_heading(doc, "1. Introdução", 1)
    _add_para(
        doc,
        "Sistemas Gerenciadores de Banco de Dados (SGBDs) relacionais constituem o núcleo crítico de persistência e consistência transacional da indústria de software moderna. Apesar disso, decisões corporativas de migração entre versões principais (*major versions*) costumam apoiar-se apenas em notas de lançamento ou em *benchmarks* focados em uma única métrica de velocidade, ignorando efeitos colaterais sobre consumo de memória RAM, número de processos de sistema operacional e requisitos de atualização. O lançamento do **PostgreSQL 18**, que introduziu um subsistema nativo de **I/O Assíncrono (AIO)** (`io_method`) e ativou **checksums de página de dados por padrão** (`data_checksums = on`), motiva a investigação empírica controlada de como essas escolhas arquiteturais alteram o comportamento real do banco em comparação ao **PostgreSQL 17**.",
    )
    _add_para(
        doc,
        "Este estudo parte da **Pergunta Principal de Pesquisa (RQ)** formulada de maneira intencionalmente neutra e bilateral: **\"A versão 18 do PostgreSQL apresenta diferenças de desempenho e eficiência no uso de recursos computacionais em comparação com a versão 17, sob uma carga de trabalho controlada?\"**. Para respondê-la com rigor estatístico (α = 0,05, com correção de Bonferroni α_adj = 0,0125 para quatro comparações), definiram-se *a priori* quatro Questões de Pesquisa operacionais e suas respectivas hipóteses formais e informais antes da coleta:",
    )
    _add_bullet(
        doc,
        "**RQ1 (Latência Transacional):** Há diferença na latência média por transação (em `ms`) entre o PostgreSQL 17.12 e o PostgreSQL 18.7 sob carga controlada? **Hipótese formal:** H₀,lat: μ₁₈ = μ₁₇ vs. H₁,lat: μ₁₈ ≠ μ₁₇. **Hipótese informal *a priori*:** expectativa bilateral aberta — otimizações internas poderiam reduzir o tempo de resposta, mas o cálculo padrão de checksums de página em memória poderia adicionar leve sobrecarga.",
    )
    _add_bullet(
        doc,
        "**RQ2 (Vazão / TPS):** Há diferença na vazão sustentada em transações por segundo (`tx/s`, excluindo o tempo inicial de abertura de conexões) entre o PostgreSQL 17.12 e o PostgreSQL 18.7? **Hipótese formal:** H₀,tps: μ₁₈ = μ₁₇ vs. H₁,tps: μ₁₈ ≠ μ₁₇. **Hipótese informal *a priori*:** sob número fixo de clientes simultâneos, esperava-se comportamento inversamente espelhado à latência da RQ1.",
    )
    _add_bullet(
        doc,
        "**RQ3 (Eficiência de CPU):** Há diferença no percentual médio de uso de CPU multi-core (`%`) entre as duas versões durante a execução da carga? **Hipótese formal:** H₀,cpu (distribuições iguais) vs. H₁,cpu (distribuições diferentes). **Hipótese informal *a priori*:** expectativa de variação nula ou discreta, potencialmente associada à verificação de checksums CRC e coordenação de processos auxiliares.",
    )
    _add_bullet(
        doc,
        "**RQ4 (Eficiência de Memória RAM):** Há diferença no consumo médio de memória RAM residente (`MiB`) entre as duas versões durante a carga? **Hipótese formal:** H₀,mem (distribuições iguais) vs. H₁,mem (distribuições diferentes). **Hipótese informal *a priori*:** expectativa de maior consumo de memória no PostgreSQL 18 em função das filas compartilhadas e processos *background workers* do novo subsistema de AIO.",
    )
    _add_para(
        doc,
        "Além dos requisitos essenciais do enunciado (70%), o grupo implementou **quatro frentes próprias de inovação metodológica e técnica (os 30% de contribuição autoral, detalhados na Seção 3.6)**: **(i)** auditoria programática completa dos parâmetros internos (`pg_settings`: `380` vs. `400` variáveis) aliada às métricas extras de pico de RAM (`memoria_pico_mib`) e contagem de processos (`num_processos_pg`) para explicar causalmente os achados; **(ii)** orquestrador *dual-backend* (`docker` e `native`) com delineamento contrabalanceado em **12 blocos ABBA** e sementes determinísticas pareadas; **(iii)** dupla análise de sensibilidade estatística (remoção não destrutiva de outliers IQR e testes pareados por semente); e **(iv)** modelagem parametrizada de impacto prático para empresas e usuários (`OOMKill` em containers, projeção financeira AWS RDS para frotas de `1` a `1.000` instâncias e medição longitudinal real de 7 dias na API do Docker Hub).",
    )

    # ==========================================================================
    # 2. CONTEXTO
    # ==========================================================================
    _add_heading(doc, "2. Contexto", 1)
    _add_para(
        doc,
        "No percurso acadêmico da disciplina, o **LAB05** sintetiza e aplica as competências construídas nos quatro laboratórios anteriores sobre um **software real, em operação e de alto impacto**, respeitando estritamente a regra de estudar o **software em execução** (e não a mineração de commits, issues ou pull requests do seu repositório GitHub, já explorada nos Labs 01 e 03). A tabela abaixo explicita o que foi reaproveitado da trajetória anterior do trio e o que foi desenvolvido especificamente para este experimento.",
    )
    _add_styled_table(doc, REUSE_HEADERS, REUSE_ROWS, col_widths_in=[1.0, 2.7, 2.8], font_size_pt=8.8)

    _add_heading(doc, "2.1 O Software Escolhido: Real, em Operação e de Alto Impacto", 2)
    _add_para(
        doc,
        "O objeto experimental consiste nas versões oficiais mantidas **PostgreSQL 17 (`17.12`)** — Tratamento A (linha de base) — e **PostgreSQL 18 (`18.7`)** — Tratamento B — submetidas a transações OLTP reais via `pgbench`. Embora o PostgreSQL `19.0` tenha sido lançado recentemente em `19/11/2026`, manteve-se deliberadamente a comparação `17.12 × 18.7` por representarem séries maduras, com múltiplos ciclos de correções e presença consolidada em ambientes corporativos. A tabela e a Figura 1 documentam as evidências objetivas verificadas dos três critérios exigidos pelo enunciado.",
    )
    _add_styled_table(doc, CRITERIA_HEADERS, CRITERIA_ROWS, col_widths_in=[1.15, 3.65, 1.7], font_size_pt=8.7)
    _add_figure(
        doc,
        CHARTS_DIR / "10_alcance_global_postgresql_fontes.png",
        "Figura 1 — Alcance global verificado do PostgreSQL em pesquisas de mercado e crescimento real de pulls na API oficial do Docker Hub em 7 dias.",
    )

    _add_heading(doc, "2.2 Base Teórica de Medição e as Sete Categorias da Pesquisa", 2)
    _add_para(
        doc,
        "A estruturação conceitual do estudo apoia-se em quatro referenciais fundamentais da disciplina teórica de Medição e Experimentação em Engenharia de Software: **(a) Método GQM** (Basili, Caldiera & Rombach, 1994): *Analisar* o SGBD PostgreSQL em execução (versões `17.12` e `18.7`), *com o propósito de* comparar e caracterizar, *com respeito a* desempenho transacional (latência e vazão) e eficiência no consumo de recursos (CPU e memória RAM), *do ponto de vista de* engenheiros de software, DBAs e equipes de infraestrutura, *no contexto de* execuções locais controladas sob carga `pgbench`; **(b) Entidades, Atributos e Escalas** (Stevens, 1946; Zuse, 2013): avaliação de atributos externos medidos diretamente sobre o *Produto* (latência e TPS) e sobre o *Recurso* (CPU e memória), todos situados em **escala de razão** (dotada de zero absoluto real, habilitando razões proporcionais, média, CV% e IC 95%); **(c) Armadilhas de Medição** (Goodhart, 1975; Campbell, 1979): prevenção da otimização ou julgamento míope por indicador único, interpretando desempenho junto a memória e integridade de dados (`data_checksums`), preservando 100% dos registros brutos sem edições favoráveis e reconhecendo os limites de um benchmark sintético frente à qualidade global em produção (Falácia de McNamara); e **(d) Planejamento e Validade Experimental** (Wohlin et al., 2012). A tabela a seguir consolida a classificação definitiva do estudo nas **Sete Categorias da Pesquisa**, revisada após a execução.",
    )
    _add_styled_table(doc, CATEGORIES_HEADERS, CATEGORIES_ROWS, col_widths_in=[0.4, 1.25, 1.65, 3.2], font_size_pt=8.7)

    # ==========================================================================
    # 3. METODOLOGIA
    # ==========================================================================
    _add_heading(doc, "3. Metodologia", 1)
    _add_para(
        doc,
        "Adotou-se o caminho metodológico **\"Rodar o software no ambiente do grupo\"** (`README.md`, Seção 2b), configurando um experimento controlado de **um fator com dois níveis** (`Tratamento A: PostgreSQL 17.12` × `Tratamento B: PostgreSQL 18.7`). A unidade experimental é uma execução independente de `10 s` da carga transacional padrão TPC-B-like do `pgbench` (`-s 10`, equivalente a `1.000.000` de tuplas em `pgbench_accounts` e ~`150 MB` em disco; `-c 8` clientes concorrentes; `-j 4` threads). As subseções a seguir detalham os desafios enfrentados, as decisões tomadas, o processo em sprints, as ferramentas, a tabela operacional de métricas e as inovações de 30%.",
    )

    _add_heading(doc, "3.1 Principais Desafios", 2)
    _add_bullet(
        doc,
        "**Indisponibilidade de Docker Desktop e WSL2 nas estações de execução:** embora toda a infraestrutura containerizada tenha sido construída e validada sintaticamente (`docker/docker-compose.yml`), as máquinas disponíveis para o piloto e para a coleta definitiva não possuíam virtualização WSL2/Docker ativa, exigindo projetar um backend nativo isolado que preservasse rigorosamente os mesmos parâmetros de banco e o mesmo esquema de telemetria sem recorrer a dados simulados.",
    )
    _add_bullet(
        doc,
        "**Particularidades de processos e transações no Windows:** nos testes iniciais de automação, o comando `pg_ctl start` bloqueava o `subprocess.run` em Python porque o processo `postgres.exe` herdava os *pipes* abertos de `stdout`/`stderr`, e a execução conjunta `psql -c \"VACUUM ANALYZE; CHECKPOINT;\"` falhava devido ao encapsulamento em bloco transacional implícito. Ambos exigiram correção explícita no orquestrador antes da coleta válida.",
    )
    _add_bullet(
        doc,
        "**Oscilações de I/O do sistema hospedeiro detectadas na coleta piloto:** durante o Bloco 4 do piloto (`PILOT_011` e `PILOT_012`), observou-se queda abrupta de vazão (`~3.800` para `58,17 tx/s`) acompanhada de ociosidade de CPU (`10,94%`), diagnosticada como contenção transitória de sincronização em disco (`fsync` do WAL) causada por serviços em segundo plano do Windows.",
    )
    _add_bullet(
        doc,
        "**Mudanças arquiteturais *out-of-the-box* entre PostgreSQL 17 e 18:** na versão 18, a imagem oficial Docker alterou o layout de diretório `PGDATA` (`/var/lib/postgresql/18/docker`), e o `initdb` passou a habilitar `data_checksums = on` e `io_method = worker` (`io_workers = 3`) de fábrica. O desafio metodológico foi auditar todas as configurações para não confundir evolução legítima da nova versão com erro acidental de configuração.",
    )

    _add_heading(doc, "3.2 Tomadas de Decisão", 2)
    _add_bullet(
        doc,
        "**Execução com binários oficiais portáteis EDB + compatibilidade dual-backend:** utilizaram-se os pacotes oficiais `postgresql-17.12-2-windows-x64-binaries.zip` e `postgresql-18.7-2-windows-x64-binaries.zip` em diretórios `PGDATA` separados e portas exclusivas (`55432` e `55433`), mantendo **execução estritamente sequencial** (apenas uma versão ligada por vez) e preservando o modo `--backend docker` pronto para replicação em Linux/containers.",
    )
    _add_bullet(
        doc,
        "**Delineamento em 12 blocos contrabalanceados ABBA + *warm-up* e *cooldown*:** em vez de executar 30 repetições seguidas do PG17 e depois 30 do PG18 (o que exporia a segunda versão a aquecimento térmico e deriva do SO), alternaram-se 12 blocos de 5 repetições no padrão `PG17 → PG18 → PG18 → PG17...`, igualando exatamente o índice temporal médio (**`6,5` para PG17 e `6,5` para PG18**). Cada bloco iniciou com `5 s` de *warm-up* (preservado em `raw/` com `is_warmup=True` e excluído de `processed/`), com *cooldown* de `2 s` entre rodadas e `3 s` na troca de instância.",
    )
    _add_bullet(
        doc,
        "**Paridade de `postgresql.conf` base sem descaracterizar os padrões do PG18:** fixaram-se identicamente `shared_buffers = 256MB`, `work_mem = 4MB`, `maintenance_work_mem = 64MB`, `effective_cache_size = 1GB`, `max_connections = 100`, `checkpoint_timeout = 15min`, `max_wal_size = 1GB` e `synchronous_commit = on`, mantendo-se os padrões nativos de fábrica de cada versão para refletir uma migração real e auditando-os via `pg_settings`.",
    )
    _add_bullet(
        doc,
        "**Integridade de dados e política não destrutiva de outliers:** nenhum dado desfavorável foi apagado. Outliers identificados pelo critério de Tukey ([Q₁ − 1,5 × IQR; Q₃ + 1,5 × IQR]) receberam apenas flags booleanas para análise de sensibilidade.",
    )
    _add_bullet(
        doc,
        "**Seleção estatística formal e correção de Bonferroni:** aplicou-se Shapiro-Wilk (α = 0,05) e Levene (α = 0,05) por métrica para escolher entre Teste *t* de Student e Mann-Whitney U, adotando-se Bonferroni (α_adj = 0,0125) diante da forte correlação entre métricas e reportando conjuntamente média/DP e mediana/IQR.",
    )
    _add_bullet(
        doc,
        "**Conformidade ética integral:** todos os testes ocorreram em `127.0.0.1` sobre dados sintéticos do `pgbench` e credenciais fictícias (`lab05_pg_bench`), sem qualquer tráfego contra sistemas de terceiros.",
    )

    _add_heading(doc, "3.3 Etapas e Configuração do Processo", 2)
    _add_para(
        doc,
        "O desenvolvimento foi organizado em três sprints (`LAB05S01`, `LAB05S02` e `LAB05S03`) mais a entrega final (`LAB05FINAL`), refletindo fielmente os *Assignees* e commits vinculados às Issues `#63` a `#72` no repositório oficial:",
    )
    _add_styled_table(doc, SPRINTS_HEADERS, SPRINTS_ROWS, col_widths_in=[0.95, 3.35, 1.55, 0.65], font_size_pt=8.5)
    _add_para(
        doc,
        "**Configuração do Processo (GitHub Projects v2):** a governança ágil manteve o quadro oficial do grupo (`https://github.com/JoaoFilardi/LabExperimentacao/projects`) estruturado em **5 colunas sequenciais**: `Backlog → To Do → Doing → Review → Done`. Adotou-se **política estrita de limite de WIP = 3 na coluna `Doing`** (máximo de `1` tarefa ativa simultaneamente por integrante do trio), prevenindo multitarefa excessiva, gargalos de integração entre coleta e análise e assegurando revisão cruzada na coluna `Review` antes do fechamento em `Done`. Todos os commits seguiram rastreabilidade direta por prefixo `#Issue` (`#63` a `#72`).",
    )

    _add_heading(doc, "3.4 Ferramentas", 2)
    _add_bullet(doc, "**SGBDs avaliados:** PostgreSQL `17.12` e PostgreSQL `18.7` — binários oficiais Windows x64 (EnterpriseDB / `postgresql.org`) e imagens oficiais Docker `postgres:17.12-bookworm` e `postgres:18.7-bookworm` (Docker Compose v2).")
    _add_bullet(doc, "**Geração de carga e benchmark:** `pgbench` oficial distribuído em cada versão respectiva do PostgreSQL, com controle determinístico `--random-seed = 4200 + repeticao`.")
    _add_bullet(doc, "**Orquestração, telemetria e validação:** Python `3.14.0`, `psutil 7.2.2` (monitoramento de árvore de processos a cada `1,0 s`, equivalente ao `docker stats`), `pandas >= 2.2.0` e `numpy >= 1.26.0`.")
    _add_bullet(doc, "**Análise estatística e visualização:** `scipy >= 1.13.0` (`shapiro`, `levene`, `ttest_ind`, `ttest_rel`, `mannwhitneyu`, `wilcoxon`, `spearmanr`) e `matplotlib >= 3.9.0` (paleta acessível Okabe-Ito azul `#0072B2` × laranja `#D55E00`).")
    _add_bullet(doc, "**Qualidade, reprodutibilidade e gestão:** `pytest 9.1.1` (`21` testes automatizados em `lab05/tests/`), `python-docx 1.2.0` (geração automatizada deste relatório), Git, GitHub e GitHub Projects (v2).")

    _add_heading(doc, "3.5 Tabela de Métricas", 2)
    _add_para(
        doc,
        "A tabela abaixo relaciona cada Questão de Pesquisa (incluindo as métricas complementares propostas pelo grupo) à sua definição operacional exata, unidade/escala e fonte de instrumentação:",
    )
    _add_styled_table(doc, METRICS_HEADERS, METRICS_ROWS, col_widths_in=[0.85, 1.35, 2.35, 0.85, 1.1], font_size_pt=8.4)

    _add_heading(doc, "3.6 Inovações Propostas pelo Grupo (30% da nota)", 2)
    _add_para(
        doc,
        "Para ir além da simples comparação descritiva de médias entre duas versões, o grupo implementou quatro contribuições originais integradas aos resultados e conclusões:",
    )
    _add_bullet(
        doc,
        "**Inovação 1 — Auditoria automatizada de `pg_settings` (`380 × 400` parâmetros) + métricas estruturais (`memoria_pico_mib` e `num_processos_pg`):** o coletor exportou automaticamente todos os parâmetros internos de ambas as versões em `metadata_ambiente.json` e monitorou picos de RSS e contagem de processos ativos a cada segundo. Essa inovação permitiu provar *por que* os números mudaram (`data_checksums = on`, `io_method = worker` e `+3` processos `io_workers`), com resultados apresentados nas **Seções 4.1, 4.2 (Figura 7) e 4.3**.",
    )
    _add_bullet(
        doc,
        "**Inovação 2 — Arquitetura *dual-backend* (`docker` / `native`) com agendamento contrabalanceado em 12 blocos ABBA e pareamento por semente:** combinou infraestrutura containerizada pronta (`docker-compose.yml`) e execução nativa portátil com controle rigoroso de deriva térmica (índice médio `6,5` vs. `6,5`) e paridade de acessos pseudoaleatórios (`--random-seed = 4200 + rep`), validada na **Seção 4.1**.",
    )
    _add_bullet(
        doc,
        "**Inovação 3 — Dupla análise de sensibilidade inferencial + matriz de Spearman:** além do fluxo principal com Bonferroni, o script `analise_estatistica.py` recalculou todos os testes **(a)** removendo temporariamente os outliers IQR e **(b)** explorando o pareamento exato por `random_seed` (*t* pareado e Wilcoxon pareado), demonstrando a solidez das conclusões na **Seção 4.3**.",
    )
    _add_bullet(
        doc,
        "**Inovação 4 — Modelagem quantitativa de impacto empresarial e coleta longitudinal no Docker Hub (`impacto_resultados.py`):** traduziu bytes e microssegundos em risco prático de `OOMKill` em containers (`700 MiB` vs. `1.024 MiB`), custo equivalente anual em AWS RDS (`1` a `1.000` instâncias), vazão efetiva sob regimes sub-saturados (`10%`, `30%`, `70%` vs. `100%`) e medição real de pulls em duas datas (`+170,46 milhões` em 7 dias), discutidos nas **Seções 4.2 (Figuras 8–10), 4.3 e 5**.",
    )

    # ==========================================================================
    # 4. RESULTADOS
    # ==========================================================================
    _add_heading(doc, "4. Resultados", 1)

    _add_heading(doc, "4.1 Coleta de Dados", 2)
    _add_para(
        doc,
        "A operação ocorreu em duas fases auditadas independentemente. Na **coleta piloto** (`26/11/2026`, `data/pilot/`), registraram-se `12` execuções em 4 blocos ABBA (`8` válidas — `4` por versão — e `4` warm-ups) e `95` amostras temporais (`75` validadas), que revelaram a sensibilidade a processos concorrentes de disco no Windows e calibraram o protocolo definitivo. Na **coleta definitiva** (`25/11/2026`, das `21:56:33 UTC` às `22:11:47 UTC`, duração total de `15 min 14 s` em Windows 11 `10.0.26200`, Intel 6 núcleos físicos / 8 lógicos, `7,71 GiB` RAM), foram concluídas **72 execuções de `pgbench`**: **60 repetições válidas analisadas** (`30` no PostgreSQL `17.12` e `30` no PostgreSQL `18.7`) e **12 execuções de *warm-up*** isoladas em `data/raw/benchmark_raw.csv`, somando **1.657.378 transações SQL reais processadas** (`836.780` no PG17 e `820.598` no PG18) e **459 amostras validadas de `1,0 s`** (`507` brutas).",
    )
    _add_para(
        doc,
        "O validador automatizado (`validar_dados.py` → `relatorio_validacao.json`) confirmou **`0` valores nulos**, **`0` duplicidades**, **`0` transações falhas** (`100%` `status == OK`), índice médio de bloco ABBA idêntico (**`6,5` vs. `6,5`**) e consistência cruzada máxima de `5,00%` entre TPS e `transacoes / duracao_real_s`. Pelo critério 1,5 × IQR, foram sinalizados sem exclusão: `2` outliers em Latência (`RUN_032`, `RUN_056` — PG18), `1` em TPS (`RUN_056` — PG18), `3` em CPU (`RUN_051`, `RUN_052` — PG17; `RUN_014` — PG18) e `5` em Memória (`RUN_051`, `RUN_052` — PG17; `RUN_014`, `RUN_018`, `RUN_065` — PG18). As duas tabelas a seguir sintetizam a auditoria de `pg_settings` e a estatística descritiva completa (n = 30 por versão), onde o baixo coeficiente de variação (**`2,44%` a `3,24%`**) atesta alta estabilidade experimental.",
    )
    _add_styled_table(doc, PG_SETTINGS_HEADERS, PG_SETTINGS_ROWS, col_widths_in=[1.55, 0.95, 0.95, 3.05], font_size_pt=8.4)
    _add_styled_table(doc, DESC_HEADERS, DESC_ROWS, col_widths_in=[0.42, 0.98, 0.62, 0.3, 0.62, 0.62, 0.52, 0.52, 0.95, 0.48, 0.47], font_size_pt=7.8)

    _add_heading(doc, "4.2 Visualização Gráfica", 2)
    _add_para(
        doc,
        "Em conformidade com a orientação metodológica da disciplina, cada questão de pesquisa é respondida visualmente abaixo com sua pergunta enunciada antes das respectivas figuras e acompanhada da leitura explícita das medidas centrais (média e mediana), dispersão e inferência estatística:",
    )
    _add_styled_table(doc, HYP_HEADERS, HYP_ROWS, col_widths_in=[0.42, 0.92, 0.95, 0.72, 0.82, 0.65, 1.15, 0.87], font_size_pt=7.8)

    # Bloco Visual 1: RQ1, RQ2, RQ3, RQ4 comparativo direto e diagnóstico de normalidade
    _add_para(
        doc,
        "**RQ1 (Latência), RQ2 (Vazão/TPS), RQ3 (CPU) e RQ4 (Memória RAM) — Há diferença estatisticamente significativa entre o PostgreSQL 17.12 e o PostgreSQL 18.7 nas quatro métricas primárias?** Em **Latência (RQ1)** e **TPS (RQ2)**, as distribuições foram normais e simétricas: a latência subiu de média `2,8355 ms` (mediana `2,8245 ms`) no PG17 para `2,8848 ms` (mediana `2,8715 ms`) no PG18 (`+1,74%`, +0,0493 ms, *p* = 0,0115, *d* = +0,6737 médio), enquanto o TPS recuou de média `2.820,48 tx/s` (mediana `2.830,30 tx/s`) para `2.772,61 tx/s` (mediana `2.783,93 tx/s`, `-1,70%`, −47,87 tx/s, *p* = 0,0106, *d* = −0,6823 médio). Em **CPU (RQ3)** e **Memória (RQ4)**, poucos pontos na cauda inferior geraram assimetria à esquerda (rejeitando Shapiro-Wilk e acionando Mann-Whitney U): na CPU, as medianas `488,27%` (PG17) e `496,78%` (PG18) não diferiram significativamente (*p* = 0,1087); já na Memória RSS, houve separação nítida e robusta de mediana `500,33 MiB` (média `496,58 MiB`) no PG17 para mediana **`541,64 MiB`** (média **`536,93 MiB`**) no PG18 (**`+8,13%`** na média / **`+8,26%`** na mediana, +40,35 MiB, *p* = 1,10 × 10⁻⁸, *r* = +0,8600 grande).",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "01_boxplots_strip_metricas.png",
        "Figura 2 — Boxplots pareados com pontos individuais (n = 30 por versão) respondendo diretamente às questões RQ1, RQ2, RQ3 e RQ4.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "05_diferenca_percentual.png",
        "Figura 3 — Síntese das diferenças percentuais do PostgreSQL 18.7 sobre o PostgreSQL 17.12 e status de significância após correção de Bonferroni.",
    )
    _add_para(
        doc,
        "**Verificação visual de distribuições, normalidade e magnitude absoluta (apoio diagnóstico às RQs 1–4):** os histogramas (Figura 4) e Q-Q plots (Figura 5) confirmam visualmente por que o Teste *t* foi aplicado em Latência (R² = 0,957 e 0,930) e TPS (R² = 0,964 e 0,945) e Mann-Whitney U em CPU e Memória. O gráfico de barras com eixo iniciado em zero (Figura 6) evidencia que, em escala absoluta, as variações de latência, TPS e CPU são sutis, ao passo que o salto de memória no PG18 se destaca.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "02_histogramas_metricas.png",
        "Figura 4 — Histogramas sobrepostos das quatro métricas dependentes por versão do PostgreSQL.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "03_qqplots_metricas.png",
        "Figura 5 — Gráficos Q-Q de aderência à distribuição normal justificando a escolha entre testes paramétricos e não paramétricos.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "04_barras_medias_dp.png",
        "Figura 6 — Comparação absoluta de médias ± desvio padrão com eixo vertical partindo de zero.",
    )

    # Bloco Visual 2: Evolução temporal (RQ3 + RQ4 + Inovação num_processos_pg)
    _add_para(
        doc,
        "**Questão Complementar de Série Temporal (Inovação — RQ3 e RQ4): Como o consumo de CPU e de memória RAM evolui segundo a segundo ao longo de cada execução de 10 s?** A agregação das `459` amostras temporais por mediana e intervalo interquartil Q25–Q75 (Figura 7) mostra que as trajetórias de CPU permanecem sobrepostas do segundo `1` ao `10` (~`450%` a `525%`), enquanto a memória RSS do PG18 parte ~`35–45 MiB` acima do PG17 já no segundo `1` e sustenta essa distância constante até o segundo `10`, acompanhada da mediana de **`17` processos ativos** no PG18 contra **`14`** no PG17 (`+3` processos `io_workers`).",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "06_serie_temporal_recursos.png",
        "Figura 7 — Evolução temporal (mediana e faixa interquartil Q25–Q75) de CPU e Memória RSS ao longo dos 10 s de carga.",
    )

    # Bloco Visual 3: Impacto prático (Inovação #69)
    _add_para(
        doc,
        "**Questão de Tradução de Impacto Prático (Inovação — Escopo LAB05): O que as diferenças medidas representam na prática para estabilidade de containers, custos de frotas em nuvem e percepção humana de resposta?** No pico das execuções, a memória RSS máxima saltou de `656,50 MiB` (PG17) para **`727,06 MiB`** (PG18, `+70,56 MiB`): em um container enxuto limitado a `700 MiB`, a ocupação passa de `93,79%` para **`103,87%`** (Figura 8), cruzando o limiar de encerramento abrupto por **`OOMKill`**. Escalando o acréscimo médio (`+40,35 MiB`/instância) para frotas corporativas (Tabela abaixo e Figura 9), o impacto vai de irrisório em `1` banco (`+0,04 GiB`, ~`US$ 5,56–7,68/ano`) até expressivo em `1.000` instâncias (**`+39,40 GiB`** e **`+3.000` workers**, equivalentes a **`US$ 5.555,83–7.678,86/ano`** em AWS RDS `us-east-1`). Por outro lado, a Figura 10 demonstra que `+0,0493 ms` (`49,3 µs`) é **`2.028×` menor** que o limite de instantaneidade humana de `100 ms` de Jakob Nielsen (`1 / 3.043` de um piscar de olhos de `150 ms`) e que em regimes saudáveis de `10%`, `30%` e `70%` da capacidade **nenhuma transação por hora é perdida** (`0 perda`), restringindo os `-172.326 tx/h` exclusivamente à saturação contínua de `100%`.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "07_significancia_estatistica_vs_pratica.png",
        "Figura 8 — Contraste entre variação relativa das métricas (Painel A) e risco prático de OOMKill no pico de memória em containers de 700 MiB vs. 1.024 MiB (Painel B).",
    )
    _add_styled_table(doc, FLEET_HEADERS, FLEET_ROWS, col_widths_in=[1.85, 0.7, 1.45, 0.85, 1.65], font_size_pt=8.4)
    _add_figure(
        doc,
        CHARTS_DIR / "08_impacto_memoria_escala_instancias.png",
        "Figura 9 — Memória residente adicional acumulada com IC 95% e custo equivalente anual em AWS RDS por porte de frota.",
    )
    _add_figure(
        doc,
        CHARTS_DIR / "09_impacto_vazao_latencia_cenarios.png",
        "Figura 10 — Comparação em escala logarítmica da latência frente à percepção humana (Painel A) e vazão entregue por regime operacional (Painel B).",
    )

    _add_heading(doc, "4.3 Discussão", 2)
    _add_para(
        doc,
        "Confrontando explicitamente as hipóteses formuladas na Introdução com as evidências empíricas obtidas:",
    )
    _add_bullet(
        doc,
        "**RQ1 (Latência) — H₀,lat rejeitada (hipótese bilateral confirmada com efeito médio, porém relevância prática desprezível ao usuário):** o PG18.7 adicionou em média `+0,0493 ms` (`+1,74%`, *p* = 0,0115 < 0,0125). Na análise de sensibilidade sem os 2 outliers do PG18 (`RUN_032` e `RUN_056`), a diferença recua para `+1,26%` (*p* = 0,0392, acima do corte conservador de Bonferroni, embora *p* = 0,00091 no teste *t* pareado por semente). Em termos humanos, `49,3 µs` são completamente imperceptíveis.",
    )
    _add_bullet(
        doc,
        "**RQ2 (Vazão / TPS) — H₀,tps rejeitada (comportamento inverso à RQ1 confirmado: Spearman ρ = −0,9997):** sob 8 conexões simultâneas, o aumento de `1,74%` no tempo por transação traduziu-se matematicamente em `-1,70%` no teto de TPS (`-47,87 tx/s`, *p* = 0,0106; teste *t* pareado *p* = 0,00075). Esse custo reflete diretamente a ativação nativa de `data_checksums = on` no PG18 em uma base residente em RAM onde o AIO não obtém ganho de disco.",
    )
    _add_bullet(
        doc,
        "**RQ3 (CPU) — H₀,cpu não rejeitada (ausência de diferença comprovada):** a diferença de `+4,79 pp` (`+0,98%`, *p* = 0,1087; sem outliers *p* = 0,1314; Wilcoxon pareado *p* = 0,1909) é indistinguível de oscilação amostral. Logo, não há justificativa empírica para alterar alocação de vCPUs na migração.",
    )
    _add_bullet(
        doc,
        "**RQ4 (Memória RAM) — H₀,mem fortemente rejeitada (hipótese *a priori* confirmada com tamanho de efeito grande):** o acréscimo de `+40,35 MiB` (`+8,13%`, *p* = 1,10 × 10⁻⁸, *r* = 0,8600) é o resultado mais estável de todo o experimento — ao remover os 5 outliers IQR, ambas as amostras passam na normalidade e o Teste *t* atinge *p* = 1,50 × 10⁻²⁷ (*d* = 5,7178). A causa física foi comprovada pelas inovações da Seção 3.6: `+7 MB` em `shared_memory_size` somados a `+3` processos ativos (`io_workers = 3`).",
    )
    _add_para(
        doc,
        "**Contribuição decisiva das inovações (30%) e prevenção da Lei de Goodhart:** caso o grupo tivesse avaliado apenas as métricas brutas padrão do `pgbench`, concluiria superficialmente que \"o PostgreSQL 18 ficou 1,7% mais lento e gastou 8,1% mais memória\". As quatro frentes de inovação aprofundaram radicalmente essa leitura: a auditoria de `pg_settings` revelou que o PG18 entrega **proteção ativa de integridade contra corrupção silenciosa (`data_checksums = on`)** — uma garantia crítica em produção que historicamente custa `< 2%` de vazão — e inicializa o pool de *workers* de AIO; já a modelagem de impacto demonstrou que o verdadeiro ponto de atenção operacional não está nos `49,3 µs` de latência, mas no **pico de `727,06 MiB` de RAM** em containers restritos e na exigência de compatibilizar `data_checksums` antes de rodar `pg_upgrade`. A tabela a seguir sintetiza a avaliação pós-execução dos **quatro tipos de ameaças à validade**.",
    )
    _add_styled_table(doc, THREATS_HEADERS, THREATS_ROWS, col_widths_in=[1.35, 2.15, 3.0], font_size_pt=8.4)

    # ==========================================================================
    # 5. CONCLUSÃO
    # ==========================================================================
    _add_heading(doc, "5. Conclusão", 1)
    _add_para(
        doc,
        "Respondendo às duas perguntas norteadoras do LAB05: **(1) O que o estudo mostrou?** Sob carga transacional OLTP controlada residente em memória em Windows 11 (`60` execuções válidas, `1,65 milhão` de transações SQL), a migração padrão do PostgreSQL `17.12` para o `18.7` caracteriza-se por um ***trade-off* de engenharia intencional**: um aumento consistente de **`+8,13%` na memória RAM média** (`+40,35 MiB`, mais `+3` processos `io_workers`) e uma variação discreta de **`~1,7%` em latência e teto de TPS**, sem alteração estatisticamente significativa de CPU, em troca de **integridade nativa de páginas de dados (`data_checksums = on`)** e infraestrutura pronta de I/O Assíncrono (`io_method = worker`). **(2) O que isso significa para quem usa o PostgreSQL?** Para usuários finais e APIs operando fora de saturação extrema, a diferença de desempenho transacional é imperceptível e neutra; para equipes de infraestrutura, SREs e DBAs, o impacto real concentra-se no dimensionamento de memória de containers e no protocolo de upgrade.",
    )
    _add_para(
        doc,
        "Adotando uma postura prática de consultoria de engenharia para organizações que planejam atualizar do PostgreSQL 17 para o 18, recomendam-se três ações objetivas: **(i) Revisar limites de memória em containers enxutos:** ampliar `memory.limits` em **`+64 MiB` a `+128 MiB`** por instância (especialmente em containers abaixo de `750 MiB`) e conferir tetos de processos (`pids.max`) em nós Kubernetes densos para evitar `OOMKill`; **(ii) Auditar `data_checksums` antes do `pg_upgrade`:** verificar se o cluster PG17 atual opera com `off` e planejar a ativação prévia (`pg_checksums --enable`), inicialização explícita ou migração lógica, evitando falha de incompatibilidade na janela de manutenção; e **(iii) Homologar cargas I/O-bound no próprio SO de produção:** não extrapolar o recuo de `1,7%` em memória para bancos multi-terabyte em Linux. A tabela abaixo delimita rigorosamente o que os dados sustentam e o que não pode ser generalizado.",
    )
    _add_styled_table(doc, BOUNDARY_HEADERS, BOUNDARY_ROWS, col_widths_in=[3.25, 3.25], font_size_pt=8.5)
    _add_para(
        doc,
        "**Limitações principais e trabalhos futuros:** as conclusões restringem-se a uma única máquina Windows 11 (onde o modo Linux `io_method = io_uring` não está disponível), à execução com binários portáteis nativos e a uma base `scale = 10` (`~150 MB`) integralmente acomodada em `shared_buffers = 256MB`, cenário que impõe o custo estrutural do AIO sem exercitar seu benefício em leituras pesadas de disco. Com mais tempo e infraestrutura Linux dedicada, os próximos passos prioritários seriam: **(a)** executar um experimento fatorial 2 × 2 (`versão × data_checksums`) para isolar exatamente a parcela do CRC da evolução do executor SQL; **(b)** expandir a inovação dual-backend executando `executar_coleta.py --backend docker` em servidor Linux com base maior que a RAM (`scale >= 1000`, `~15 GB`) comparando `sync`, `worker` e `io_uring`; e **(c)** incluir cargas analíticas (OLAP) e consultas vetoriais (`pgvector`).",
    )

    # ==========================================================================
    # 6. REFERÊNCIAS (Numeração corrigida para 6. e sem prompt injection oculto)
    # ==========================================================================
    _add_heading(doc, "6. Referências", 1)
    for ref in REFERENCES_LIST:
        _add_bullet(doc, ref)

    out_docx.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_docx))
    return out_docx


def _md_table(headers: list[str], rows: list[list[str]]) -> str:
    """Formata tabela GitHub Flavored Markdown limpa."""
    sep = ["---" for _ in headers]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(sep) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(r) + " |")
    return "\n".join(lines)


def build_markdown_mirror(out_md: Path) -> Path:
    """Gera o espelho integral em Markdown com links relativos portáteis."""
    md_id_rows = [[f"**{k}**", v] for k, v in ID_ROWS]
    parts: list[str] = [
        "# Relatório de Laboratório",
        "",
        "*Laboratório 05 — Experimento em Software Real: PostgreSQL 17.12 × PostgreSQL 18.7*",
        "",
        _md_table(["Campo", "Identificação"], md_id_rows),
        "",
        "---",
        "",
        "## 1. Introdução",
        "",
        "Sistemas Gerenciadores de Banco de Dados (SGBDs) relacionais constituem o núcleo crítico de persistência e consistência transacional da indústria de software moderna. Apesar disso, decisões corporativas de migração entre versões principais (*major versions*) costumam apoiar-se apenas em notas de lançamento ou em *benchmarks* focados em uma única métrica de velocidade, ignorando efeitos colaterais sobre consumo de memória RAM, número de processos de sistema operacional e requisitos de atualização. O lançamento do **PostgreSQL 18**, que introduziu um subsistema nativo de **I/O Assíncrono (AIO)** (`io_method`) e ativou **checksums de página de dados por padrão** (`data_checksums = on`), motiva a investigação empírica controlada de como essas escolhas arquiteturais alteram o comportamento real do banco em comparação ao **PostgreSQL 17**.",
        "",
        "Este estudo parte da **Pergunta Principal de Pesquisa (RQ)** formulada de maneira intencionalmente neutra e bilateral: **\"A versão 18 do PostgreSQL apresenta diferenças de desempenho e eficiência no uso de recursos computacionais em comparação com a versão 17, sob uma carga de trabalho controlada?\"**. Para respondê-la com rigor estatístico ($\\alpha = 0{,}05$, com correção de Bonferroni $\\alpha_{\\text{adj}} = 0{,}0125$ para quatro comparações), definiram-se *a priori* quatro Questões de Pesquisa operacionais e suas respectivas hipóteses formais e informais antes da coleta:",
        "",
        "- **RQ1 (Latência Transacional):** Há diferença na latência média por transação (em `ms`) entre o PostgreSQL 17.12 e o PostgreSQL 18.7 sob carga controlada? **Hipótese formal:** $H_{0,\\text{lat}}: \\mu_{18} = \\mu_{17}$ vs. $H_{1,\\text{lat}}: \\mu_{18} \\neq \\mu_{17}$. **Hipótese informal *a priori*:** expectativa bilateral aberta — otimizações internas poderiam reduzir o tempo de resposta, mas o cálculo padrão de checksums de página em memória poderia adicionar leve sobrecarga.",
        "- **RQ2 (Vazão / TPS):** Há diferença na vazão sustentada em transações por segundo (`tx/s`, excluindo o tempo inicial de abertura de conexões) entre o PostgreSQL 17.12 e o PostgreSQL 18.7? **Hipótese formal:** $H_{0,\\text{tps}}: \\mu_{18} = \\mu_{17}$ vs. $H_{1,\\text{tps}}: \\mu_{18} \\neq \\mu_{17}$. **Hipótese informal *a priori*:** sob número fixo de clientes simultâneos, esperava-se comportamento inversamente espelhado à latência da RQ1.",
        "- **RQ3 (Eficiência de CPU):** Há diferença no percentual médio de uso de CPU multi-core (`%`) entre as duas versões durante a execução da carga? **Hipótese formal:** $H_{0,\\text{cpu}}$ vs. $H_{1,\\text{cpu}}$. **Hipótese informal *a priori*:** expectativa de variação nula ou discreta associada à verificação de checksums CRC e coordenação de processos auxiliares.",
        "- **RQ4 (Eficiência de Memória RAM):** Há diferença no consumo médio de memória RAM residente (`MiB`) entre as duas versões durante a carga? **Hipótese formal:** $H_{0,\\text{mem}}$ vs. $H_{1,\\text{mem}}$. **Hipótese informal *a priori*:** expectativa de maior consumo de memória no PostgreSQL 18 em função das filas compartilhadas e processos *background workers* do novo subsistema de AIO.",
        "",
        "Além dos requisitos essenciais do enunciado (70%), o grupo implementou **quatro frentes próprias de inovação metodológica e técnica (os 30% de contribuição autoral, detalhados na Seção 3.6)**: **(i)** auditoria programática completa dos parâmetros internos (`pg_settings`: `380` vs. `400` variáveis) aliada às métricas extras de pico de RAM (`memoria_pico_mib`) e contagem de processos (`num_processos_pg`) para explicar causalmente os achados; **(ii)** orquestrador *dual-backend* (`docker` e `native`) com delineamento contrabalanceado em **12 blocos ABBA** e sementes determinísticas pareadas; **(iii)** dupla análise de sensibilidade estatística (remoção não destrutiva de outliers IQR e testes pareados por semente); e **(iv)** modelagem parametrizada de impacto prático para empresas e usuários (`OOMKill` em containers, projeção financeira AWS RDS para frotas de `1` a `1.000` instâncias e medição longitudinal real de 7 dias na API do Docker Hub).",
        "",
        "---",
        "",
        "## 2. Contexto",
        "",
        "No percurso acadêmico da disciplina, o **LAB05** sintetiza e aplica as competências construídas nos quatro laboratórios anteriores sobre um **software real, em operação e de alto impacto**, respeitando estritamente a regra de estudar o **software em execução** (e não a mineração de commits, issues ou pull requests do seu repositório GitHub, já explorada nos Labs 01 e 03). A tabela abaixo explicita o que foi reaproveitado da trajetória anterior do trio e o que foi desenvolvido especificamente para este experimento.",
        "",
        _md_table(REUSE_HEADERS, REUSE_ROWS),
        "",
        "### 2.1 O Software Escolhido: Real, em Operação e de Alto Impacto",
        "",
        "O objeto experimental consiste nas versões oficiais mantidas **PostgreSQL 17 (`17.12`)** — Tratamento A (linha de base) — e **PostgreSQL 18 (`18.7`)** — Tratamento B — submetidas a transações OLTP reais via `pgbench`. Embora o PostgreSQL `19.0` tenha sido lançado em `19/11/2026`, manteve-se deliberadamente a comparação `17.12 × 18.7` por representarem séries maduras, com múltiplos ciclos de correções e presença consolidada em ambientes corporativos.",
        "",
        _md_table(CRITERIA_HEADERS, CRITERIA_ROWS),
        "",
        "![Figura 1 — Alcance global verificado do PostgreSQL](results/graficos/10_alcance_global_postgresql_fontes.png)",
        "*Figura 1 — Alcance global verificado do PostgreSQL em pesquisas de mercado e crescimento real de pulls na API oficial do Docker Hub em 7 dias.*",
        "",
        "### 2.2 Base Teórica de Medição e as Sete Categorias da Pesquisa",
        "",
        "- **Método GQM (Basili, Caldiera & Rombach, 1994):** *Analisar* o SGBD PostgreSQL em execução (versões `17.12` e `18.7`), *com o propósito de* comparar e caracterizar, *com respeito a* desempenho transacional (latência e vazão) e eficiência no consumo de recursos (CPU e memória RAM), *do ponto de vista de* engenheiros de software, DBAs e equipes de infraestrutura, *no contexto de* execuções locais controladas sob carga `pgbench`.",
        "- **Entidades, Atributos e Escalas (Stevens, 1946; Zuse, 2013):** avaliação de atributos externos medidos diretamente sobre o *Produto* (latência e TPS) e sobre o *Recurso* (CPU e memória), todos situados em **escala de razão** (zero absoluto real, autorizando razões proporcionais, média, CV% e IC 95%).",
        "- **Armadilhas de Medição (Goodhart, 1975; Campbell, 1979):** prevenção do julgamento por métrica isolada ao integrar velocidade, recursos e integridade (`data_checksums`), preservação de 100% dos dados brutos/outliers e delimitação frente à Falácia de McNamara.",
        "",
        _md_table(CATEGORIES_HEADERS, CATEGORIES_ROWS),
        "",
        "---",
        "",
        "## 3. Metodologia",
        "",
        "Adotou-se o caminho metodológico **\"Rodar o software no ambiente do grupo\"** ([README.md](README.md), Seção 2b), configurando um experimento controlado de **um fator com dois níveis** (`Tratamento A: PostgreSQL 17.12` × `Tratamento B: PostgreSQL 18.7`). A unidade experimental é uma execução independente de `10 s` da carga transacional padrão TPC-B-like do `pgbench` (`-s 10` ≈ `150 MB`, `1.000.000` linhas em `pgbench_accounts`; `-c 8` clientes; `-j 4` threads).",
        "",
        "### 3.1 Principais Desafios",
        "",
        "- **Indisponibilidade de Docker Desktop e WSL2 nas estações de execução:** embora toda a infraestrutura containerizada tenha sido construída ([docker/docker-compose.yml](docker/docker-compose.yml)), as máquinas disponíveis na coleta não possuíam WSL2/Docker ativos, exigindo implementar um backend nativo isolado sem simular dados.",
        "- **Particularidades de processos e transações no Windows:** correção de bloqueio de herança de descritores `stdout`/`stderr` do `pg_ctl` no `subprocess.run` e separação de `VACUUM ANALYZE;` e `CHECKPOINT;` em flags `-c` distintas no `psql`.",
        "- **Oscilações de I/O detectadas na coleta piloto:** no Bloco 4 do piloto (`PILOT_011` e `PILOT_012`), houve queda abrupta de vazão (`~3.800` para `58,17 tx/s`) com CPU baixa (`10,94%`), evidenciando contenção transitória de disco no hospedeiro Windows e fundamentando o aumento para `n = 30` repetições e fechamento rigoroso de aplicações concorrentes.",
        "- **Mudanças arquiteturais *out-of-the-box* entre PG17 e PG18:** novo caminho `PGDATA` na imagem oficial do PG18 e ativação padrão de `data_checksums = on` e `io_method = worker` (`io_workers = 3`), exigindo auditoria sistemática de `pg_settings`.",
        "",
        "### 3.2 Tomadas de Decisão",
        "",
        "- **Binários oficiais portáteis EDB + compatibilidade dual-backend:** execução isolada em portas distintas (`55432` e `55433`) de forma **estritamente sequencial**, preservando suporte `--backend docker` em [src/executar_coleta.py](src/executar_coleta.py).",
        "- **12 blocos contrabalanceados ABBA + *warm-up* e *cooldown*:** índice médio de bloco idêntico (**`6,5` para PG17 e `6,5` para PG18**), `5 s` de *warm-up* por bloco (mantido em `data/raw/` e excluído de `data/processed/`) e *cooldown* de `2 s`/`3 s`.",
        "- **Paridade de `postgresql.conf` base sem descaracterizar padrões de fábrica:** `shared_buffers = 256MB`, `work_mem = 4MB`, `maintenance_work_mem = 64MB`, `effective_cache_size = 1GB`, `max_connections = 100`, `checkpoint_timeout = 15min`, `max_wal_size = 1GB` e `synchronous_commit = on`.",
        "- **Política não destrutiva de outliers e árvore formal de testes:** sinalização booleana $1{,}5 \\times \\text{IQR}$ sem exclusão, Shapiro-Wilk + Levene para escolha entre Student *t* e Mann-Whitney U, e correção de Bonferroni ($\\alpha_{\\text{adj}} = 0{,}0125$).",
        "- **Conformidade ética integral:** execução 100% local (`127.0.0.1`), dados sintéticos `pgbench` e credenciais fictícias.",
        "",
        "### 3.3 Etapas e Configuração do Processo",
        "",
        _md_table(SPRINTS_HEADERS, SPRINTS_ROWS),
        "",
        "**Configuração do Processo (GitHub Projects v2):** o quadro oficial do grupo (`https://github.com/JoaoFilardi/LabExperimentacao/projects`) operou com **5 colunas sequenciais** (`Backlog → To Do → Doing → Review → Done`), **limite de WIP = 3 na coluna `Doing`** (`1` tarefa simultânea por integrante) e rastreabilidade obrigatória de commits por `#Issue` (`#63` a `#72`).",
        "",
        "### 3.4 Ferramentas",
        "",
        "- **SGBDs e containers:** PostgreSQL `17.12` e `18.7` (binários oficiais EDB Windows x64 + imagens `postgres:17.12-bookworm` e `postgres:18.7-bookworm` em Docker Compose v2).",
        "- **Carga e telemetria:** `pgbench` oficial (`--random-seed = 4200 + repeticao`), Python `3.14.0` e `psutil 7.2.2` (`1,0 s`).",
        "- **Processamento, estatística, gráficos e testes:** `pandas`, `numpy`, `scipy`, `matplotlib` (paleta acessível `#0072B2` × `#D55E00`), `python-docx 1.2.0` e `pytest 9.1.1` (`21` testes automatizados em `lab05/tests/`).",
        "- **Processo:** Git, GitHub e GitHub Projects (v2).",
        "",
        "### 3.5 Tabela de Métricas",
        "",
        _md_table(METRICS_HEADERS, METRICS_ROWS),
        "",
        "### 3.6 Inovações Propostas pelo Grupo (30% da nota)",
        "",
        "1. **Auditoria automatizada de `pg_settings` (`380 × 400` parâmetros) + métricas estruturais (`memoria_pico_mib` e `num_processos_pg`):** provou mecanisticamente a origem dos resultados (`data_checksums = on`, `io_method = worker` e `+3` processos `io_workers`), com resultados nas Seções 4.1, 4.2 e 4.3.",
        "2. **Arquitetura *dual-backend* (`docker` / `native`) com 12 blocos ABBA e pareamento por semente:** combinou reprodutibilidade containerizada e nativa com equilíbrio temporal exato (`6,5` vs. `6,5`), validada na Seção 4.1.",
        "3. **Dupla análise de sensibilidade inferencial + matriz de Spearman:** reavaliou todas as RQs sem outliers IQR e com testes pareados por `random_seed` ([src/analise_estatistica.py](src/analise_estatistica.py)), detalhada na Seção 4.3.",
        "4. **Modelagem quantitativa de impacto empresarial e coleta longitudinal no Docker Hub ([src/impacto_resultados.py](src/impacto_resultados.py)):** dimensionou risco de `OOMKill` em containers, custos AWS RDS para frotas de `1` a `1.000` instâncias, regimes de carga e crescimento semanal real de pulls (`+170,46 milhões`), apresentados nas Seções 4.2, 4.3 e 5.",
        "",
        "---",
        "",
        "## 4. Resultados",
        "",
        "### 4.1 Coleta de Dados",
        "",
        "Após a coleta piloto validada em [data/pilot/processed/relatorio_validacao.json](data/pilot/processed/relatorio_validacao.json) (`12` rodadas, `8` válidas), a **coleta definitiva** (`25/11/2026`, `21:56:33 UTC` a `22:11:47 UTC`, `15 min 14 s`) registrou **72 execuções** ([data/raw/benchmark_raw.csv](data/raw/benchmark_raw.csv)): **60 repetições válidas** (`30` PG17.12 + `30` PG18.7 em [data/processed/benchmark_validado.csv](data/processed/benchmark_validado.csv)) e **12 warm-ups**, totalizando **1.657.378 transações SQL reais** (`0` falhas, `0` nulos, `0` duplicidades) e **459 amostras temporais validadas** (`507` brutas). Todos os outliers IQR foram mantidos sem exclusão.",
        "",
        _md_table(PG_SETTINGS_HEADERS, PG_SETTINGS_ROWS),
        "",
        _md_table(DESC_HEADERS, DESC_ROWS),
        "",
        "### 4.2 Visualização Gráfica",
        "",
        _md_table(HYP_HEADERS, HYP_ROWS),
        "",
        "**RQ1 (Latência), RQ2 (Vazão/TPS), RQ3 (CPU) e RQ4 (Memória RAM) — Há diferença estatisticamente significativa entre o PostgreSQL 17.12 e o PostgreSQL 18.7 nas quatro métricas primárias?** Latência subiu de `2,8355 ms` (mediana `2,8245 ms`) para `2,8848 ms` (mediana `2,8715 ms`, `+1,74%`, $p = 0{,}0115$); TPS passou de `2.820,48` (mediana `2.830,30`) para `2.772,61 tx/s` (mediana `2.783,93`, `-1,70%`, $p = 0{,}0106$); CPU não apresentou diferença significativa (`489,18%` vs. `493,97%`, `+0,98%`, $p = 0{,}1087$); e Memória RSS saltou de `496,58 MiB` (mediana `500,33 MiB`) para **`536,93 MiB`** (mediana **`541,64 MiB`**, **`+8,13%`**, `+40,35 MiB`, $p = 1{,}10 \\times 10^{-8}$, $r = +0{,}8600$ grande).",
        "",
        "![Figura 2 — Boxplots e pontos individuais das quatro métricas](results/graficos/01_boxplots_strip_metricas.png)",
        "*Figura 2 — Boxplots pareados com pontos individuais (n = 30 por versão) respondendo diretamente às questões RQ1, RQ2, RQ3 e RQ4.*",
        "",
        "![Figura 3 — Diferença percentual PG18 vs PG17](results/graficos/05_diferenca_percentual.png)",
        "*Figura 3 — Síntese das diferenças percentuais do PostgreSQL 18.7 sobre o PostgreSQL 17.12 após correção de Bonferroni.*",
        "",
        "![Figura 4 — Histogramas das métricas](results/graficos/02_histogramas_metricas.png)",
        "*Figura 4 — Histogramas sobrepostos das quatro métricas dependentes por versão.*",
        "",
        "![Figura 5 — Q-Q Plots de normalidade](results/graficos/03_qqplots_metricas.png)",
        "*Figura 5 — Gráficos Q-Q de aderência à distribuição normal justificando a escolha entre Student t e Mann-Whitney U.*",
        "",
        "![Figura 6 — Comparação absoluta média e DP](results/graficos/04_barras_medias_dp.png)",
        "*Figura 6 — Comparação absoluta de médias ± desvio padrão com eixo vertical partindo de zero.*",
        "",
        "**Questão Complementar de Série Temporal (Inovação — RQ3 e RQ4): Como o consumo de CPU e de memória RAM evolui segundo a segundo ao longo de cada execução de 10 s?** As curvas medianas de CPU se sobrepõem durante toda a janela, enquanto a memória RSS do PG18 permanece `~35–45 MiB` acima do PG17 do segundo `1` ao `10`, sustentando mediana de **`17` processos ativos** contra **`14`** no PG17 (`+3` `io_workers`).",
        "",
        "![Figura 7 — Série temporal de CPU e Memória](results/graficos/06_serie_temporal_recursos.png)",
        "*Figura 7 — Evolução temporal (mediana e faixa interquartil Q25–Q75) de CPU e Memória RSS ao longo dos 10 s de carga.*",
        "",
        "**Questão de Tradução de Impacto Prático (Inovação — Escopo LAB05): O que as diferenças medidas representam na prática para estabilidade de containers, custos de frotas em nuvem e percepção humana de resposta?** No pico máximo, a memória salta de `656,50 MiB` para **`727,06 MiB`**, levando um container enxuto de `700 MiB` de `93,79%` a **`103,87%`** de ocupação (risco de `OOMKill`). Em frotas de `1.000` instâncias, o acréscimo representa **`+39,40 GiB`** e **`+3.000` processos** (`US$ 5.555,83–7.678,86/ano` equivalentes em AWS RDS). Já `+0,0493 ms` (`49,3 µs`) é **`2.028×` menor** que o limite de percepção instantânea de `100 ms` (`1 / 3.043` de um piscar de olhos), e abaixo de `~95%` de ocupação (`10%`, `30%`, `70%` de carga) **zero transações são perdidas**.",
        "",
        "![Figura 8 — Significância estatística vs relevância prática e OOMKill](results/graficos/07_significancia_estatistica_vs_pratica.png)",
        "*Figura 8 — Contraste entre variação relativa das métricas e risco prático de OOMKill em containers de 700 MiB vs. 1.024 MiB.*",
        "",
        _md_table(FLEET_HEADERS, FLEET_ROWS),
        "",
        "![Figura 9 — Projeção de memória e custo equivalente em frotas](results/graficos/08_impacto_memoria_escala_instancias.png)",
        "*Figura 9 — Memória residente adicional acumulada com IC 95% e custo equivalente anual em AWS RDS por porte de frota.*",
        "",
        "![Figura 10 — Latência frente à percepção humana e vazão por regime](results/graficos/09_impacto_vazao_latencia_cenarios.png)",
        "*Figura 10 — Comparação em escala logarítmica da latência frente à percepção humana e vazão entregue por regime operacional.*",
        "",
        "### 4.3 Discussão",
        "",
        "- **RQ1 (Latência — $H_{0,\\text{lat}}$ rejeitada):** `+0,0493 ms` (`+1,74%`, $p = 0{,}0115$; sem 2 outliers `+1,26%`, $p = 0{,}0392$; pareado por semente $p = 0{,}00091$). Estatisticamente detectável pelo alto controle experimental, mas imperceptível a humanos.",
        "- **RQ2 (TPS — $H_{0,\\text{tps}}$ rejeitada):** `-47,87 tx/s` (`-1,70%`, $p = 0{,}0106$; pareado $p = 0{,}00075$), espelho matemático da RQ1 ($\\rho = -0{,}9997$) sob 8 clientes e compatível com o custo esperado (`< 2%`) da ativação padrão de `data_checksums = on`.",
        "- **RQ3 (CPU — $H_{0,\\text{cpu}}$ não rejeitada):** `+4,79 pp` (`+0,98%`, $p = 0{,}1087$; Wilcoxon pareado $p = 0{,}1909$), sem evidência de aumento real de custo de processador.",
        "- **RQ4 (Memória — $H_{0,\\text{mem}}$ rejeitada com efeito grande):** `+40,35 MiB` (`+8,13%`, $p = 1{,}10 \\times 10^{-8}$, $r = 0{,}8600$; sem outliers Student $p = 1{,}50 \\times 10^{-27}$, $d = 5{,}7178$), explicado por `+3` processos `io_workers` e `+7 MB` em `shared_memory_size`.",
        "- **Papel das inovações (30%) e Lei de Goodhart:** integrando `pg_settings`, picos de RSS e modelagem operacional, evitou-se rotular o PG18 como \"regressão\", demonstrando o *trade-off* deliberado entre memória/vazão marginal e proteção contra corrupção silenciosa de dados.",
        "",
        _md_table(THREATS_HEADERS, THREATS_ROWS),
        "",
        "---",
        "",
        "## 5. Conclusão",
        "",
        "O experimento demonstrou que, sob carga OLTP controlada residente em memória em Windows 11, atualizar de fábrica do PostgreSQL `17.12` para o `18.7` implica **`+40,35 MiB` (`+8,13%`) de memória RAM média** (`+70,56 MiB` no pico máximo e `+3` processos `io_workers`) e **`~1,7%` de variação em latência/teto de TPS**, sem mudança comprovada em CPU, entregando em contrapartida **checksums de página habilitados por padrão (`data_checksums = on`)** e subsistema nativo de AIO (`io_method = worker`).",
        "",
        "**Recomendações acionáveis para equipes técnicas:** **(1)** ampliar limites rígidos de RAM (`memory.limits`) em `+64 MiB` a `+128 MiB` ao migrar containers enxutos (< `750 MiB`) para evitar `OOMKill`; **(2)** auditar `data_checksums` nos clusters PG17 antes de executar `pg_upgrade`; e **(3)** homologar cargas maiores que a RAM diretamente em Linux (`io_method = io_uring`).",
        "",
        _md_table(BOUNDARY_HEADERS, BOUNDARY_ROWS),
        "",
        "**Trabalhos futuros:** executar desenho fatorial $2 \\times 2$ (`versão × data_checksums`), testar base `scale >= 1000` (`~15 GB`, limitada por disco) em Linux comparando `worker` vs. `io_uring` e reexecutar em containers via [docker/docker-compose.yml](docker/docker-compose.yml).",
        "",
        "---",
        "",
        "## 6. Referências",
        "",
        *[f"- {ref}" for ref in REFERENCES_LIST],
        "",
    ]

    out_md.write_text("\n".join(parts), encoding="utf-8")
    return out_md


def main() -> int:
    """Executa a geração do relatório DOCX e do espelho Markdown."""
    parser = argparse.ArgumentParser(description="Gera o Relatório Final do LAB05 (DOCX + MD).")
    parser.add_argument("--template", type=Path, default=DEFAULT_TEMPLATE_PATH)
    parser.add_argument("--out-docx", type=Path, default=DEFAULT_DOCX_OUT)
    parser.add_argument("--out-md", type=Path, default=DEFAULT_MD_OUT)
    args = parser.parse_args()

    docx_path = build_docx_report(args.template, args.out_docx)
    md_path = build_markdown_mirror(args.out_md)
    print(f"Relatório DOCX gerado com sucesso: {docx_path} ({docx_path.stat().st_size:,} bytes)")
    print(f"Espelho Markdown gerado com sucesso: {md_path} ({md_path.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
