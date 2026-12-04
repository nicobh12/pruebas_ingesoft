"""Ampliaciones post-construcción de sistema para CU04."""

from __future__ import annotations

from src.domain.enums import (
    CanalRecaudo,
    EstadoConciliacion,
    EstadoCuota,
)

from tests.support import D, credito_directo, nuevos_sistema, registrar_cliente


def test_cp_post_029_system_cu04_pago_multicuota_confirmado_actualiza_saldo():
    """CP-POST-029 | RF18/RF19/RF21 | Registro y conciliación integrada multicuota."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    credito = credito_directo(
        documento=cliente.numero_documento,
        monto=D("900000"),
        total_cuotas=3,
    )
    sistema.creditos.guardar(credito)

    cliente_pago = sistema.controlador_pago.identificar_cliente(
        cliente.numero_documento
    )
    credito_pago = sistema.controlador_pago.seleccionar_credito(
        cliente.numero_documento, credito.numero
    )
    cuotas = credito_pago.cuotas_pendientes()[:2]
    monto_pago = sum(
        (cuota.valor_pendiente() for cuota in cuotas), D("0")
    )
    saldo_inicial = credito.saldo_pendiente

    pago = sistema.controlador_pago.registrar_pago(
        cliente.numero_documento,
        credito.numero,
        cuotas,
        monto_pago,
        CanalRecaudo.EFECTIVO,
    )

    assert cliente_pago.creditos[0].numero == credito.numero
    assert pago.estado == EstadoConciliacion.EN_CONCILIACION
    assert pago.distribucion_pendiente is True
    assert sistema.pagos.buscar(pago.id_transaccion) is pago
    assert all(cuota.estado == EstadoCuota.EN_VERIFICACION for cuota in cuotas)
    assert sistema.notificador.comprobantes[-1]["pago_id"] == pago.id_transaccion
    assert "PagoRegistrado" in sistema.eventos.tipos

    confirmado = sistema.controlador_pago.confirmar_conciliacion(
        pago, pago.monto_pagado, True
    )

    assert confirmado.estado == EstadoConciliacion.CONFIRMADO
    assert all(cuota.estado == EstadoCuota.PAGADA for cuota in cuotas)
    assert credito.cuotas[2].estado == EstadoCuota.VIGENTE
    assert credito.saldo_pendiente == saldo_inicial - monto_pago
    assert sistema.pagos.buscar(pago.id_transaccion).estado == EstadoConciliacion.CONFIRMADO
    assert sistema.notificador.confirmaciones[-1]["pago_id"] == pago.id_transaccion
    assert any(
        evento.tipo == "CONCILIACION"
        and evento.resultado == EstadoConciliacion.CONFIRMADO.value
        for evento in sistema.bitacora.listar()
    )
