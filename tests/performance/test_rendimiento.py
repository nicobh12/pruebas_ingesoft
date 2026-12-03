"""Pruebas de rendimiento y esfuerzo.

Los umbrales son los del consolidado (RNF01, RNF03, RNF07 y RNF10), medidos en
un entorno académico en memoria. No sustituyen una prueba de producción.
"""

from __future__ import annotations

import time
from decimal import Decimal

import pytest

from src.domain.enums import CanalRecaudo, EstadoSolicitud

from tests.support import (
    D,
    FECHA_BASE,
    cliente_directo,
    credito_directo,
    nuevos_sistema,
    solicitud_directa,
)


def _p95(muestras: list[float]) -> float:
    ordenadas = sorted(muestras)
    indice = max(0, int(round(0.95 * len(ordenadas))) - 1)
    return ordenadas[indice]


@pytest.mark.rendimiento
def test_cp_cu03_030_quinientas_evaluaciones_por_hora_sin_perdida():
    """CP-CU03-030 | RNF03/RNF01 | 500 evaluaciones/h: sin pérdida y p95 < 30 s."""
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)

    for indice in range(500):
        solicitud = solicitud_directa(
            numero=f"SOL-LOAD-{indice:04d}",
            documento=cliente.numero_documento,
            monto=D("1000000"),
            estado=EstadoSolicitud.ENVIADA,
        )
        solicitud.cliente = cliente
        sistema.solicitudes.guardar(solicitud)

    muestras: list[float] = []
    for indice in range(500):
        inicio = time.perf_counter()
        resultado = sistema.controlador_evaluacion.evaluar(
            f"SOL-LOAD-{indice:04d}"
        )
        muestras.append(time.perf_counter() - inicio)
        assert resultado.estado in {
            EstadoSolicitud.APROBADA,
            EstadoSolicitud.RECHAZADA,
        }

    assert len(muestras) == 500
    assert _p95(muestras) < 30.0


@pytest.mark.rendimiento
def test_cp_cu04_040_doscientas_consultas_de_cuota_p95_menor_a_tres_segundos():
    """CP-CU04-040 | RNF07 | 200 consultas por cédula: p95 < 3 s."""
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    for indice in range(200):
        credito = credito_directo(
            numero=f"CRE-CONS-{indice:04d}",
            monto=D("100000"),
            total_cuotas=1,
        )
        sistema.creditos.guardar(credito)

    muestras: list[float] = []
    for _ in range(200):
        inicio = time.perf_counter()
        dto = sistema.servicio_pago.consultar_cliente(cliente.numero_documento)
        muestras.append(time.perf_counter() - inicio)
        assert dto.creditos

    assert _p95(muestras) < 3.0


@pytest.mark.rendimiento
def test_cp_cu04_041_doscientos_registros_de_pago_p95_menor_a_tres_segundos():
    """CP-CU04-041 | RNF07 | 200 registros de pago: p95 < 3 s."""
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    creditos = []
    for indice in range(200):
        credito = credito_directo(
            numero=f"CRE-PAG-{indice:04d}",
            monto=D("100000"),
            total_cuotas=1,
        )
        sistema.creditos.guardar(credito)
        creditos.append(credito)

    muestras: list[float] = []
    for credito in creditos:
        cuota = credito.cuotas_pendientes()[0]
        inicio = time.perf_counter()
        pago = sistema.servicio_pago.registrar_pago(
            cliente.numero_documento,
            credito.numero,
            [cuota],
            cuota.valor_pendiente(),
            CanalRecaudo.EFECTIVO,
        )
        muestras.append(time.perf_counter() - inicio)
        assert pago.id_transaccion

    assert _p95(muestras) < 3.0


@pytest.mark.rendimiento
def test_cp_cu04_042_doscientos_comprobantes_p95_menor_a_treinta_segundos():
    """CP-CU04-042 | RNF10 | 200 comprobantes generados y enviados: p95 < 30 s."""
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    creditos = []
    for indice in range(200):
        credito = credito_directo(
            numero=f"CRE-COMP-{indice:04d}",
            monto=D("100000"),
            total_cuotas=1,
        )
        sistema.creditos.guardar(credito)
        creditos.append(credito)

    muestras: list[float] = []
    for credito in creditos:
        cuota = credito.cuotas_pendientes()[0]
        inicio = time.perf_counter()
        sistema.servicio_pago.registrar_pago(
            cliente.numero_documento,
            credito.numero,
            [cuota],
            cuota.valor_pendiente(),
            CanalRecaudo.EFECTIVO,
        )
        muestras.append(time.perf_counter() - inicio)

    assert len(sistema.comprobante.generados) == 200
    assert _p95(muestras) < 30.0
