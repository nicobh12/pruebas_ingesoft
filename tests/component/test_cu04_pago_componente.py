"""Pruebas de componente del CU04 — Pagar cuota.

Trazabilidad: RF06, RF17, RF18, RF19, RF20, RF21, RF22, RF23, RF24, RF25 y RF26.
"""

from __future__ import annotations

from datetime import date

import pytest

from src.domain.credito import Credito
from src.domain.cuota import Cuota
from src.domain.enums import (
    CanalRecaudo,
    EstadoConciliacion,
    EstadoCredito,
    EstadoCuota,
)
from src.domain.errores import ReversionNoAutorizada

from tests.support import (
    D,
    FECHA_BASE,
    credito_directo,
    nuevos_sistema,
    registrar_cliente,
)


def _sistema_con_credito(total_cuotas: int = 2):
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    credito = credito_directo(
        numero="CRE-0001", monto=D("1000000"), total_cuotas=total_cuotas
    )
    sistema.creditos.guardar(credito)
    return sistema, credito


def _registrar_pago(sistema, credito, cuotas, monto=None):
    monto = monto or sum((c.valor_pendiente() for c in cuotas), D("0"))
    return sistema.servicio_pago.registrar_pago(
        "1000000001",
        credito.numero,
        cuotas,
        monto,
        CanalRecaudo.EFECTIVO,
    )


def test_cp_cu04_019_consulta_por_cedula_devuelve_el_credito_activo():
    """CP-CU04-019 | RF20 | Consulta: cliente, crédito y cuota pendiente."""
    sistema, credito = _sistema_con_credito()

    dto = sistema.servicio_pago.consultar_cliente("1000000001")

    assert dto.documento == "1000000001"
    assert len(dto.creditos) == 1
    assert dto.creditos[0].numero == credito.numero
    assert dto.creditos[0].cuotas_pendientes


def test_cp_cu04_020_consulta_sin_credito_activo_devuelve_lista_vacia():
    """CP-CU04-020 | RF23 | Sin crédito activo no hay cuotas para pagar."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    dto = sistema.servicio_pago.consultar_cliente("1000000001")

    assert dto.creditos == []


def test_cp_cu04_021_consulta_con_varios_creditos_los_expone_para_elegir():
    """CP-CU04-021 | RF24 | Varios créditos: el DTO permite seleccionar."""
    sistema, primero = _sistema_con_credito()
    segundo = credito_directo(numero="CRE-0002", monto=D("600000"), total_cuotas=2)
    sistema.creditos.guardar(segundo)

    dto = sistema.servicio_pago.consultar_cliente("1000000001")

    assert {credito.numero for credito in dto.creditos} == {
        "CRE-0001",
        "CRE-0002",
    }


def test_cp_cu04_022_pago_queda_persistido_al_retornar():
    """CP-CU04-022 | RF19 | Registro síncrono: el pago ya está en el repositorio."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]

    pago = _registrar_pago(sistema, credito, [cuota])

    assert sistema.pagos.buscar(pago.id_transaccion) is pago
    assert pago.estado == EstadoConciliacion.EN_CONCILIACION


def test_cp_cu04_023_pago_genera_comprobante_y_confirmacion_provisional():
    """CP-CU04-023 | RF18/RF22/RNF10 | Comprobante emitido y aviso provisional."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]

    pago = _registrar_pago(sistema, credito, [cuota])

    assert pago.estado == EstadoConciliacion.EN_CONCILIACION
    assert sistema.comprobante.generados
    assert sistema.notificador.comprobantes
    assert sistema.notificador.comprobantes[-1]["pago_id"] == pago.id_transaccion


def test_cp_cu04_024_dos_cuotas_en_un_pago_quedan_con_distribucion_pendiente():
    """CP-CU04-024 | RF21 | Un Pago para dos cuotas; no se distribuye aún."""
    sistema, credito = _sistema_con_credito(total_cuotas=2)
    cuotas = credito.cuotas_pendientes()

    pago = _registrar_pago(sistema, credito, cuotas, D("1000000"))

    assert pago.distribucion_pendiente is True
    assert len(pago.cuotas) == 2
    assert all(cuota.estado == EstadoCuota.EN_VERIFICACION for cuota in cuotas)
    assert len(sistema.pagos.listar()) == 1


def test_cp_cu04_025_recordatorios_bloqueados_mientras_hay_pago_en_conciliacion():
    """CP-CU04-025 | RF17 | Pago EN_CONCILIACION: no se recuerda mora."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    _registrar_pago(sistema, credito, [cuota])

    recordatorios = sistema.servicio_recordatorios.recordatorios_pendientes(
        credito, FECHA_BASE
    )

    assert recordatorios == []


def _credito_con_vencimiento(dias_atraso: int):
    vencimiento = date(2026, 1, 15 - dias_atraso)
    cuota = Cuota(
        numero=1,
        valor=D("500000"),
        fecha_vencimiento=vencimiento,
        estado=EstadoCuota.VIGENTE,
    )
    return Credito(
        numero="CRE-MORA",
        documento_cliente="1000000001",
        monto_aprobado=D("500000"),
        tasa_mensual=D("0.02"),
        fecha_desembolso=date(2026, 1, 1),
        cuotas=[cuota],
        estado=EstadoCredito.ACTIVO,
    )


def test_cp_cu04_026_mora_de_tres_dias_genera_recordatorio():
    """CP-CU04-026 | RF06 | 3 días de atraso → recordatorio."""
    sistema = nuevos_sistema()
    credito = _credito_con_vencimiento(3)

    recordatorios = sistema.servicio_recordatorios.recordatorios_pendientes(
        credito, FECHA_BASE
    )

    assert len(recordatorios) == 1
    assert recordatorios[0].tipo == "RECORDATORIO"


def test_cp_cu04_027_mora_de_siete_dias_pasa_a_cobranza():
    """CP-CU04-027 | RF06 | 7 días de atraso → cobranza."""
    sistema = nuevos_sistema()
    credito = _credito_con_vencimiento(7)

    recordatorios = sistema.servicio_recordatorios.recordatorios_pendientes(
        credito, FECHA_BASE
    )

    assert len(recordatorios) == 1
    assert recordatorios[0].tipo == "COBRANZA"


def test_cp_cu04_028_conciliacion_exitosa_actualiza_saldo_y_notifica():
    """CP-CU04-028 | RF18 | Conciliación OK: PAGADA, saldo baja y aviso final."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    pago = _registrar_pago(sistema, credito, [cuota])
    saldo_antes = credito.saldo_pendiente

    confirmado = sistema.servicio_conciliacion.confirmar(
        pago, pago.monto_pagado, True
    )

    assert confirmado.estado == EstadoConciliacion.CONFIRMADO
    assert cuota.estado == EstadoCuota.PAGADA
    assert credito.saldo_pendiente < saldo_antes
    assert sistema.notificador.confirmaciones


def test_cp_cu04_029_conciliacion_fallida_rechaza_pago_y_cuotas():
    """CP-CU04-029 | RF18/RF25 | Fondos incompletos: pago y cuota rechazados."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    pago = _registrar_pago(sistema, credito, [cuota])

    rechazado = sistema.servicio_conciliacion.confirmar(
        pago, pago.monto_pagado, False
    )

    assert rechazado.estado == EstadoConciliacion.RECHAZADO
    assert cuota.estado == EstadoCuota.PAGO_RECHAZADO
    assert sistema.notificador.rechazos


def test_cp_cu04_030_reversion_autorizada_devuelve_cuota_a_atrasada():
    """CP-CU04-030 | RF25 | Reversión autorizada: cuota ATRASADA y soporte."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    pago = _registrar_pago(sistema, credito, [cuota])
    sistema.servicio_conciliacion.confirmar(pago, pago.monto_pagado, False)

    revertido = sistema.servicio_conciliacion.revertir(
        pago, "SOP-001", True
    )

    assert revertido.estado == EstadoConciliacion.RECHAZADO
    assert cuota.estado == EstadoCuota.ATRASADA
    assert revertido.codigo_soporte == "SOP-001"
    assert any(
        evento.tipo == "REVERSION" for evento in sistema.bitacora.listar()
    )


def test_cp_cu04_031_reversion_sin_autorizacion_es_rechazada():
    """CP-CU04-031 | RF25 | Sin autorización de Cobranzas no hay reversión."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    pago = _registrar_pago(sistema, credito, [cuota])
    sistema.servicio_conciliacion.confirmar(pago, pago.monto_pagado, False)

    with pytest.raises(ReversionNoAutorizada):
        sistema.servicio_conciliacion.revertir(pago, "SOP-002", False)

    assert cuota.estado == EstadoCuota.PAGO_RECHAZADO


def test_cp_cu04_032_escalacion_tras_un_dia_habil_sin_conciliar():
    """CP-CU04-032 | RF26/RNF11 | T+1: escalado, aviso y evento de auditoría."""
    sistema, credito = _sistema_con_credito()
    cuota = credito.cuotas_pendientes()[0]
    pago = _registrar_pago(sistema, credito, [cuota])

    assert sistema.servicio_conciliacion.escalar_si_tardio(pago) is False

    sistema.reloj.avanzar(dias=1)

    assert sistema.servicio_conciliacion.escalar_si_tardio(pago) is True
    assert pago.escalado is True
    assert sistema.notificador.escalaciones
    assert any(
        evento.tipo == "ESCALACION" for evento in sistema.bitacora.listar()
    )
