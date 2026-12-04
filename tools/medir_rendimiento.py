"""Mide escenarios de rendimiento secuenciales en el sistema en memoria.

Las mediciones son post-construcción y no representan infraestructura productiva.
"""

from __future__ import annotations

import math
import platform
import sys
import time
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Callable, TypeVar

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.domain.cuota import Cuota
from src.domain.enums import CanalRecaudo, EstadoSolicitud
from src.domain.pago import Pago
from tests.support import (
    D,
    FECHA_BASE,
    cliente_directo,
    credito_directo,
    nuevos_sistema,
    solicitud_directa,
)

T = TypeVar("T")


@dataclass(frozen=True)
class MedicionEscenario:
    nombre: str
    operaciones_iniciadas: int
    operaciones_completadas: int
    operaciones_fallidas: int
    tiempo_total_s: float
    latencias_s: tuple[float, ...]
    concurrencia: int
    umbral_p95_s: float
    errores: tuple[str, ...]

    @property
    def tasa_procesamiento(self) -> float:
        return self.operaciones_completadas / self.tiempo_total_s

    @property
    def latencia_media_s(self) -> float:
        return sum(self.latencias_s) / len(self.latencias_s)

    @property
    def latencia_p95_s(self) -> float:
        return p95(list(self.latencias_s))

    @property
    def latencia_maxima_s(self) -> float:
        return max(self.latencias_s)

    @property
    def cumple(self) -> bool:
        return (
            self.operaciones_fallidas == 0
            and self.operaciones_completadas == self.operaciones_iniciadas
            and self.latencia_p95_s < self.umbral_p95_s
        )


def p95(muestras: list[float]) -> float:
    """Calcula el percentil de rango más próximo, con posición ceil(0.95*n)."""
    if not muestras:
        raise ValueError("Se requiere al menos una muestra para calcular P95")
    ordenadas = sorted(muestras)
    posicion = math.ceil(0.95 * len(ordenadas))
    return ordenadas[posicion - 1]


def medir_operaciones(
    nombre: str,
    cantidad: int,
    operacion: Callable[[int], T],
    validar: Callable[[T], None],
    umbral_p95_s: float,
    concurrencia: int = 1,
) -> MedicionEscenario:
    """Ejecuta y contabiliza un lote; los fallos quedan visibles en el resultado."""
    if cantidad < 1:
        raise ValueError("La cantidad de operaciones debe ser positiva")
    if umbral_p95_s <= 0:
        raise ValueError("El umbral P95 debe ser positivo")
    if concurrencia != 1:
        raise ValueError("Este arnés solo admite ejecución secuencial")

    iniciadas = 0
    completadas = 0
    errores: list[str] = []
    latencias: list[float] = []
    inicio_total = time.perf_counter()

    for indice in range(cantidad):
        iniciadas += 1
        inicio_operacion = time.perf_counter()
        try:
            resultado = operacion(indice)
            validar(resultado)
        except Exception as error:
            errores.append(
                f"operacion {indice + 1}: {type(error).__name__}: {error}"
            )
        else:
            completadas += 1
        finally:
            latencias.append(time.perf_counter() - inicio_operacion)

    tiempo_total = time.perf_counter() - inicio_total
    if tiempo_total <= 0:
        raise RuntimeError("El reloj monotónico no produjo una duración positiva")

    return MedicionEscenario(
        nombre=nombre,
        operaciones_iniciadas=iniciadas,
        operaciones_completadas=completadas,
        operaciones_fallidas=iniciadas - completadas,
        tiempo_total_s=tiempo_total,
        latencias_s=tuple(latencias),
        concurrencia=concurrencia,
        umbral_p95_s=umbral_p95_s,
        errores=tuple(errores),
    )


def _validar_evaluacion(resultado) -> None:
    if resultado.estado not in {
        EstadoSolicitud.APROBADA,
        EstadoSolicitud.RECHAZADA,
    }:
        raise AssertionError(f"Estado final inesperado: {resultado.estado}")
    if resultado.notificado is not True:
        raise AssertionError("La decisión no produjo la notificación simulada")


def evaluaciones(cantidad: int = 500) -> MedicionEscenario:
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    for indice in range(cantidad):
        solicitud = solicitud_directa(
            numero=f"SOL-LOAD-{indice:04d}",
            documento=cliente.numero_documento,
            monto=D("1000000"),
            estado=EstadoSolicitud.ENVIADA,
        )
        solicitud.cliente = cliente
        sistema.solicitudes.guardar(solicitud)

    return medir_operaciones(
        "Evaluar + notificar (RNF01/RNF03)",
        cantidad,
        lambda indice: sistema.controlador_evaluacion.evaluar(
            f"SOL-LOAD-{indice:04d}"
        ),
        _validar_evaluacion,
        30.0,
    )


def consultas(cantidad: int = 200) -> MedicionEscenario:
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    sistema.clientes.guardar(cliente)
    for indice in range(cantidad):
        sistema.creditos.guardar(
            credito_directo(
                numero=f"CRE-CONS-{indice:04d}",
                monto=Decimal("100000"),
                total_cuotas=1,
            )
        )

    def validar_consulta(dto) -> None:
        if not dto.creditos:
            raise AssertionError("La consulta no devolvio creditos")

    return medir_operaciones(
        "Consultar creditos (RNF07)",
        cantidad,
        lambda _indice: sistema.servicio_pago.consultar_cliente(
            cliente.numero_documento
        ),
        validar_consulta,
        3.0,
    )


def registros_pago(cantidad: int = 200) -> MedicionEscenario:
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

    def registrar(indice: int):
        credito = creditos[indice]
        cuota = credito.cuotas_pendientes()[0]
        return sistema.servicio_pago.registrar_pago(
            cliente.numero_documento,
            credito.numero,
            [cuota],
            cuota.valor_pendiente(),
            CanalRecaudo.EFECTIVO,
        )

    def validar_pago(pago) -> None:
        if not pago.id_transaccion:
            raise AssertionError("El pago no tiene identificador de transacción")

    medicion = medir_operaciones(
        "Registrar pago (RNF07)",
        cantidad,
        registrar,
        validar_pago,
        3.0,
    )
    if len(sistema.comprobante.generados) != medicion.operaciones_completadas:
        raise RuntimeError("La cantidad de comprobantes no coincide con pagos")
    return medicion


def generar_comprobantes(cantidad: int = 200) -> MedicionEscenario:
    sistema = nuevos_sistema()
    cliente = cliente_directo()
    pagos = [
        Pago(
            id_transaccion=f"LOAD-{indice:04d}",
            credito_numero=f"CRE-COMP-{indice:04d}",
            documento_cliente=cliente.numero_documento,
            monto_pagado=Decimal("100000"),
            fecha_pago=FECHA_BASE,
            canal=CanalRecaudo.EFECTIVO,
            cuotas=[
                Cuota(
                    numero=1,
                    valor=Decimal("100000"),
                    fecha_vencimiento=date(2026, 2, 1),
                )
            ],
        )
        for indice in range(cantidad)
    ]

    def generar(indice: int):
        pago = pagos[indice]
        return sistema.comprobante.generar(pago, cliente), pago.id_transaccion

    def validar_comprobante(resultado) -> None:
        comprobante, id_pago = resultado
        if comprobante.pago_id != id_pago or not comprobante.contenido:
            raise AssertionError("Comprobante sin referencia o contenido")

    medicion = medir_operaciones(
        "Generar comprobante (RNF10)",
        cantidad,
        generar,
        validar_comprobante,
        30.0,
    )
    if len(sistema.comprobante.generados) != medicion.operaciones_completadas:
        raise RuntimeError("La cantidad de comprobantes generados no coincide")
    return medicion


def _imprimir(mediciones: list[MedicionEscenario]) -> None:
    print(
        "Entorno: "
        f"{platform.platform()} | Python {platform.python_version()} | "
        f"CPU {platform.processor() or 'no reportada'}"
    )
    print(
        "Persistencia/adaptadores: memoria | Red/BD: no | "
        "Llegadas: secuenciales sin espera | Concurrencia: 1 | Calentamiento: no"
    )
    print(
        f"{'Escenario':<34} {'n':>4} {'OK':>4} {'fallos':>6} "
        f"{'total s':>9} {'ops/s':>10} {'media ms':>10} {'P95 ms':>10} "
        f"{'max ms':>10} {'umbral s':>9} Estado"
    )
    print("-" * 130)
    for medicion in mediciones:
        estado = "OK local" if medicion.cumple else "FALLA"
        print(
            f"{medicion.nombre:<34} "
            f"{medicion.operaciones_iniciadas:>4} "
            f"{medicion.operaciones_completadas:>4} "
            f"{medicion.operaciones_fallidas:>6} "
            f"{medicion.tiempo_total_s:>9.4f} "
            f"{medicion.tasa_procesamiento:>10.2f} "
            f"{medicion.latencia_media_s * 1000:>10.3f} "
            f"{medicion.latencia_p95_s * 1000:>10.3f} "
            f"{medicion.latencia_maxima_s * 1000:>10.3f} "
            f"{medicion.umbral_p95_s:>9.1f} {estado}"
        )
        for error in medicion.errores:
            print(f"  FALLO: {error}")


def main() -> int:
    mediciones = [
        evaluaciones(),
        consultas(),
        registros_pago(),
        generar_comprobantes(),
    ]
    _imprimir(mediciones)
    return 0 if all(medicion.cumple for medicion in mediciones) else 1


if __name__ == "__main__":
    raise SystemExit(main())
