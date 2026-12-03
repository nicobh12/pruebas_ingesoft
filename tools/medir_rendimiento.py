"""Mide los percentiles usados en la validación de rendimiento (Fase 4).

No forma parte de la suite congelada: reutiliza los mismos escenarios de
``tests/performance/test_rendimiento.py`` y reporta p50, p95 y máximo en ms.
"""

from __future__ import annotations

import sys
import time
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.domain.enums import CanalRecaudo, EstadoSolicitud
from tests.support import (
    D,
    cliente_directo,
    credito_directo,
    nuevos_sistema,
    solicitud_directa,
)


def p95(muestras: list[float]) -> float:
    ordenadas = sorted(muestras)
    indice = max(0, int(round(0.95 * len(ordenadas))) - 1)
    return ordenadas[indice]


def p50(muestras: list[float]) -> float:
    ordenadas = sorted(muestras)
    return ordenadas[len(ordenadas) // 2]


def _resumen(nombre: str, muestras: list[float], umbral: float) -> str:
    return (
        f"{nombre:<34} {p50(muestras) * 1000:8.2f} "
        f"{p95(muestras) * 1000:8.2f} {max(muestras) * 1000:8.2f} "
        f"{umbral:>8.1f} {'OK' if p95(muestras) < umbral else 'FALLA'}"
    )


def evaluaciones() -> list[float]:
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
        sistema.controlador_evaluacion.evaluar(f"SOL-LOAD-{indice:04d}")
        muestras.append(time.perf_counter() - inicio)
    return muestras


def consultas() -> list[float]:
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    for indice in range(200):
        sistema.creditos.guardar(
            credito_directo(
                numero=f"CRE-CONS-{indice:04d}",
                monto=Decimal("100000"),
                total_cuotas=1,
            )
        )

    muestras: list[float] = []
    for _ in range(200):
        inicio = time.perf_counter()
        sistema.servicio_pago.consultar_cliente(cliente.numero_documento)
        muestras.append(time.perf_counter() - inicio)
    return muestras


def _pagos(cantidad: int) -> tuple[list[float], int]:
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    creditos = []
    for indice in range(cantidad):
        credito = credito_directo(
            numero=f"CRE-PAG-{indice:04d}",
            monto=Decimal("100000"),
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
    return muestras, len(sistema.comprobante.generados)


def main() -> None:
    medidas = [
        ("500 evaluaciones (RNF03/RNF01)", evaluaciones(), 30.0),
        ("200 consultas (RNF07)", consultas(), 3.0),
        ("200 registros de pago (RNF07)", _pagos(200)[0], 3.0),
        ("200 comprobantes (RNF10)", _pagos(200)[0], 30.0),
    ]

    print(
        f"{'Escenario':<34} {'p50 ms':>8} {'p95 ms':>8} "
        f"{'max ms':>8} {'umbral s':>8} Estado"
    )
    print("-" * 82)
    for nombre, muestras, umbral in medidas:
        print(_resumen(nombre, muestras, umbral))


if __name__ == "__main__":
    main()
