"""Dashboard de Apresentação do LAB05 — PostgreSQL 17 × PostgreSQL 18 (Linguagem Simples).

Feito para apoiar a apresentação oral de 10 minutos com explicações curtas e diretas
sobre o que significa cada número, tabela e gráfico.

Como executar (na pasta raiz LabExperimentacao):
    python -m streamlit run lab05/app.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import pandas as pd  # noqa: E402
import plotly.graph_objects as go  # noqa: E402
from plotly.subplots import make_subplots  # noqa: E402
import streamlit as st  # noqa: E402

from lab05.src.analise_estatistica import COLOR_PG17, COLOR_PG18, RESULTS_DIR  # noqa: E402
from lab05.src.impacto_resultados import (  # noqa: E402
    AWS_RDS_M6I_USD_PER_GIB_MONTH,
    AWS_RDS_T4G_USD_PER_GIB_MONTH,
)
from lab05.src.validar_dados import PROCESSED_DIR, RAW_DIR  # noqa: E402

LINK_REPO = "https://github.com/JoaoFilardi/LabExperimentacao"
LINK_PROJECTS = "https://github.com/JoaoFilardi/LabExperimentacao/projects"

st.set_page_config(
    page_title="LAB05 — PostgreSQL 17 × 18",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data
def carregar_artefatos() -> dict[str, Any]:
    """Carrega os dados validados e os resumos JSON gerados no projeto."""
    df_bench = pd.read_csv(PROCESSED_DIR / "benchmark_validado.csv")
    df_ts = pd.read_csv(PROCESSED_DIR / "resource_timeseries_validado.csv")
    stat_json = json.loads((RESULTS_DIR / "resumo_analise_estatistica.json").read_text(encoding="utf-8"))
    imp_json = json.loads((RESULTS_DIR / "resumo_impacto_resultados.json").read_text(encoding="utf-8"))
    log_17 = (RAW_DIR / "logs_pgbench" / "RUN_002_PG17_rep01.log").read_text(encoding="utf-8")
    log_18 = (RAW_DIR / "logs_pgbench" / "RUN_008_PG18_rep01.log").read_text(encoding="utf-8")
    return {
        "bench": df_bench,
        "ts": df_ts,
        "estatistica": stat_json,
        "impacto": imp_json,
        "log_17": log_17,
        "log_18": log_18,
    }


dados = carregar_artefatos()
df_bench: pd.DataFrame = dados["bench"]
df_ts: pd.DataFrame = dados["ts"]
stat_json: dict[str, Any] = dados["estatistica"]
imp_json: dict[str, Any] = dados["impacto"]
op_imp: dict[str, Any] = imp_json["indicadores_praticos_experimento"]
pub_ind: dict[str, Any] = imp_json["fontes_publicas_verificadas"]
tests_map = {item["metrica"]: item for item in stat_json["testes_hipotese_efeito"]}
sens_map = {item["metrica"]: item for item in stat_json["analise_sensibilidade"]}

# ==============================================================================
# TOPO: RESUMO EM 1 OLHAR (OS 4 NÚMEROS PRINCIPAIS DO ESTUDO)
# ==============================================================================
st.title("LAB05 — PostgreSQL 17 × PostgreSQL 18 na Prática")
st.caption(
    f"**Grupo:** João Victor Filardi · Kayque Allan · Tiago Boaventura Amaral | "
    f"**GitHub:** [{LINK_REPO}]({LINK_REPO}) | **Quadro Kanban:** [{LINK_PROJECTS}]({LINK_PROJECTS})"
)

st.markdown(
    "**Resumo em 1 frase:** colocamos o **PostgreSQL 17** e o **PostgreSQL 18** para rodar **1,65 milhão de operações reais** "
    "no mesmo computador e descobrimos o que muda de verdade ao atualizar de versão:"
)

kpi1, kpi2, kpi3, kpi4 = st.columns(4)
with kpi1:
    st.metric(
        label="1. Memória RAM usada (PG18)",
        value="536,93 MiB",
        delta="+40,35 MiB (+8,13%)",
        delta_color="inverse",
    )
    st.caption("**O que significa:** é a maior mudança! O PG18 gasta ~40 MiB a mais o tempo todo (PG17 usou 496,58 MiB).")

with kpi2:
    st.metric(
        label="2. Tempo por operação (Latência)",
        value="2,8848 ms",
        delta="+0,0493 ms (+1,74%)",
        delta_color="inverse",
    )
    st.caption("**O que significa:** cada operação ficou só 50 milionésimos de segundo mais lenta — impossível um humano notar.")

with kpi3:
    st.metric(
        label="3. Operações por segundo (TPS)",
        value="2.772,61 tx/s",
        delta="-47,87 tx/s (-1,70%)",
        delta_color="normal",
    )
    st.caption("**O que significa:** no limite máximo, o PG18 entrega 1,7% menos operações por segundo (PG17 fez 2.820,48).")

with kpi4:
    st.metric(
        label="4. Uso de Processador (CPU)",
        value="493,97%",
        delta="+0,98% (Empate técnico)",
        delta_color="off",
    )
    st.caption("**O que significa:** estatisticamente igual ao PG17 (489,18%). Não precisa comprar mais CPU.")

st.divider()

# ==============================================================================
# ABAS SIMPLES SEGUINDO A ORDEM DA FALA NA APRESENTAÇÃO
# ==============================================================================
tab_ctx, tab_exec, tab_stats, tab_imp, tab_conc = st.tabs(
    [
        "1. O Software e Como Fizemos",
        "2. O Teste e o Motivo da Mudança",
        "3. Gráficos e Estatística",
        "4. Impacto no Mundo Real (Simulador)",
        "5. Cuidados e Conclusão",
    ]
)

# ------------------------------------------------------------------------------
# ABA 1: O SOFTWARE, A PERGUNTA E A CLASSIFICAÇÃO DA PESQUISA
# ------------------------------------------------------------------------------
with tab_ctx:
    col_esq, col_dir = st.columns([1.1, 1.0])

    with col_esq:
        st.subheader("Nossa Pergunta de Pesquisa")
        st.info(
            "**\"Atualizar do PostgreSQL 17 para o PostgreSQL 18 muda a velocidade ou o gasto "
            "de memória e CPU do banco de dados sob uma carga controlada?\"**"
        )
        st.caption(
            "💡 **Por que perguntamos assim?** Fizemos uma pergunta neutra (sem torcer para o PG18 ser melhor). "
            "Olhamos velocidade **e** gasto de recursos juntos para não cair na **Lei de Goodhart** "
            "(quando você olha só um número e ignora os efeitos colaterais)."
        )

        st.markdown(
            "**Como garantimos um teste justo?**\n"
            "- **Mesmo trabalho:** usamos o `pgbench` (ferramenta oficial do próprio Postgres) simulando transferências bancárias em uma tabela de **1 milhão de contas**.\n"
            "- **Um de cada vez:** nunca ligamos os dois bancos juntos para um não roubar memória ou CPU do outro.\n"
            "- **Ordem alternada (ABBA):** em vez de rodar tudo do 17 e depois tudo do 18, alternamos blocos (`17 → 18 → 18 → 17...`). Assim, se o notebook esquentar, afeta os dois por igual!"
        )

    with col_dir:
        st.subheader("Por que escolhemos o PostgreSQL?")
        st.caption("O laboratório pedia um software **real**, **em operação hoje** e de **alto impacto** (sem minerar GitHub):")
        c1, c2, c3 = st.columns(3)
        c1.metric("Stack Overflow 2026", "57,9% (#1)", "Banco mais usado pelos devs")
        c2.metric("Empresas em Produção", "60,0%", "Usam Postgres (Datadog)")
        c3.metric("Downloads Docker", "12,90 bi", "+24,3 milhões por dia!")

        fig_adopt = go.Figure()
        fig_adopt.add_trace(
            go.Bar(
                y=[
                    "PostgreSQL (#1 mais usado)",
                    "SQLite (#2 mais usado)",
                    "MySQL (#3 mais usado)",
                    "Empresas c/ PG em produção",
                ],
                x=[
                    pub_ind["stackoverflow_survey_2026_pct"],
                    pub_ind["stackoverflow_2026_sqlite_pct"],
                    pub_ind["stackoverflow_2026_mysql_pct"],
                    pub_ind["datadog_orgs_with_postgres_prod_pct"],
                ],
                orientation="h",
                marker_color=[COLOR_PG17, "#999999", "#BBBBBB", COLOR_PG18],
                text=[
                    f"{pub_ind['stackoverflow_survey_2026_pct']}%",
                    f"{pub_ind['stackoverflow_2026_sqlite_pct']}%",
                    f"{pub_ind['stackoverflow_2026_mysql_pct']}%",
                    f"{pub_ind['datadog_orgs_with_postgres_prod_pct']}%",
                ],
                textposition="outside",
            )
        )
        fig_adopt.update_layout(
            height=220,
            margin=dict(l=10, r=45, t=5, b=10),
            xaxis=dict(title="% (cada barra vai de 0 a 100% — múltipla escolha)", range=[0, 72]),
            yaxis=dict(autorange="reversed"),
        )
        st.plotly_chart(fig_adopt, use_container_width=True)

    st.divider()
    st.subheader("As 7 Categorias da Pesquisa (Resumo Simples)")
    st.caption("Classificação exigida pela disciplina teórica explicando que tipo de estudo nós fizemos:")
    df_cat = pd.DataFrame(
        [
            ("1. Natureza", "Aplicada", "Resolve uma dúvida prática real de quem usa o banco em empresas."),
            ("2. Objetivos", "Explicativa", "Não só mostra os números, mas explica o motivo da diferença."),
            ("3. Abordagem", "Quantitativa", "Tudo medido em números reais (ms, operações/s, % e MiB)."),
            ("4. Procedimentos", "Experimento controlado", "Mudamos só a versão do banco e mantivemos o resto igual."),
            ("5. Tempo", "Transversal", "Medição feita em uma bateria contínua de ~15 minutos."),
            ("6. Controle", "Alto controle", "Variação entre rodadas ficou abaixo de 3,24% (muito estável)."),
            ("7. Evidência", "Forte aqui · Limitada fora", "Certeza alta no nosso teste, mas não vale para todo servidor."),
        ],
        columns=["Categoria", "Nossa Classificação", "O que isso quer dizer na prática"],
    )
    st.dataframe(df_cat, hide_index=True, use_container_width=True)

# ------------------------------------------------------------------------------
# ABA 2: EXECUÇÃO E DESCOBERTA TÉCNICA (POR QUE O PG18 MUDOU?)
# ------------------------------------------------------------------------------
with tab_exec:
    st.markdown(
        "**O que aconteceu na coleta?** Rodamos **60 testes válidos** (30 no PG17.12 e 30 no PG18.7) mais "
        "**12 testes de aquecimento** (descartados para não pegar o banco 'frio'). Deu **zero erros**."
    )

    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Transações SQL Reais", "1.657.378", "Zero falhas")
    e2.metric("Testes Válidos", "60 rodadas", "30 PG17 + 30 PG18")
    e3.metric("Ordem no Tempo", "6,5 vs 6,5", "Equilíbrio perfeito ABBA")
    e4.metric("Processos Abertos", "14 → 17", "PG18 abre +3 processos")

    col_motivo, col_tempo = st.columns([1.0, 1.2])

    with col_motivo:
        st.subheader("Por que o PG18 gastou mais memória e ficou 1,7% diferente?")
        st.caption(
            "Nosso script comparou todas as **400 configurações internas** dos dois bancos e descobriu "
            "**duas novidades que já vêm ligadas de fábrica no PostgreSQL 18**:"
        )
        df_pg = pd.DataFrame(
            [
                (
                    "data_checksums",
                    "Desligado (off)",
                    "Ligado (on)",
                    "É um 'cinto de segurança' que confere se o disco corrompeu dados. Protege o banco, mas custa ~1% a 2% de velocidade.",
                ),
                (
                    "io_method / io_workers",
                    "Não existia",
                    "worker (3 processos)",
                    "Novo sistema de leitura assíncrona. O PG18 deixa 3 processos ajudantes extras abertos o tempo todo (+40 MiB de RAM).",
                ),
                (
                    "shared_memory_size",
                    "279 MB",
                    "286 MB",
                    "O PG18 reserva +7 MB na largada para organizar as filas desses novos ajudantes.",
                ),
            ],
            columns=["Configuração", "No PG 17", "No PG 18", "Explicação simples"],
        )
        st.dataframe(df_pg, hide_index=True, use_container_width=True)

    with col_tempo:
        st.subheader("Gráfico segundo a segundo (durante os 10s de teste)")
        st.caption(
            "**Como ler:** na esquerda, as linhas de CPU ficam coladas (empate). Na direita, a linha laranja (PG18) "
            "já nasce ~40 MiB acima da azul (PG17) desde o 1º segundo por causa dos 3 processos extras!"
        )
        ts_work = df_ts.copy()
        ts_work["seg_bin"] = ts_work["segundo_relativo"].round().clip(1, 10).astype(int)
        agg_ts = (
            ts_work.groupby(["versao", "seg_bin"], as_index=False)
            .agg(cpu_med=("cpu_pct", "median"), mem_med=("memoria_mib", "median"))
        )

        fig_ts = make_subplots(
            rows=1,
            cols=2,
            subplot_titles=("Uso de CPU (%) — Empate", "Memória RAM (MiB) — PG18 acima"),
        )
        for ver, cor, nome in (("PG17", COLOR_PG17, "PG 17.12"), ("PG18", COLOR_PG18, "PG 18.7")):
            sub = agg_ts[agg_ts["versao"] == ver]
            fig_ts.add_trace(
                go.Scatter(x=sub["seg_bin"], y=sub["cpu_med"], mode="lines+markers", name=nome, line=dict(color=cor, width=3)),
                row=1,
                col=1,
            )
            fig_ts.add_trace(
                go.Scatter(x=sub["seg_bin"], y=sub["mem_med"], mode="lines+markers", name=nome, showlegend=False, line=dict(color=cor, width=3)),
                row=1,
                col=2,
            )
        fig_ts.update_yaxes(range=[0, 600], title_text="% CPU", row=1, col=1)
        fig_ts.update_yaxes(range=[0, 680], title_text="Memória (MiB)", row=1, col=2)
        fig_ts.update_xaxes(title_text="Segundos do teste", dtick=2)
        fig_ts.update_layout(height=320, margin=dict(l=10, r=10, t=35, b=10), legend=dict(orientation="h", y=1.18, x=0.25))
        st.plotly_chart(fig_ts, use_container_width=True)

    with st.expander("🔍 Clique aqui na apresentação se quiser mostrar o arquivo de log bruto real do pgbench"):
        st.caption("Comparação de duas rodadas reais que usaram exatamente o mesmo sorteio de contas (`random-seed = 4201`):")
        lcol1, lcol2 = st.columns(2)
        lcol1.code(dados["log_17"], language="text")
        lcol2.code(dados["log_18"], language="text")

# ------------------------------------------------------------------------------
# ABA 3: GRÁFICOS E ESTATÍSTICA EXPLICADOS DE FORMA SIMPLES
# ------------------------------------------------------------------------------
with tab_stats:
    st.markdown(
        "**Para que serve a estatística aqui?** Para provar se a diferença entre o PG17 e o PG18 foi **real** "
        "ou se foi só **sorte/acaso** do computador na hora do teste."
    )

    ctrl1, ctrl2 = st.columns([1.4, 1.0])
    with ctrl1:
        metrica_sel = st.radio(
            "Escolha qual resultado você quer ver no gráfico:",
            options=["memoria_media_mib", "tps", "latencia_media_ms", "cpu_media_pct"],
            format_func=lambda k: {
                "memoria_media_mib": "Memória RAM (+8,13% no PG18)",
                "tps": "Operações/s - TPS (-1,70% no PG18)",
                "latencia_media_ms": "Tempo/operação (+1,74% no PG18)",
                "cpu_media_pct": "Uso de CPU (Empate)",
            }[k],
            horizontal=True,
        )
    with ctrl2:
        sem_outliers = st.toggle(
            "Testar sem pontos fora da curva (Outliers)",
            value=False,
            help="Nós NÃO apagamos nenhum dado do trabalho. Esse botão serve só para mostrar ao vivo que, mesmo tirando rodadas atípicas, a conclusão principal continua a mesma!",
        )

    outlier_col_map = {
        "memoria_media_mib": "outlier_memoria",
        "tps": "outlier_tps",
        "latencia_media_ms": "outlier_latencia",
        "cpu_media_pct": "outlier_cpu",
    }
    df_plot = df_bench[~df_bench[outlier_col_map[metrica_sel]]].copy() if sem_outliers else df_bench.copy()

    col_box, col_tbl = st.columns([1.05, 1.25])
    with col_box:
        t_info = tests_map[metrica_sel]
        s_info = sens_map[metrica_sel]
        fig_box = go.Figure()
        for ver, cor, label in (("PG17", COLOR_PG17, "PostgreSQL 17.12"), ("PG18", COLOR_PG18, "PostgreSQL 18.7")):
            sub = df_plot[df_plot["versao"] == ver]
            fig_box.add_trace(
                go.Box(
                    y=sub[metrica_sel],
                    name=label,
                    marker_color=cor,
                    boxpoints="all",
                    jitter=0.35,
                    pointpos=-1.5,
                    boxmean=True,
                )
            )
        modo_txt = "Sem pontos atípicos" if sem_outliers else "Todas as 30 rodadas de cada versão"
        fig_box.update_layout(
            title=f"{t_info['metrica_label']} ({t_info['unidade']}) — {modo_txt}",
            height=350,
            margin=dict(l=10, r=10, t=40, b=10),
            showlegend=False,
            yaxis_title=f"{t_info['metrica_label']} ({t_info['unidade']})",
        )
        st.plotly_chart(fig_box, use_container_width=True)
        st.caption(
            "**Como ler este gráfico:** cada bolinha é 1 bateria de teste real. A caixa mostra onde ficou a maioria dos resultados. "
            "Repare como na **Memória RAM** a caixa laranja inteira fica bem acima da azul!"
        )
        if sem_outliers:
            st.info(
                f"Tirando `{s_info['outliers_removidos_n']}` pontos fora da curva, a diferença fica em "
                f"`{s_info['diff_media_pct_sem_outliers']:+.2f}%` (`p = {s_info['p_valor_sem_outliers']:.2e}`)."
            )

    with col_tbl:
        st.subheader("Tabela Resumo dos Testes Estatísticos")
        st.caption(
            "**Regra que usamos (aprendida no Lab04):** primeiro checamos se os dados seguiam curva normal (*Shapiro-Wilk*). "
            "Quando sim → usamos **Teste t**; quando não → usamos **Mann-Whitney**. Como testamos 4 métricas juntas, aplicamos "
            "**Bonferroni** (só vale diferença real se `p < 0,0125`)."
        )
        df_hyp_view = pd.DataFrame(
            [
                ("Memória RAM", "496,58 MiB", "536,93 MiB", "+8,13%", "Mann-Whitney", "Sim (Real!)", "GRANDE (0,86)"),
                ("Operações/s (TPS)", "2.820,48", "2.772,61", "-1,70%", "Teste t", "Sim (Real)", "Médio (-0,68)"),
                ("Tempo (Latência)", "2,8355 ms", "2,8848 ms", "+1,74%", "Teste t", "Sim (Real)", "Médio (+0,67)"),
                ("Uso de CPU", "489,18%", "493,97%", "+0,98%", "Mann-Whitney", "Não (Empate)", "Pequeno (0,24)"),
            ],
            columns=["O que medimos", "PG 17", "PG 18", "Mudança", "Teste usado", "Diferença real?", "Tamanho da diferença"],
        )
        st.dataframe(df_hyp_view, hide_index=True, use_container_width=True)

        st.success(
            "💡 **Moral da história estatística:** ter 'diferença estatística' não significa que atrapalha na vida real! "
            "O tempo mudou só **0,05 milissegundo** (ninguém sente), enquanto a **memória subiu +40 MiB** com efeito GRANDE."
        )

# ------------------------------------------------------------------------------
# ABA 4: IMPACTO NO MUNDO REAL + SIMULADOR AO VIVO
# ------------------------------------------------------------------------------
with tab_imp:
    st.subheader("Simulador: O que acontece na empresa se atualizar para o PG18?")
    st.caption("Mexa nas barrinhas abaixo durante a apresentação para mostrar quando a diferença importa e quando não importa:")

    s_col1, s_col2, s_col3 = st.columns(3)
    with s_col1:
        limite_container_mib = st.slider(
            "1. Limite de Memória do Container (MiB)",
            min_value=512,
            max_value=2048,
            value=700,
            step=32,
            help="Muitas empresas colocam um teto de memória no Docker/Kubernetes. Se passar de 100%, o sistema mata o banco!",
        )
    with s_col2:
        n_instancias = st.select_slider(
            "2. Quantos bancos a empresa tem?",
            options=[1, 10, 50, 100, 250, 500, 1000],
            value=250,
            help="1 banco = sistema pequeno; 250 a 1.000 bancos = fintechs, microsserviços ou empresas SaaS.",
        )
    with s_col3:
        regime_carga_pct = st.select_slider(
            "3. Quão cheio o banco trabalha no dia a dia?",
            options=[10, 30, 50, 70, 85, 95, 100],
            value=70,
            help="Bancos saudáveis trabalham até ~70% da capacidade. 100% significa banco estrangulado no limite máximo.",
        )

    pico_17 = float(op_imp["memoria"]["pico_max_pg17_mib"])
    pico_18 = float(op_imp["memoria"]["pico_max_pg18_mib"])
    uso_17_pct = (pico_17 / limite_container_mib) * 100.0
    uso_18_pct = (pico_18 / limite_container_mib) * 100.0

    ram_extra_gib = (n_instancias * float(op_imp["memoria"]["delta_media_mib"])) / 1024.0
    workers_extras = n_instancias * int(op_imp["memoria"]["delta_processos_mediana"])
    custo_ano_t4g = ram_extra_gib * AWS_RDS_T4G_USD_PER_GIB_MONTH * 12.0
    custo_ano_m6i = ram_extra_gib * AWS_RDS_M6I_USD_PER_GIB_MONTH * 12.0

    cap_17 = float(op_imp["tps"]["media_pg17"])
    cap_18 = float(op_imp["tps"]["media_pg18"])
    demanda_tps = cap_17 * (regime_carga_pct / 100.0)
    perda_tx_h = (min(demanda_tps, cap_18) - min(demanda_tps, cap_17)) * 3600.0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric(
        f"Pico no Container de {limite_container_mib} MiB",
        f"{uso_18_pct:.1f}% no PG18",
        f"Era {uso_17_pct:.1f}% no PG17",
        delta_color="inverse",
    )
    m2.metric(
        f"Memória Extra ({n_instancias} bancos)",
        f"+{ram_extra_gib:.2f} GiB",
        f"+{workers_extras} processos extras",
        delta_color="inverse",
    )
    m3.metric(
        "Valor dessa RAM na Nuvem/ano",
        f"US$ {custo_ano_t4g:,.0f} a {custo_ano_m6i:,.0f}",
        "Referência AWS RDS (EUA)",
        delta_color="off",
    )
    m4.metric(
        f"Operações perdidas a {regime_carga_pct}% carga",
        "ZERO perdas!" if perda_tx_h == 0 else f"{perda_tx_h:,.0f} / hora",
        "Atende 100% dos clientes" if perda_tx_h == 0 else "Só perde no limite 100%",
        delta_color="normal" if perda_tx_h == 0 else "inverse",
    )

    if uso_18_pct >= 100.0:
        st.error(
            f"🚨 **PERIGO DE QUEDA (`OOMKill`):** Em um container travado em `{limite_container_mib} MiB`, o PG17 passava raspando (`{pico_17:.0f} MiB`), "
            f"mas o pico do PG18 chega a **`{pico_18:.0f} MiB` ({uso_18_pct:.1f}%)** e o container **cai sozinho**! É preciso subir o limite em +64 a +128 MiB."
        )
    elif uso_18_pct >= 85.0:
        st.warning(f"⚠️ **Atenção ({uso_18_pct:.1f}%):** O banco não cai, mas sobra pouca folga de memória no container.")
    else:
        st.success(f"✅ **Tranquilo ({uso_18_pct:.1f}%):** Com `{limite_container_mib} MiB`, o container aguenta o PG18 com bastante folga.")

    fig_oom = go.Figure()
    fig_oom.add_trace(
        go.Bar(
            x=["PG 17 (Pico: 656,5 MiB)", "PG 18 (Pico: 727,1 MiB)"],
            y=[uso_17_pct, uso_18_pct],
            marker_color=[COLOR_PG17, COLOR_PG18],
            text=[f"{uso_17_pct:.1f}%", f"{uso_18_pct:.1f}%"],
            textposition="outside",
            width=0.35,
        )
    )
    fig_oom.add_hline(y=100.0, line_dash="dash", line_color="#882255", annotation_text="100% = Container cai (OOMKill)")
    fig_oom.update_layout(
        title=f"Uso de Memória no Pico (Container de {limite_container_mib} MiB)",
        yaxis=dict(title="% do limite usado", range=[0, max(125.0, uso_18_pct * 1.18)]),
        height=310,
        margin=dict(l=10, r=10, t=40, b=10),
    )
    st.plotly_chart(fig_oom, use_container_width=True)
    st.caption("**O que mostra:** por que containers pequenos ajustados no limite para o PG17 precisam de mais RAM antes de atualizar.")

# ------------------------------------------------------------------------------
# ABA 5: AMEAÇAS À VALIDADE, LIMITES E CONCLUSÃO FINAL
# ------------------------------------------------------------------------------
with tab_conc:
    st.subheader("Os 4 Cuidados Científicos (Ameaças à Validade)")
    st.caption("Toda pesquisa tem riscos de dar errado ou ser mal interpretada. Veja como cuidamos dos 4 tipos:")

    v1, v2, v3, v4 = st.columns(4)
    v1.info(
        "**1. Conclusão (Estatística)**\n\n"
        "*Risco:* usar o teste errado ou poucas rodadas.\n\n"
        "*Como resolvemos:* 30 rodadas por versão, checagem de normalidade e regra rígida de Bonferroni."
    )
    v2.info(
        "**2. Interna (Justiça do teste)**\n\n"
        "*Risco:* programas do Windows ou calor atrapalharem só um banco.\n\n"
        "*Como resolvemos:* aquecimento de 5s descartado, 1 banco por vez e ordem alternada ABBA."
    )
    v3.warning(
        "**3. Construto (O que medimos)**\n\n"
        "*Risco:* medir só velocidade e esquecer o resto.\n\n"
        "*Como cuidamos:* medimos 4 métricas juntas, mas lembrando que o `pgbench` simula só operações curtas."
    )
    v4.warning(
        "**4. Externa (Generalização)**\n\n"
        "*Risco:* achar que todo servidor do mundo terá o mesmo número.\n\n"
        "*Limite real:* testamos em Windows 11 e com banco pequeno (~150 MB) que cabia inteiro na memória RAM."
    )

    col_sim, col_nao = st.columns(2)
    with col_sim:
        st.subheader("✅ O que PODEMOS afirmar com certeza")
        st.success(
            "- Na configuração padrão de fábrica em Windows 11, o **PostgreSQL 18 usa +40,35 MiB (+8,13%) de memória RAM** e mantém **+3 processos abertos**.\n"
            "- O PG18 vem mais seguro de fábrica (`data_checksums = on`), custando apenas **~1,7% de teto de velocidade**, o que **não afeta usuários reais**.\n"
            "- Containers pequenos (~700 MiB) podem cair por falta de memória (`OOMKill`) se não tiverem o limite ajustado antes da atualização."
        )
    with col_nao:
        st.subheader("🚫 O que NÃO PODEMOS afirmar")
        st.error(
            "- **Não podemos dizer que o PG18 é mais lento em qualquer empresa!** Como nosso banco de teste cabia na RAM (~150 MB), o novo sistema de leitura rápida de disco do PG18 nem precisou trabalhar. Em bancos gigantes no Linux (`io_uring`), o PG18 pode ser bem mais rápido!\n"
            "- **Não podemos dizer que gasta mais CPU** (deu empate estatístico, `p = 0,1087`).\n"
            "- **Não podemos dizer que a conta da nuvem sobe automaticamente** para quem tem 1 servidor com RAM sobrando."
        )

    st.subheader("Resumo Final: 3 Dicas Práticas para Quem Vai Migrar do PG17 para o PG18")
    d1, d2, d3 = st.columns(3)
    d1.markdown("**1. Suba um pouco a RAM dos containers**\nColoque **+64 MiB a +128 MiB** de folga nos containers pequenos para não tomar `OOMKill` nos picos.")
    d2.markdown("**2. Cuidado ao rodar o `pg_upgrade`**\nO PG17 vinha com checksums desligados e o PG18 vem ligado; alinhe isso antes para a migração não travar.")
    d3.markdown("**3. Teste em Linux se o banco for gigante**\nSe o banco da empresa for maior que a memória RAM, teste no Linux com `io_uring` para aproveitar o ganho do PG18.")
