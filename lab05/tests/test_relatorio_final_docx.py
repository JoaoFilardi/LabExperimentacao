"""Testes automatizados para o Relatório Final no template da disciplina (Issue #72)."""

from __future__ import annotations

import zipfile
from pathlib import Path

import docx

from lab05.src.gerar_relatorio_final import (
    DEFAULT_DOCX_OUT,
    DEFAULT_MD_OUT,
    DEFAULT_TEMPLATE_PATH,
    build_docx_report,
    build_markdown_mirror,
)


def test_relatorio_final_docx_structure_and_sanitization(tmp_path: Path) -> None:
    """Verifica estrutura do template, tabelas, 10 imagens e ausência de textos ocultos."""
    out_docx = tmp_path / "Relatorio_Lab05_Final.docx"
    out_md = tmp_path / "relatorio_final_lab05.md"

    build_docx_report(DEFAULT_TEMPLATE_PATH, out_docx)
    build_markdown_mirror(out_md)

    assert out_docx.exists() and out_docx.stat().st_size > 500_000
    assert out_md.exists() and out_md.stat().st_size > 15_000

    doc = docx.Document(str(out_docx))
    full_text = "\n".join(p.text for p in doc.paragraphs)

    for expected_heading in (
        "Relatório de Laboratório",
        "1. Introdução",
        "2. Contexto",
        "3. Metodologia",
        "3.1 Principais Desafios",
        "3.2 Tomadas de Decisão",
        "3.3 Etapas e Configuração do Processo",
        "3.4 Ferramentas",
        "3.5 Tabela de Métricas",
        "3.6 Inovações Propostas pelo Grupo (30% da nota)",
        "4. Resultados",
        "4.1 Coleta de Dados",
        "4.2 Visualização Gráfica",
        "4.3 Discussão",
        "5. Conclusão",
        "6. Referências",
    ):
        assert expected_heading in full_text, f"Seção obrigatória ausente no DOCX: {expected_heading}"

    # Nenhum resquício de orientação do template ou link oculto de prompt-injection
    assert "ORIENTAÇÃO:" not in full_text
    assert "[preencher" not in full_text
    assert "YwnaeO95AN8" not in full_text

    # Verifica que as 10 figuras PNG foram incorporadas dentro do arquivo .docx
    with zipfile.ZipFile(out_docx) as zf:
        media_files = [n for n in zf.namelist() if n.startswith("word/media/")]
        xml_raw = zf.read("word/document.xml").decode("utf-8")
    assert len(media_files) == 10
    assert "YwnaeO95AN8" not in xml_raw

    # Verifica também os arquivos gerados em lab05/ se já existirem
    if DEFAULT_DOCX_OUT.exists():
        assert DEFAULT_DOCX_OUT.stat().st_size > 500_000
    if DEFAULT_MD_OUT.exists():
        md_txt = DEFAULT_MD_OUT.read_text(encoding="utf-8")
        assert "1.657.378" in md_txt
        assert "+40,35 MiB" in md_txt
        assert "YwnaeO95AN8" not in md_txt
