"""Pruebas de aceptación automatizadas del CU04.

Los criterios humanos (cajera < 2 min, tesorería concilia en T+1, ningún pago
perdido) están en tests/acceptance/criterios_aceptacion.md.
"""

from __future__ import annotations

import time

import pytest

from src.domain.enums import CanalRecaudo, EstadoConciliacion, EstadoCuota

from tests.support import D, nuevos_sistema, preparar_credito, registrar_cliente


@pytest.mark.aceptacion
def test_cp_cu04_043_cajera_completa_pago_en_menos_de_dos_minutos():
    """CP-CU04-043 | RF19/RF20 | Aceptación: consulta y registro < 2 min."""
    sistema = nuevos_sistema()
    credito = preparar_credito(sistema)
    cuota = credito.cuotas_pendientes()[0]

    inicio = time.perf_counter()
    sistema.controlador_pago.identificar_cliente("1000000001")
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )
    duracion = time.perf_counter() - inicio

    assert duracion < 120
    assert pago.id_transaccion


@pytest.mark.aceptacion
def test_cp_cu04_044_pago_bloquea_recordatorios_y_entrega_comprobante():
    """CP-CU04-044 | RF17/RF18/RF22 | Aceptación: aviso provisional y comprobante."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = preparar_credito(sistema)
    cuota = credito.cuotas_pendientes()[0]

    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )

    assert pago.estado == EstadoConciliacion.EN_CONCILIACION
    assert sistema.notificador.comprobantes
    assert sistema.servicio_recordatorios.recordatorios_pendientes(
        credito, sistema.reloj.ahora()
    ) == []


@pytest.mark.aceptacion
def test_cp_cu04_045_pago_rechazado_no_se_pierde_y_es_trazable():
    """CP-CU04-045 | RF25/RF26 | Aceptación: rechazo reversible y trazable."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = preparar_credito(sistema)
    cuota = credito.cuotas_pendientes()[0]
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )

    sistema.controlador_pago.confirmar_conciliacion(pago, pago.monto_pagado, False)
    sistema.controlador_pago.revertir_pago(pago, "SOP-ACEPTA-01", True)

    assert sistema.pagos.buscar(pago.id_transaccion) is pago
    assert pago.estado == EstadoConciliacion.RECHAZADO
    assert pago.codigo_soporte == "SOP-ACEPTA-01"
    assert cuota.estado == EstadoCuota.ATRASADA
