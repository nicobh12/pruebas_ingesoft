"""Pruebas de sistema del CU02 — Solicitar crédito.

Trazabilidad: CU02, RF07, RF09, RF12 y RF16.
"""

from __future__ import annotations

import pytest

from src.domain.enums import EstadoSolicitud
from src.domain.errores import CreditoActivoBloquea

from tests.support import D, credito_directo, nuevos_sistema, registrar_cliente


def test_cp_cu02_033_flujo_completo_de_solicitud_por_controlador():
    """CP-CU02-033 | CU02/RF07/RF12 | Simular, registrar y persistir ENVIADA."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    simulacion = sistema.controlador_solicitud.simular(
        "1000000001", D("1500000"), 12
    )
    solicitud = sistema.controlador_solicitud.registrar(
        "1000000001",
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
        True,
        None,
        None,
    )

    assert simulacion.cuota_mensual > 0
    assert simulacion.total_a_pagar > 0
    assert solicitud.estado == EstadoSolicitud.ENVIADA
    assert sistema.solicitudes.buscar(solicitud.numero) is solicitud


def test_cp_cu02_034_controlador_bloquea_solicitud_con_credito_activo():
    """CP-CU02-034 | RF09 | El controlador propaga el bloqueo de negocio."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.creditos.guardar(credito_directo(total_cuotas=4, pagadas=3))

    with pytest.raises(CreditoActivoBloquea):
        sistema.controlador_solicitud.registrar(
            "1000000001",
            D("1500000"),
            12,
            D("1000000"),
            "EMPLEADO",
            True,
            None,
            None,
        )
