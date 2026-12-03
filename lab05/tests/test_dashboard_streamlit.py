"""Testes automatizados para o dashboard Streamlit de apresentação (lab05/app.py)."""

from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

LAB05_DIR = Path(__file__).resolve().parents[1]
APP_PATH = LAB05_DIR / "app.py"


def test_streamlit_dashboard_renders_without_errors_and_interacts() -> None:
    """Carrega app.py em modo headless, interage com os controles e verifica zero exceções."""
    assert APP_PATH.exists()

    at = AppTest.from_file(str(APP_PATH), default_timeout=20)
    at.run()
    assert not at.exception, f"Exceção ao renderizar app.py: {at.exception}"

    # Verifica presença dos 4 KPIs principais + métricas das abas
    assert len(at.metric) >= 8
    assert len(at.tabs) == 5

    # Alterna o toggle de análise de sensibilidade (sem outliers IQR)
    at.toggle[0].set_value(True).run()
    assert not at.exception, f"Exceção ao ativar toggle sem outliers: {at.exception}"

    # Altera o slider de limite de container para 1024 MiB (margem segura)
    at.slider[0].set_value(1024).run()
    assert not at.exception, f"Exceção ao mover slider de container: {at.exception}"
