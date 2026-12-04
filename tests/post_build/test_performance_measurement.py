"""Pruebas post-construcción del cálculo y registro de métricas."""

from __future__ import annotations

import pytest

from tools.medir_rendimiento import medir_operaciones, p95


def test_cp_post_perf_001_p95_usa_rango_mas_proximo():
    """CP-POST-PERF-001 | P95 usa ceil(0.95*n) como posición basada en uno."""
    assert p95(list(range(1, 31))) == 29


def test_cp_post_perf_002_registra_operaciones_fallidas_y_metricas():
    """CP-POST-PERF-002 | Reporta intentos, éxitos, fallos y latencias."""

    def operacion(indice: int) -> str:
        if indice == 1:
            raise RuntimeError("fallo simulado visible")
        return "ok"

    medicion = medir_operaciones(
        "muestra",
        3,
        operacion,
        lambda resultado: (
            None if resultado == "ok" else pytest.fail("resultado inválido")
        ),
        1.0,
    )

    assert medicion.operaciones_iniciadas == 3
    assert medicion.operaciones_completadas == 2
    assert medicion.operaciones_fallidas == 1
    assert len(medicion.latencias_s) == 3
    assert medicion.tiempo_total_s > 0
    assert medicion.tasa_procesamiento > 0
    assert medicion.latencia_media_s >= 0
    assert medicion.latencia_p95_s >= 0
    assert medicion.latencia_maxima_s >= 0
    assert medicion.concurrencia == 1
    assert "RuntimeError: fallo simulado visible" in medicion.errores[0]
    assert not medicion.cumple


def test_cp_post_perf_003_p95_rechaza_lote_vacio():
    """CP-POST-PERF-003 | P95 no inventa un valor para cero muestras."""
    with pytest.raises(ValueError, match="al menos una muestra"):
        p95([])
