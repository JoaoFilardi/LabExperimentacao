"""Testes automatizados de consistência da entrega final do LAB05 (Issue #71).

Verifica:
- Organização completa dos documentos, scripts, dados, logs e gráficos;
- Ausência de links locais dependentes de máquina (``file:///c:/Users/...``) e
  integridade de links relativos nos arquivos Markdown;
- Correspondência exata entre os números apresentados em ``documento_final.md`` e
  ``apresentacao_resultados.md`` e os artefatos JSON versionados.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from lab05.src.analise_estatistica import CHARTS_DIR, RESULTS_DIR
from lab05.src.coleta_piloto import PILOT_LOGS_DIR, PILOT_PROCESSED_DIR
from lab05.src.validar_dados import LAB05_DIR, PROCESSED_DIR, RAW_DIR

MARKDOWN_LINK_RE = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")


def _fmt_pt(value: float, decimals: int) -> str:
    """Formata número com separador decimal em vírgula (padrão pt-BR)."""
    return f"{value:.{decimals}f}".replace(".", ",")


def test_all_expected_artifacts_and_evidences_exist() -> None:
    """Garante que toda a documentação, scripts, logs e gráficos do LAB05 existem."""
    expected_docs = [
        "README.md",
        "contextualizacao_lab05_postgresql.md",
        "planejamento_metodologico.md",
        "planejamento_coleta_ambiente.md",
        "planejamento_analise_estatistica.md",
        "execucao_validacao_coleta.md",
        "metodologia_e_ameacas_validade.md",
        "analise_estatistica.md",
        "relatorio_impacto_resultados.md",
        "documento_final.md",
        "apresentacao_resultados.md",
        "evidencias_e_demonstracao.md",
    ]
    for doc in expected_docs:
        path = LAB05_DIR / doc
        assert path.exists(), f"Documento ausente: {path}"
        assert path.stat().st_size > 0, f"Documento vazio: {path}"

    assert (LAB05_DIR / "docker" / "docker-compose.yml").exists()
    assert (LAB05_DIR / "docker" / "postgresql-baseline.conf").exists()

    raw_logs = list((RAW_DIR / "logs_pgbench").glob("*.log"))
    pilot_logs = list(PILOT_LOGS_DIR.glob("*.log"))
    assert len(raw_logs) == 72
    assert len(pilot_logs) == 12

    charts = sorted(CHARTS_DIR.glob("*.png"))
    assert len(charts) == 10
    for chart in charts:
        assert chart.stat().st_size > 10_000, f"Gráfico suspeito/vazio: {chart}"


def test_markdown_links_are_portable_and_resolve() -> None:
    """Assegura ausência de links ``file:///c:/Users/...`` e existência dos alvos locais."""
    for md_path in sorted(LAB05_DIR.glob("*.md")):
        content = md_path.read_text(encoding="utf-8")
        assert "file:///c:/Users/" not in content, f"Link absoluto local em {md_path.name}"
        assert "file:///C:/Users/" not in content, f"Link absoluto local em {md_path.name}"

        for target in MARKDOWN_LINK_RE.findall(content):
            clean = target.split("#", 1)[0].strip()
            if not clean or clean.startswith(("http://", "https://", "mailto:")):
                continue
            resolved = (LAB05_DIR / clean).resolve()
            assert resolved.exists(), f"Link quebrado '{target}' em {md_path.name}"


def test_final_documents_match_versioned_json_results() -> None:
    """Confirma correspondência numérica entre documentos finais e dados versionados."""
    val_report = json.loads((PROCESSED_DIR / "relatorio_validacao.json").read_text(encoding="utf-8"))
    pilot_report = json.loads(
        (PILOT_PROCESSED_DIR / "relatorio_validacao.json").read_text(encoding="utf-8")
    )
    stat_summary = json.loads(
        (RESULTS_DIR / "resumo_analise_estatistica.json").read_text(encoding="utf-8")
    )
    impact_summary = json.loads(
        (RESULTS_DIR / "resumo_impacto_resultados.json").read_text(encoding="utf-8")
    )

    assert val_report["aprovado"] is True
    assert pilot_report["aprovado"] is True

    doc_final = (LAB05_DIR / "documento_final.md").read_text(encoding="utf-8")
    apresentacao = (LAB05_DIR / "apresentacao_resultados.md").read_text(encoding="utf-8")

    tests_by_metric = {item["metrica"]: item for item in stat_summary["testes_hipotese_efeito"]}
    lat = tests_by_metric["latencia_media_ms"]
    tps = tests_by_metric["tps"]
    cpu = tests_by_metric["cpu_media_pct"]
    mem = tests_by_metric["memoria_media_mib"]
    op_mem = impact_summary["indicadores_praticos_experimento"]["memoria"]

    expected_tokens = [
        _fmt_pt(lat["media_pg17"], 4),
        _fmt_pt(lat["media_pg18"], 4),
        _fmt_pt(lat["diff_media_pct"], 2),
        _fmt_pt(abs(tps["diff_media_pct"]), 2),
        _fmt_pt(cpu["media_pg17"], 2),
        _fmt_pt(cpu["media_pg18"], 2),
        _fmt_pt(mem["media_pg17"], 2),
        _fmt_pt(mem["media_pg18"], 2),
        _fmt_pt(mem["diff_media_pg18_minus_pg17"], 2),
        _fmt_pt(mem["diff_media_pct"], 2),
        _fmt_pt(op_mem["pico_max_pg17_mib"], 2),
        _fmt_pt(op_mem["pico_max_pg18_mib"], 2),
        _fmt_pt(op_mem["uso_container_700mib_pico_max_pg18_pct"], 2).rstrip("0"),
    ]

    for token in expected_tokens:
        assert token in doc_final, f"Valor '{token}' ausente em documento_final.md"

    # Verifica principais achados também no roteiro da apresentação
    for token in (
        _fmt_pt(lat["media_pg17"], 4),
        _fmt_pt(lat["media_pg18"], 4),
        _fmt_pt(mem["diff_media_pg18_minus_pg17"], 2),
        _fmt_pt(mem["diff_media_pct"], 2),
        _fmt_pt(op_mem["pico_max_pg18_mib"], 2),
    ):
        assert token in apresentacao, f"Valor '{token}' ausente em apresentacao_resultados.md"
