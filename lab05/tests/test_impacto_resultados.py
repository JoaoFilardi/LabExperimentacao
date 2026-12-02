"""Testes automatizados para avaliação de impacto e relevância prática (Issue #69)."""

from __future__ import annotations

from pathlib import Path

import pytest

from lab05.src.analise_estatistica import RESULTS_DIR
from lab05.src.impacto_resultados import (
    AWS_RDS_M6I_USD_PER_GIB_MONTH,
    AWS_RDS_T4G_USD_PER_GIB_MONTH,
    NIELSEN_INSTANT_LIMIT_MS,
    PUBLIC_ADOPTION_INDICATORS,
    run_impact_evaluation,
)
from lab05.src.validar_dados import PROCESSED_DIR


def test_public_adoption_indicators_consistency() -> None:
    """Verifica consistência aritmética dos números públicos verificados do Docker Hub e SO."""
    delta_7d = (
        PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_12_02"]
        - PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_2026_11_25"]
    )
    assert delta_7d == PUBLIC_ADOPTION_INDICATORS["docker_hub_pulls_7d_delta"]
    assert delta_7d > 100_000_000
    assert (
        PUBLIC_ADOPTION_INDICATORS["stackoverflow_survey_2026_pct"]
        > PUBLIC_ADOPTION_INDICATORS["stackoverflow_survey_2025_pct"]
    )
    assert AWS_RDS_M6I_USD_PER_GIB_MONTH > AWS_RDS_T4G_USD_PER_GIB_MONTH > 0


def test_run_impact_evaluation_generates_tables_and_charts(tmp_path: Path) -> None:
    """Executa o pipeline completo de impacto em diretório temporário e audita os valores."""
    out_dir = tmp_path / "results"
    payload = run_impact_evaluation(
        processed_dir=PROCESSED_DIR,
        results_dir=out_dir,
        stat_summary_dir=RESULTS_DIR,
    )

    op = payload["indicadores_praticos_experimento"]
    assert op["latencia"]["delta_ms"] == pytest.approx(0.0493, abs=1e-4)
    assert op["latencia"]["pct_limite_nielsen_100ms"] == pytest.approx(
        (0.0493 / NIELSEN_INSTANT_LIMIT_MS) * 100.0, abs=1e-3
    )
    assert op["memoria"]["delta_media_mib"] == pytest.approx(40.3487, abs=1e-3)
    assert op["memoria"]["delta_processos_mediana"] == 3
    assert op["memoria"]["uso_container_700mib_pico_max_pg18_pct"] > 100.0
    assert op["memoria"]["uso_container_700mib_pico_max_pg17_pct"] < 100.0
    assert op["cpu"]["significativo_bonferroni"] is False

    # Verifica que nos regimes sub-saturados (10%, 30%, 70%) não há perda de vazão
    scenarios = {row["cenario_id"]: row for row in payload["cenarios_estimados"]}
    assert scenarios["carga_10pct"]["perda_vazao_tx_hora"] == 0.0
    assert scenarios["carga_30pct"]["perda_vazao_tx_hora"] == 0.0
    assert scenarios["carga_70pct"]["perda_vazao_tx_hora"] == 0.0
    assert scenarios["carga_100pct_saturacao"]["perda_vazao_tx_hora"] < -170_000.0

    # Verifica cenário de 1.000 instâncias (~39,40 GiB adicionais)
    assert scenarios["frota_1000"]["ram_adicional_media_gib"] == pytest.approx(39.403, abs=0.05)
    assert scenarios["frota_1000"]["processos_os_adicionais"] == 3000

    assert (out_dir / "estimativas_impacto_cenarios.csv").exists()
    assert (out_dir / "resumo_impacto_resultados.json").exists()

    charts = list((out_dir / "graficos").glob("*.png"))
    assert len(charts) == 4
