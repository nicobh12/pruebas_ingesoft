"""Pruebas de aceptación automatizadas del CU02.

El criterio humano (9/10 clientes sin ayuda en < 10 min) está en
tests/acceptance/criterios_aceptacion.md. Esta prueba verifica el contrato
observable que la interfaz debe mostrar antes de esa sesión.
"""

from __future__ import annotations

import pytest

from tests.support import D, nuevos_sistema, registrar_cliente


@pytest.mark.aceptacion
def test_cp_cu02_035_cliente_ve_cuota_total_y_explicacion_antes_de_enviar():
    """CP-CU02-035 | RF12/RF13 | Aceptación: datos completos y legibles antes de enviar."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    simulacion = sistema.controlador_solicitud.simular(
        "1000000001", D("1500000"), 12
    )

    assert simulacion.cuota_mensual > 0
    assert simulacion.total_a_pagar >= simulacion.cuota_mensual
    assert simulacion.explicacion_tasa
    assert "E.A." in simulacion.explicacion_tasa
    assert simulacion.monto == D("1500000")
