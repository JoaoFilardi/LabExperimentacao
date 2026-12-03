"""Testes de integridade e consistência da documentação consolidada (Issue #70)."""

from __future__ import annotations

import json
import re
from pathlib import Path

LAB05_DIR = Path(__file__).resolve().parents[1]
CONSOLIDATED_DOC = LAB05_DIR / "documentacao_metodologica_consolidada.md"


def test_documento_consolidado_existe_e_cobre_todas_secoes() -> None:
    """Verifica presença de todos os elementos exigidos pelos critérios da Issue #70."""
    assert CONSOLIDATED_DOC.exists(), "documentacao_metodologica_consolidada.md não encontrado"
    content = CONSOLIDATED_DOC.read_text(encoding="utf-8")

    required_markers = [
        "Issue:** `#70`",
        "Sete Categorias de Pesquisa",
        "Natureza",
        "Objetivos",
        "Abordagem",
        "Procedimentos",
        "Tempo",
        "Controle",
        "Nível de evidência",
        "Modelo GQM",
        "Lei de Goodhart",
        "Validade de Conclusão",
        "Validade Interna",
        "Validade de Construto",
        "Validade Externa",
        "Conclusões Gerais do Estudo",
        "Principais Limitações da Pesquisa",
        "Reaproveitamento dos Laboratórios Anteriores",
        "Organização da Documentação para o Documento Final",
        "Verificação dos Critérios de Aceitação — Issue `#70`",
    ]
    for marker in required_markers:
        assert marker in content, f"Seção/marcador obrigatório ausente: {marker}"


def test_links_relativos_do_documento_consolidado_existem() -> None:
    """Garante que nenhum link relativo para artefatos do repositório está quebrado."""
    content = CONSOLIDATED_DOC.read_text(encoding="utf-8")
    links = re.findall(r"\[[^\]]+\]\(([^)]+)\)", content)
    relative_links = [
        lnk.split("#")[0]
        for lnk in links
        if not lnk.startswith(("http://", "https://", "file://", "#"))
    ]
    assert len(relative_links) >= 15, "Esperados links relativos para os artefatos consolidados"

    missing = [lnk for lnk in relative_links if not (LAB05_DIR / lnk).exists()]
    assert missing == [], f"Links relativos quebrados encontrados: {missing}"


def test_consistencia_numerica_com_resultados_versionados() -> None:
    """Confere coerência entre os números citados no texto e os JSONs oficiais."""
    content = CONSOLIDATED_DOC.read_text(encoding="utf-8")

    valid_json = json.loads(
        (LAB05_DIR / "data" / "processed" / "relatorio_validacao.json").read_text(encoding="utf-8")
    )
    stats_json = json.loads(
        (LAB05_DIR / "results" / "resumo_analise_estatistica.json").read_text(encoding="utf-8")
    )
    impact_json = json.loads(
        (LAB05_DIR / "results" / "resumo_impacto_resultados.json").read_text(encoding="utf-8")
    )

    assert valid_json["aprovado"] is True
    assert stats_json["n_execucoes_validadas"] == 60
    assert valid_json["balanceamento_blocos_media_indice"] == {"PG17": 6.5, "PG18": 6.5}

    by_rq = {item["rq"]: item for item in stats_json["testes_hipotese_efeito"]}
    assert by_rq["RQ1"]["rejeita_h0_bonferroni"] is True
    assert by_rq["RQ2"]["rejeita_h0_bonferroni"] is True
    assert by_rq["RQ3"]["rejeita_h0_bonferroni"] is False
    assert by_rq["RQ4"]["rejeita_h0_bonferroni"] is True

    # Verifica presença exata dos principais números formatados em PT-BR no documento
    expected_figures = [
        "1.657.378",
        "6,5",
        "+1,74%",
        "-1,70%",
        "+0,98%",
        "+8,13%",
        "+40,35 MiB",
        "+70,56 MiB",
        "0,1087",
        "0,86",
        "103,87%",
        "57,9%",
        "12.899.426.545",
    ]
    for fig in expected_figures:
        assert fig in content, f"Número oficial ausente ou divergente no documento: {fig}"

    # Confirma que os valores-chave nos JSONs coincidem com os números verificados
    assert round(impact_json["indicadores_praticos_experimento"]["memoria"]["delta_media_mib"], 2) == 40.35
    assert round(impact_json["indicadores_praticos_experimento"]["memoria"]["delta_pico_max_mib"], 2) == 70.56
    assert impact_json["fontes_publicas_verificadas"]["docker_hub_pulls_2026_12_02"] == 12899426545
