"""Avaliação de impacto prático, cenários de escala e visualizações do LAB05 (Issue #69).

Consome os artefatos validados e os resultados estatísticos gerados nas Sprints 2 e 3:
- ``lab05/data/processed/benchmark_validado.csv``
- ``lab05/data/processed/resource_timeseries_validado.csv``
- ``lab05/results/resumo_analise_estatistica.json``

Gera artefatos reproduzíveis em ``lab05/results/``:
- ``estimativas_impacto_cenarios.csv``: projeções parametrizadas de memória, processos,
  custo equivalente de RAM em nuvem e vazão sob diferentes regimes de carga;
- ``resumo_impacto_resultados.json``: síntese estruturada de relevância prática,
  indicadores públicos verificados e comparações de referência;
- Quatro visualizações de impacto em ``lab05/results/graficos/``:
  - ``07_significancia_estatistica_vs_pratica.png``
  - ``08_impacto_memoria_escala_instancias.png``
  - ``09_impacto_vazao_latencia_cenarios.png``
  - ``10_alcance_global_postgresql_fontes.png``
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from lab05.src.analise_estatistica import (  # noqa: E402
    COLOR_PG17,
    COLOR_PG18,
    RESULTS_DIR,
    verify_validated_inputs,
)
from lab05.src.validar_dados import PROCESSED_DIR  # noqa: E402

# Constantes de referência públicas e verificadas para contextualização de impacto
# Fontes documentadas em relatorio_impacto_resultados.md (acesso em 02/12/2026)
NIELSEN_INSTANT_LIMIT_MS = 100.0  # Jakob Nielsen (NN/g): limite de percepção instantânea (0,1 s)
HUMAN_BLINK_MS = 150.0  # Duração típica mínima de um piscar de olhos humano (150 ms)
TYPICAL_REST_API_SLA_MS = 50.0  # Tempo típico de resposta backend de API REST interna (50 ms)

# Preços públicos On-Demand AWS RDS for PostgreSQL (us-east-1, 730 h/mês, sem storage):
# - Família ARM burstable (db.t4g.micro a db.t4g.large): ~US$ 11,75 / GiB / mês
# - Família Intel produção (db.m6i.large a db.m6i.4xlarge): ~US$ 16,24 / GiB / mês
AWS_RDS_T4G_USD_PER_GIB_MONTH = 11.75
AWS_RDS_M6I_USD_PER_GIB_MONTH = 16.24

# Indicadores públicos verificados de adoção do PostgreSQL
PUBLIC_ADOPTION_INDICATORS: dict[str, Any] = {
    "stackoverflow_survey_2025_pct": 55.6,
    "stackoverflow_survey_2026_pct": 57.9,
    "stackoverflow_2026_sqlite_pct": 42.1,
    "stackoverflow_2026_mysql_pct": 35.1,
    "datadog_orgs_with_postgres_prod_pct": 60.0,
    "datadog_cloud_managed_pct": 65.0,
    "datadog_self_hosted_pct": 44.6,
    "db_engines_score_nov_2026": 689.69,
    "db_engines_rank": 4,
    "docker_hub_pulls_2026_11_25": 12_728_966_579,
    "docker_hub_pulls_2026_12_02": 12_899_426_545,
    "docker_hub_pulls_7d_delta": 170_459_966,
    "docker_hub_pulls_per_day_avg": round(170_459_966 / 7.0, 2),
    "docker_hub_stars_2026_12_02": 15_066,
}

FLEET_SCENARIOS: list[tuple[int, str]] = [
    (1, "1 instância (aplicação única / monolito pequeno)"),
    (10, "10 instâncias (pequena empresa / dev + prod)"),
    (50, "50 instâncias (médio porte / microsserviços)"),
    (250, "250 instâncias (fintech / SaaS multi-serviço)"),
    (1000, "1.000 instâncias (grande plataforma / DBaaS)"),
]


def load_analysis_summary(results_dir: Path = RESULTS_DIR) -> dict[str, Any]:
    """Carrega o resumo JSON da análise estatística da Issue #68."""
    summary_path = results_dir / "resumo_analise_estatistica.json"
    if not summary_path.exists():
        raise FileNotFoundError(f"Resumo estatístico não encontrado: {summary_path}")
    return json.loads(summary_path.read_text(encoding="utf-8"))


def compute_operational_metrics(
    df_bench: pd.DataFrame,
    df_ts: pd.DataFrame,
    stat_summary: dict[str, Any],
) -> dict[str, Any]:
    """Extrai indicadores práticos combinando testes de hipótese, picos e processos."""
    tests_by_col = {item["metrica"]: item for item in stat_summary["testes_hipotese_efeito"]}

    lat = tests_by_col["latencia_media_ms"]
    tps = tests_by_col["tps"]
    cpu = tests_by_col["cpu_media_pct"]
    mem = tests_by_col["memoria_media_mib"]

    # Métricas de pico de memória e processos (relevância operacional para containers)
    mem_peak_17 = df_bench.loc[df_bench["versao"] == "PG17", "memoria_pico_mib"].to_numpy(dtype=float)
    mem_peak_18 = df_bench.loc[df_bench["versao"] == "PG18", "memoria_pico_mib"].to_numpy(dtype=float)

    proc_17 = df_ts.loc[df_ts["versao"] == "PG17", "num_processos_pg"].to_numpy(dtype=float)
    proc_18 = df_ts.loc[df_ts["versao"] == "PG18", "num_processos_pg"].to_numpy(dtype=float)

    delta_lat_ms = float(lat["diff_media_pg18_minus_pg17"])
    delta_lat_us = delta_lat_ms * 1000.0
    seq_queries_for_100ms = NIELSEN_INSTANT_LIMIT_MS / delta_lat_ms if delta_lat_ms > 0 else float("inf")

    delta_tps_mean = float(tps["diff_media_pg18_minus_pg17"])
    delta_tps_ci_low = float(tps["ic95_diff_media_inf"])
    delta_tps_ci_high = float(tps["ic95_diff_media_sup"])

    delta_mem_mib = float(mem["diff_media_pg18_minus_pg17"])
    delta_mem_ci_low_mib = float(mem["ic95_diff_media_inf"])
    delta_mem_ci_high_mib = float(mem["ic95_diff_media_sup"])

    peak_mean_17 = float(np.mean(mem_peak_17))
    peak_mean_18 = float(np.mean(mem_peak_18))
    peak_max_17 = float(np.max(mem_peak_17))
    peak_max_18 = float(np.max(mem_peak_18))

    return {
        "latencia": {
            "media_pg17_ms": float(lat["media_pg17"]),
            "media_pg18_ms": float(lat["media_pg18"]),
            "delta_ms": round(delta_lat_ms, 4),
            "delta_us": round(delta_lat_us, 2),
            "delta_pct": round(float(lat["diff_media_pct"]), 4),
            "ic95_ms": [float(lat["ic95_diff_media_inf"]), float(lat["ic95_diff_media_sup"])],
            "pct_limite_nielsen_100ms": round((delta_lat_ms / NIELSEN_INSTANT_LIMIT_MS) * 100.0, 4),
            "pct_api_50ms": round((delta_lat_ms / TYPICAL_REST_API_SLA_MS) * 100.0, 4),
            "fracao_piscar_olhos_150ms": round(HUMAN_BLINK_MS / delta_lat_ms, 1),
            "transacoes_sequenciais_para_100ms": int(round(seq_queries_for_100ms)),
            "significativo_bonferroni": bool(lat["rejeita_h0_bonferroni"]),
            "relevancia_pratica": "Baixa / Imperceptível ao usuário final (relevante apenas em encadeamento massivo ou HFT)",
        },
        "tps": {
            "media_pg17": float(tps["media_pg17"]),
            "media_pg18": float(tps["media_pg18"]),
            "delta_tps": round(delta_tps_mean, 4),
            "delta_pct": round(float(tps["diff_media_pct"]), 4),
            "ic95_tps": [delta_tps_ci_low, delta_tps_ci_high],
            "delta_tx_por_minuto_saturacao": round(delta_tps_mean * 60.0, 1),
            "delta_tx_por_hora_saturacao": round(delta_tps_mean * 3600.0, 1),
            "ic95_tx_por_hora_saturacao": [
                round(delta_tps_ci_low * 3600.0, 1),
                round(delta_tps_ci_high * 3600.0, 1),
            ],
            "delta_tx_por_dia_saturacao": round(delta_tps_mean * 86400.0, 1),
            "significativo_bonferroni": bool(tps["rejeita_h0_bonferroni"]),
            "relevancia_pratica": "Condicional: zero perda abaixo de ~95% da capacidade; -172,3 mil tx/h apenas sob saturação contínua",
        },
        "cpu": {
            "media_pg17_pct": float(cpu["media_pg17"]),
            "media_pg18_pct": float(cpu["media_pg18"]),
            "delta_pp_multicore": round(float(cpu["diff_media_pg18_minus_pg17"]), 4),
            "delta_pct": round(float(cpu["diff_media_pct"]), 4),
            "p_valor": float(cpu["p_valor"]),
            "significativo_bonferroni": bool(cpu["rejeita_h0_bonferroni"]),
            "relevancia_pratica": "Nula / Não comprovada (diferença estatisticamente indistinguível de ruído amostral)",
        },
        "memoria": {
            "media_pg17_mib": float(mem["media_pg17"]),
            "media_pg18_mib": float(mem["media_pg18"]),
            "delta_media_mib": round(delta_mem_mib, 4),
            "delta_media_pct": round(float(mem["diff_media_pct"]), 4),
            "ic95_media_mib": [delta_mem_ci_low_mib, delta_mem_ci_high_mib],
            "pico_medio_pg17_mib": round(peak_mean_17, 4),
            "pico_medio_pg18_mib": round(peak_mean_18, 4),
            "delta_pico_medio_mib": round(peak_mean_18 - peak_mean_17, 4),
            "pico_max_pg17_mib": round(peak_max_17, 4),
            "pico_max_pg18_mib": round(peak_max_18, 4),
            "delta_pico_max_mib": round(peak_max_18 - peak_max_17, 4),
            "processos_medios_pg17": round(float(np.mean(proc_17)), 2),
            "processos_medios_pg18": round(float(np.mean(proc_18)), 2),
            "processos_mediana_pg17": int(round(float(np.median(proc_17)))),
            "processos_mediana_pg18": int(round(float(np.median(proc_18)))),
            "delta_processos_mediana": int(round(float(np.median(proc_18)) - float(np.median(proc_17)))),
            "uso_container_700mib_pico_max_pg17_pct": round((peak_max_17 / 700.0) * 100.0, 2),
            "uso_container_700mib_pico_max_pg18_pct": round((peak_max_18 / 700.0) * 100.0, 2),
            "uso_container_1024mib_pico_max_pg17_pct": round((peak_max_17 / 1024.0) * 100.0, 2),
            "uso_container_1024mib_pico_max_pg18_pct": round((peak_max_18 / 1024.0) * 100.0, 2),
            "significativo_bonferroni": bool(mem["rejeita_h0_bonferroni"]),
            "relevancia_pratica": "Alta para containers enxutos (risco de OOMKill) e frotas multi-instância (+39,4 GiB / 1.000 instâncias)",
        },
    }


def build_scenario_estimates_table(op_metrics: dict[str, Any]) -> pd.DataFrame:
    """Constrói tabela parametrizada de impacto por porte de frota e regime de carga."""
    mem = op_metrics["memoria"]
    tps = op_metrics["tps"]

    delta_mib = float(mem["delta_media_mib"])
    ci_low_mib, ci_high_mib = mem["ic95_media_mib"]
    delta_peak_mib = float(mem["delta_pico_medio_mib"])
    delta_procs = int(mem["delta_processos_mediana"])

    rows: list[dict[str, Any]] = []
    for n_inst, label in FLEET_SCENARIOS:
        extra_gib = (n_inst * delta_mib) / 1024.0
        extra_gib_low = (n_inst * ci_low_mib) / 1024.0
        extra_gib_high = (n_inst * ci_high_mib) / 1024.0
        extra_peak_gib = (n_inst * delta_peak_mib) / 1024.0

        cost_t4g_month = extra_gib * AWS_RDS_T4G_USD_PER_GIB_MONTH
        cost_m6i_month = extra_gib * AWS_RDS_M6I_USD_PER_GIB_MONTH

        rows.append(
            {
                "tipo_cenario": "escala_frota_memoria",
                "cenario_id": f"frota_{n_inst}",
                "descricao": label,
                "parametro_escala": n_inst,
                "unidade_escala": "instancias",
                "ram_adicional_media_gib": round(extra_gib, 4),
                "ram_adicional_ic95_inf_gib": round(extra_gib_low, 4),
                "ram_adicional_ic95_sup_gib": round(extra_gib_high, 4),
                "ram_adicional_pico_medio_gib": round(extra_peak_gib, 4),
                "processos_os_adicionais": n_inst * delta_procs,
                "custo_equiv_rds_t4g_usd_mes": round(cost_t4g_month, 2),
                "custo_equiv_rds_m6i_usd_mes": round(cost_m6i_month, 2),
                "custo_equiv_rds_t4g_usd_ano": round(cost_t4g_month * 12.0, 2),
                "custo_equiv_rds_m6i_usd_ano": round(cost_m6i_month * 12.0, 2),
                "demanda_tps_por_instancia": np.nan,
                "perda_vazao_tx_hora": np.nan,
            }
        )

    # Regimes de utilização transacional (1 instância com teto PG17 = 2820,48 e PG18 = 2772,61)
    cap_17 = float(tps["media_pg17"])
    cap_18 = float(tps["media_pg18"])
    load_regimes = [
        ("carga_10pct", "Operação típica baixa (10% da capacidade PG17)", 0.10),
        ("carga_30pct", "Operação comercial moderada (30% da capacidade PG17)", 0.30),
        ("carga_70pct", "Pico operacional saudável com folga (70% da capacidade PG17)", 0.70),
        ("carga_100pct_saturacao", "Saturação contínua no limite do banco (100% da capacidade)", 1.00),
    ]
    for cid, desc, frac in load_regimes:
        demand_tps = cap_17 * frac
        delivered_17 = min(demand_tps, cap_17)
        delivered_18 = min(demand_tps, cap_18)
        diff_tx_hour = (delivered_18 - delivered_17) * 3600.0
        rows.append(
            {
                "tipo_cenario": "regime_utilizacao_tps",
                "cenario_id": cid,
                "descricao": desc,
                "parametro_escala": round(frac * 100.0, 1),
                "unidade_escala": "pct_capacidade_pg17",
                "ram_adicional_media_gib": np.nan,
                "ram_adicional_ic95_inf_gib": np.nan,
                "ram_adicional_ic95_sup_gib": np.nan,
                "ram_adicional_pico_medio_gib": np.nan,
                "processos_os_adicionais": np.nan,
                "custo_equiv_rds_t4g_usd_mes": np.nan,
                "custo_equiv_rds_m6i_usd_mes": np.nan,
                "custo_equiv_rds_t4g_usd_ano": np.nan,
                "custo_equiv_rds_m6i_usd_ano": np.nan,
                "demanda_tps_por_instancia": round(demand_tps, 2),
                "perda_vazao_tx_hora": round(diff_tx_hour, 1),
            }
        )

    return pd.DataFrame(rows)


def plot_statistical_vs_practical_relevance(
    op_metrics: dict[str, Any],
    out_path: Path,
) -> None:
    """Gráfico 07: Contraste entre significância estatística, efeito padronizado e impacto prático."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.6), gridspec_kw={"width_ratios": [1.15, 1.25]})

    labels = [
        "RQ4: Memória RSS\n(+40,35 MiB | p = 1,1e-8)",
        "RQ2: Vazão TPS\n(-47,87 tx/s | p = 0,0106)",
        "RQ1: Latência Média\n(+0,049 ms | p = 0,0115)",
        "RQ3: CPU Multi-core\n(+4,79 pp | p = 0,1087 ns)",
    ]
    pct_changes = [
        op_metrics["memoria"]["delta_media_pct"],
        op_metrics["tps"]["delta_pct"],
        op_metrics["latencia"]["delta_pct"],
        op_metrics["cpu"]["delta_pct"],
    ]
    bar_colors = ["#D55E00", "#E69F00", "#E69F00", "#8C8C8C"]
    y_pos = np.arange(len(labels))

    bars = ax1.barh(y_pos, pct_changes, color=bar_colors, edgecolor="#222222", height=0.55)
    ax1.axvline(0.0, color="#222222", linewidth=1.1)
    ax1.axvspan(-2.0, 2.0, color="#009E73", alpha=0.10, label="Faixa de variação operacional sutil (±2%)")
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(labels, fontsize=9.5)
    ax1.invert_yaxis()
    ax1.set_xlim(-5.0, 11.5)
    ax1.set_xlabel("Diferença percentual (PG18 vs PG17, %)", fontsize=10)
    ax1.set_title("A) Mudança Relativa Medida no Experimento (n = 30)", fontsize=11, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)
    ax1.legend(loc="lower right", fontsize=8.5)

    for bar, val in zip(bars, pct_changes):
        offset = 0.28 if val >= 0 else -0.28
        ha = "left" if val >= 0 else "right"
        ax1.text(
            val + offset,
            bar.get_y() + bar.get_height() / 2.0,
            f"{val:+.2f}%",
            va="center",
            ha=ha,
            fontsize=9.5,
            fontweight="bold",
        )

    # Painel B: Ocupação de limite de container (700 MiB vs 1024 MiB) no pico observado
    containers = ["Container enxuto\n(Limite = 700 MiB)", "Container padrão\n(Limite = 1.024 MiB)"]
    x = np.arange(len(containers))
    width = 0.34

    pg17_pct = [
        op_metrics["memoria"]["uso_container_700mib_pico_max_pg17_pct"],
        op_metrics["memoria"]["uso_container_1024mib_pico_max_pg17_pct"],
    ]
    pg18_pct = [
        op_metrics["memoria"]["uso_container_700mib_pico_max_pg18_pct"],
        op_metrics["memoria"]["uso_container_1024mib_pico_max_pg18_pct"],
    ]

    b17 = ax2.bar(x - width / 2, pg17_pct, width, label="PG17.12 (pico máx: 656,5 MiB)", color=COLOR_PG17, edgecolor="#222222")
    b18 = ax2.bar(x + width / 2, pg18_pct, width, label="PG18.7 (pico máx: 727,1 MiB)", color=COLOR_PG18, edgecolor="#222222")
    ax2.axhline(100.0, color="#882255", linestyle="--", linewidth=1.6, label="Limite rígido de RAM (100% -> Risco OOMKill)")

    ax2.set_xticks(x)
    ax2.set_xticklabels(containers, fontsize=9.8)
    ax2.set_ylim(0, 122)
    ax2.set_ylabel("Ocupação de memória RAM no pico (%)", fontsize=10)
    ax2.set_title("B) Impacto Prático do Pico de RAM em Containers", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper right", fontsize=8.5)

    for group in (b17, b18):
        for rect in group:
            h = rect.get_height()
            ax2.text(
                rect.get_x() + rect.get_width() / 2.0,
                h + 1.8,
                f"{h:.1f}%",
                ha="center",
                va="bottom",
                fontsize=9.2,
                fontweight="bold",
            )

    fig.suptitle(
        "Significância Estatística vs. Relevância Prática: Memória RAM É o Principal Ponto de Atenção no Upgrade",
        fontsize=12.5,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.01,
        "Fonte: Dados validados do experimento LAB05 (pgbench TPC-B-like, n = 30 repetições por versão, Windows 11).",
        ha="center",
        fontsize=8.5,
        style="italic",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_fleet_memory_impact(df_scenarios: pd.DataFrame, out_path: Path) -> None:
    """Gráfico 08: Escalabilidade do overhead de memória RAM e custo equivalente em nuvem."""
    fleet = df_scenarios[df_scenarios["tipo_cenario"] == "escala_frota_memoria"].copy()

    labels = [f"{int(n)} inst." for n in fleet["parametro_escala"]]
    x = np.arange(len(labels))

    ram_mean = fleet["ram_adicional_media_gib"].to_numpy(dtype=float)
    ram_low = fleet["ram_adicional_ic95_inf_gib"].to_numpy(dtype=float)
    ram_high = fleet["ram_adicional_ic95_sup_gib"].to_numpy(dtype=float)
    yerr = np.vstack([ram_mean - ram_low, ram_high - ram_mean])

    cost_t4g_yr = fleet["custo_equiv_rds_t4g_usd_ano"].to_numpy(dtype=float)
    cost_m6i_yr = fleet["custo_equiv_rds_m6i_usd_ano"].to_numpy(dtype=float)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.5))

    bars = ax1.bar(
        x,
        ram_mean,
        yerr=yerr,
        capsize=5,
        color=COLOR_PG18,
        edgecolor="#222222",
        alpha=0.9,
        label="RAM adicional média PG18 vs PG17 (IC 95%)",
    )
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9.5)
    ax1.set_ylim(0, max(ram_high) * 1.28)
    ax1.set_ylabel("Memória RAM adicional acumulada (GiB)", fontsize=10)
    ax1.set_xlabel("Porte do parque de bancos PostgreSQL", fontsize=10)
    ax1.set_title("A) Memória Residente Adicional por Porte de Frota", fontsize=11, fontweight="bold")
    ax1.grid(axis="y", linestyle="--", alpha=0.35)
    ax1.legend(loc="upper left", fontsize=8.8)

    for rect, hi_val, val, procs in zip(bars, ram_high, ram_mean, fleet["processos_os_adicionais"]):
        ax1.text(
            rect.get_x() + rect.get_width() / 2.0,
            hi_val + (max(ram_high) * 0.025),
            f"+{val:.2f} GiB\n(+{int(procs)} workers)",
            ha="center",
            va="bottom",
            fontsize=8.3,
            fontweight="bold",
        )

    width = 0.38
    b_t4g = ax2.bar(
        x - width / 2,
        cost_t4g_yr,
        width,
        color=COLOR_PG17,
        edgecolor="#222222",
        label="AWS RDS db.t4g (~US$ 11,75/GiB/mês)",
    )
    b_m6i = ax2.bar(
        x + width / 2,
        cost_m6i_yr,
        width,
        color="#CC79A7",
        edgecolor="#222222",
        label="AWS RDS db.m6i (~US$ 16,24/GiB/mês)",
    )
    ax2.set_xticks(x)
    ax2.set_xticklabels(labels, fontsize=9.5)
    ax2.set_ylim(0, max(cost_m6i_yr) * 1.24)
    ax2.set_ylabel("Custo anual equivalente da RAM extra (US$/ano)", fontsize=10)
    ax2.set_xlabel("Porte do parque de bancos PostgreSQL", fontsize=10)
    ax2.set_title("B) Custo Equivalente Anual de RAM em Nuvem (us-east-1)", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=8.8)

    for group in (b_t4g, b_m6i):
        for rect in group:
            h = rect.get_height()
            label_txt = f"${h:,.0f}" if h >= 20 else f"${h:.1f}"
            ax2.text(
                rect.get_x() + rect.get_width() / 2.0,
                h + (max(cost_m6i_yr) * 0.02),
                label_txt,
                ha="center",
                va="bottom",
                fontsize=8.1,
                fontweight="bold",
            )

    fig.suptitle(
        "Projeção Condicional de Escala: Custo de Memória Irrisório em 1 Banco, Relevante em Frotas SaaS/DBaaS",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.01,
        "Premissa: +40,35 MiB/instância (IC 95%: 32,15–48,55 MiB) e +3 io_workers medidos no LAB05; preços públicos AWS RDS On-Demand us-east-1 (dez/2026).",
        ha="center",
        fontsize=8.2,
        style="italic",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_latency_and_throughput_scenarios(
    op_metrics: dict[str, Any],
    df_scenarios: pd.DataFrame,
    out_path: Path,
) -> None:
    """Gráfico 09: Comparação perceptiva da latência (escala log) e impacto de vazão por regime de carga."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.5))

    # Painel A: Comparação intuitiva de ordens de grandeza temporal (em ms, escala log)
    ref_labels = [
        "Acréscimo PG18 vs PG17\n(+0,0493 ms = 49,3 µs)",
        "1 transação SQL completa\nno experimento (~2,86 ms)",
        "API REST típica\ninterna (~50 ms)",
        "Limiar instantâneo humano\nJakob Nielsen (100 ms)",
        "Piscar de olhos humano\ntípico (~150 ms)",
    ]
    ref_vals_ms = [
        op_metrics["latencia"]["delta_ms"],
        (op_metrics["latencia"]["media_pg17_ms"] + op_metrics["latencia"]["media_pg18_ms"]) / 2.0,
        TYPICAL_REST_API_SLA_MS,
        NIELSEN_INSTANT_LIMIT_MS,
        HUMAN_BLINK_MS,
    ]
    ref_colors = [COLOR_PG18, COLOR_PG17, "#56B4E9", "#009E73", "#8C8C8C"]
    y_pos = np.arange(len(ref_labels))

    bars1 = ax1.barh(y_pos, ref_vals_ms, color=ref_colors, edgecolor="#222222", height=0.55)
    ax1.set_xscale("log")
    ax1.set_xlim(0.01, 1400.0)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(ref_labels, fontsize=9.2)
    ax1.invert_yaxis()
    ax1.set_xlabel("Tempo em milissegundos — escala logarítmica (ms)", fontsize=10)
    ax1.set_title("A) Perspectiva Humana: +49,3 µs É 2.030× Menor que 100 ms", fontsize=10.8, fontweight="bold")
    ax1.grid(axis="x", which="both", linestyle="--", alpha=0.35)

    for bar, val in zip(bars1, ref_vals_ms):
        ax1.text(
            val * 1.25,
            bar.get_y() + bar.get_height() / 2.0,
            f"{val:.4f} ms" if val < 1.0 else f"{val:.2f} ms",
            va="center",
            ha="left",
            fontsize=8.8,
            fontweight="bold",
        )

    # Painel B: Vazão entregue (milhões de tx/hora) em diferentes regimes de utilização
    regimes = ["10% carga\n(282 tx/s)", "30% carga\n(846 tx/s)", "70% carga\n(1.974 tx/s)", "100% saturação\n(teto máximo)"]
    x = np.arange(len(regimes))
    width = 0.35

    cap17_tx_h_m = []
    cap18_tx_h_m = []
    cap_17 = op_metrics["tps"]["media_pg17"]
    cap_18 = op_metrics["tps"]["media_pg18"]
    for frac in (0.10, 0.30, 0.70, 1.00):
        dem = cap_17 * frac
        cap17_tx_h_m.append((min(dem, cap_17) * 3600.0) / 1e6)
        cap18_tx_h_m.append((min(dem, cap_18) * 3600.0) / 1e6)

    b17 = ax2.bar(x - width / 2, cap17_tx_h_m, width, color=COLOR_PG17, edgecolor="#222222", label="PG17.12")
    b18 = ax2.bar(x + width / 2, cap18_tx_h_m, width, color=COLOR_PG18, edgecolor="#222222", label="PG18.7")
    ax2.set_xticks(x)
    ax2.set_xticklabels(regimes, fontsize=9.2)
    ax2.set_ylim(0, 12.2)
    ax2.set_ylabel("Transações entregues por hora (milhões de tx/h)", fontsize=10)
    ax2.set_title("B) Vazão Entregue por Regime de Carga da Aplicação", fontsize=10.8, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)
    ax2.legend(loc="upper left", fontsize=9)

    diffs_label = ["[=] 0 perda", "[=] 0 perda", "[=] 0 perda", "[!] -172,3 mil tx/h\n(-1,70%)"]
    for idx, (r17, r18, dtxt) in enumerate(zip(b17, b18, diffs_label)):
        top = max(r17.get_height(), r18.get_height())
        color_txt = "#0072B2" if idx < 3 else "#882255"
        ax2.text(
            x[idx],
            top + 0.32,
            dtxt,
            ha="center",
            va="bottom",
            fontsize=8.5,
            fontweight="bold",
            color=color_txt,
        )

    fig.suptitle(
        "Tradução Operacional de Latência e TPS: Quando a Diferença de ~1,7% Importa (e Quando Não Importa)",
        fontsize=12,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.01,
        "Fontes: Dados validados LAB05 (n = 30) e referenciais clássicos de percepção humana de resposta (Nielsen Norman Group, 100 ms).",
        ha="center",
        fontsize=8.2,
        style="italic",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def plot_global_adoption_reach(out_path: Path) -> None:
    """Gráfico 10: Indicadores públicos verificados de adoção global do PostgreSQL."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.4, 5.3))

    # Painel A: Stack Overflow Developer Survey 2026 + Datadog Production Adoption
    categories = [
        "Stack Overflow 2026\nPostgreSQL (#1 SGBD)",
        "Stack Overflow 2025\nPostgreSQL (#1 SGBD)",
        "Stack Overflow 2026\nSQLite (#2 SGBD)",
        "Stack Overflow 2026\nMySQL (#3 SGBD)",
        "Datadog State of Postgres\nOrgs c/ Postgres em Produção",
        "Datadog State of Postgres\nUso em Nuvem Gerenciada",
    ]
    values = [
        PUBLIC_ADOPTION_INDICATORS["stackoverflow_survey_2026_pct"],
        PUBLIC_ADOPTION_INDICATORS["stackoverflow_survey_2025_pct"],
        PUBLIC_ADOPTION_INDICATORS["stackoverflow_2026_sqlite_pct"],
        PUBLIC_ADOPTION_INDICATORS["stackoverflow_2026_mysql_pct"],
        PUBLIC_ADOPTION_INDICATORS["datadog_orgs_with_postgres_prod_pct"],
        PUBLIC_ADOPTION_INDICATORS["datadog_cloud_managed_pct"],
    ]
    colors = [COLOR_PG17, "#3B8BC2", "#999999", "#BBBBBB", "#009E73", COLOR_PG18]
    y_pos = np.arange(len(categories))

    bars = ax1.barh(y_pos, values, color=colors, edgecolor="#222222", height=0.58)
    ax1.set_yticks(y_pos)
    ax1.set_yticklabels(categories, fontsize=9.0)
    ax1.invert_yaxis()
    ax1.set_xlim(0, 78)
    ax1.set_xlabel("Percentual reportado nas fontes públicas (%)", fontsize=10)
    ax1.set_title("A) Liderança entre Desenvolvedores e Produção", fontsize=11, fontweight="bold")
    ax1.grid(axis="x", linestyle="--", alpha=0.35)

    for bar, val in zip(bars, values):
        ax1.text(
            val + 1.2,
            bar.get_y() + bar.get_height() / 2.0,
            f"{val:.1f}%",
            va="center",
            ha="left",
            fontsize=9.2,
            fontweight="bold",
        )

    # Painel B: Crescimento real medido na API oficial do Docker Hub (library/postgres) em 7 dias
    dates = ["25/11/2026\n(Sprint 1 - Issue #63)", "02/12/2026\n(Sprint 3 - Issue #69)"]
    pulls_billions = [
        PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_11_25"] / 1e9,
        PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_12_02"] / 1e9,
    ]
    x = np.arange(len(dates))
    b_pulls = ax2.bar(x, pulls_billions, width=0.45, color=[COLOR_PG17, COLOR_PG18], edgecolor="#222222")
    ax2.set_xticks(x)
    ax2.set_xticklabels(dates, fontsize=9.8)
    ax2.set_ylim(0, 15.2)
    ax2.set_ylabel("Total acumulado de pulls (bilhões)", fontsize=10)
    ax2.set_title("B) Escala de Containers: +170,5 Milhões de Pulls em 7 Dias", fontsize=11, fontweight="bold")
    ax2.grid(axis="y", linestyle="--", alpha=0.35)

    for rect, raw_val in zip(
        b_pulls,
        [
            PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_11_25"],
            PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_12_02"],
        ],
    ):
        h = rect.get_height()
        ax2.text(
            rect.get_x() + rect.get_width() / 2.0,
            h + 0.3,
            f"{h:.2f} bi\n({raw_val:,})".replace(",", "."),
            ha="center",
            va="bottom",
            fontsize=8.8,
            fontweight="bold",
        )

    ax2.annotate(
        f"+170,46 milhões em 7 dias\n(~{PUBLIC_ADOPTION_INDICATORS['docker_hub_pulls_per_day_avg'] / 1e6:.2f} milhões de pulls/dia)",
        xy=(1, pulls_billions[1]),
        xytext=(0.45, 10.2),
        arrowprops={"arrowstyle": "->", "lw": 1.5, "color": "#222222"},
        fontsize=9.2,
        fontweight="bold",
        bbox={"boxstyle": "round,pad=0.35", "facecolor": "#FFF8DC", "edgecolor": "#222222"},
    )

    fig.suptitle(
        "Alcance Global Verificado do PostgreSQL: Por Que Mudanças Padrão de Versão Afetam Milhares de Empresas",
        fontsize=11.8,
        fontweight="bold",
        y=0.98,
    )
    fig.text(
        0.5,
        0.01,
        "Fontes verificadas: Stack Overflow Survey (2025/2026), Datadog State of Postgres e API oficial Docker Hub library/postgres (25/11 e 02/12/2026).",
        ha="center",
        fontsize=8.2,
        style="italic",
    )
    fig.tight_layout(rect=[0, 0.04, 1, 0.94])
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def run_impact_evaluation(
    processed_dir: Path = PROCESSED_DIR,
    results_dir: Path = RESULTS_DIR,
    stat_summary_dir: Path | None = None,
) -> dict[str, Any]:
    """Executa toda a cadeia de avaliação de impacto prático e geração de gráficos."""
    df_bench, df_ts, _ = verify_validated_inputs(processed_dir=processed_dir)
    source_stats_dir = stat_summary_dir if stat_summary_dir is not None else results_dir
    stat_summary = load_analysis_summary(results_dir=source_stats_dir)

    results_dir.mkdir(parents=True, exist_ok=True)
    charts_dir = results_dir / "graficos"
    charts_dir.mkdir(parents=True, exist_ok=True)

    op_metrics = compute_operational_metrics(df_bench, df_ts, stat_summary)
    df_scenarios = build_scenario_estimates_table(op_metrics)

    csv_path = results_dir / "estimativas_impacto_cenarios.csv"
    df_scenarios.to_csv(csv_path, index=False, encoding="utf-8")

    c07 = charts_dir / "07_significancia_estatistica_vs_pratica.png"
    c08 = charts_dir / "08_impacto_memoria_escala_instancias.png"
    c09 = charts_dir / "09_impacto_vazao_latencia_cenarios.png"
    c10 = charts_dir / "10_alcance_global_postgresql_fontes.png"

    plot_statistical_vs_practical_relevance(op_metrics, c07)
    plot_fleet_memory_impact(df_scenarios, c08)
    plot_latency_and_throughput_scenarios(op_metrics, df_scenarios, c09)
    plot_global_adoption_reach(c10)

    payload: dict[str, Any] = {
        "issue": "#69 - LAB05S03 - Avaliar impacto e relevância dos resultados para os usuários",
        "data_geracao": "2026-12-02",
        "indicadores_praticos_experimento": op_metrics,
        "fontes_publicas_verificadas": PUBLIC_ADOPTION_INDICATORS,
        "cenarios_estimados": df_scenarios.where(pd.notnull(df_scenarios), None).to_dict(orient="records"),
        "graficos_impacto_gerados": {
            "significancia_vs_pratica": str(c07.relative_to(results_dir.parent)),
            "memoria_escala_frota": str(c08.relative_to(results_dir.parent)),
            "vazao_latencia_cenarios": str(c09.relative_to(results_dir.parent)),
            "alcance_global_fontes": str(c10.relative_to(results_dir.parent)),
        },
    }

    json_path = results_dir / "resumo_impacto_resultados.json"
    json_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    return payload


def main() -> int:
    """Ponto de entrada CLI."""
    summary = run_impact_evaluation()
    mem = summary["indicadores_praticos_experimento"]["memoria"]
    lat = summary["indicadores_praticos_experimento"]["latencia"]
    tps = summary["indicadores_praticos_experimento"]["tps"]
    print("Avaliação de impacto concluída com sucesso:")
    print(f" - Latência delta: +{lat['delta_ms']:.4f} ms (+{lat['delta_us']:.2f} us)")
    print(f" - TPS delta em saturação: {tps['delta_tps']:.2f} tx/s ({tps['delta_tx_por_hora_saturacao']:.0f} tx/h)")
    print(f" - Memória média delta: +{mem['delta_media_mib']:.2f} MiB | Pico máx PG18: {mem['pico_max_pg18_mib']:.2f} MiB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
