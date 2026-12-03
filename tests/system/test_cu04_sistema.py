"""Pruebas de sistema del CU04 — Pagar cuota.

Trazabilidad: RF18, RF19, RF20, RF21, RF23, RF24, RF25 y RF26.
"""

from __future__ import annotations

import pytest

from src.domain.enums import CanalRecaudo, EstadoConciliacion, EstadoCuota
from src.domain.errores import SinCreditoActivo

from tests.support import (
    D,
    credito_directo,
    nuevos_sistema,
    preparar_credito,
    registrar_cliente,
)


def test_cp_cu04_033_flujo_completo_de_pago_por_controlador():
    """CP-CU04-033 | CU04/RF19/RF20 | Identificar, registrar y persistir el pago."""
    sistema = nuevos_sistema()
    credito = preparar_credito(sistema)
    cuota = credito.cuotas_pendientes()[0]

    dto = sistema.controlador_pago.identificar_cliente("1000000001")
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )

    assert dto.creditos[0].numero == credito.numero
    assert pago.estado == EstadoConciliacion.EN_CONCILIACION
    assert sistema.pagos.buscar(pago.id_transaccion) is pago


def test_cp_cu04_034_controlador_informa_si_no_hay_credito_activo():
    """CP-CU04-034 | RF23 | Cajera: cédula sin crédito activo no permite pagar."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    with pytest.raises(SinCreditoActivo):
        sistema.controlador_pago.identificar_cliente("1000000001")


def test_cp_cu04_035_controlador_permite_elegir_entre_varios_creditos():
    """CP-CU04-035 | RF24 | Varios créditos: selección explícita por número."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    primero = credito_directo(numero="CRE-0001", monto=D("1000000"), total_cuotas=2)
    segundo = credito_directo(numero="CRE-0002", monto=D("800000"), total_cuotas=2)
    sistema.creditos.guardar(primero)
    sistema.creditos.guardar(segundo)

    dto = sistema.controlador_pago.identificar_cliente("1000000001")
    elegido = sistema.controlador_pago.seleccionar_credito("1000000001", "CRE-0002")

    assert {credito.numero for credito in dto.creditos} == {"CRE-0001", "CRE-0002"}
    assert elegido.numero == "CRE-0002"


def test_cp_cu04_036_pago_de_dos_cuotas_desde_controlador():
    """CP-CU04-036 | RF21 | Controlador: un pago, dos cuotas, distribución pendiente."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = credito_directo(numero="CRE-0001", monto=D("1000000"), total_cuotas=2)
    sistema.creditos.guardar(credito)
    cuotas = credito.cuotas_pendientes()
    total = sum((cuota.valor_pendiente() for cuota in cuotas), D("0"))

    pago = sistema.controlador_pago.registrar_pago(
        "1000000001", credito.numero, cuotas, total, CanalRecaudo.EFECTIVO
    )

    assert pago.distribucion_pendiente is True
    assert all(cuota.estado == EstadoCuota.EN_VERIFICACION for cuota in cuotas)


def test_cp_cu04_037_conciliacion_exitosa_por_controlador():
    """CP-CU04-037 | RF18 | Controlador: confirmación definitiva y saldo actualizado."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = credito_directo(numero="CRE-0001", monto=D("1000000"), total_cuotas=2)
    sistema.creditos.guardar(credito)
    cuota = credito.cuotas_pendientes()[0]
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )

    confirmado = sistema.controlador_pago.confirmar_conciliacion(
        pago, pago.monto_pagado, True
    )

    assert confirmado.estado == EstadoConciliacion.CONFIRMADO
    assert cuota.estado == EstadoCuota.PAGADA


def test_cp_cu04_038_reversion_por_controlador():
    """CP-CU04-038 | RF25 | Controlador: pago rechazado vuelve a ATRASADA."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = credito_directo(numero="CRE-0001", monto=D("1000000"), total_cuotas=2)
    sistema.creditos.guardar(credito)
    cuota = credito.cuotas_pendientes()[0]
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )
    sistema.controlador_pago.confirmar_conciliacion(pago, pago.monto_pagado, False)

    revertido = sistema.controlador_pago.revertir_pago(pago, "SOP-100", True)

    assert revertido.estado == EstadoConciliacion.RECHAZADO
    assert cuota.estado == EstadoCuota.ATRASADA


def test_cp_cu04_039_escalacion_por_controlador():
    """CP-CU04-039 | RF26 | Controlador: escalado tras un día hábil."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = credito_directo(numero="CRE-0001", monto=D("1000000"), total_cuotas=2)
    sistema.creditos.guardar(credito)
    cuota = credito.cuotas_pendientes()[0]
    pago = sistema.controlador_pago.registrar_pago(
        "1000000001",
        credito.numero,
        [cuota],
        cuota.valor_pendiente(),
        CanalRecaudo.EFECTIVO,
    )

    sistema.reloj.avanzar(dias=1)

    assert sistema.controlador_pago.escalar_conciliacion(pago) is True
    assert pago.escalado is True
