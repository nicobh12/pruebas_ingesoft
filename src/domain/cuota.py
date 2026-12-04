"""Cuota: obligación periódica de la tabla de amortización."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Optional

from .enums import EstadoCuota
from .errores import DatosInvalidos


@dataclass
class Cuota:
    """Cuota con abono a capital; el calculador lo informa explícitamente."""

    numero: int
    valor: Decimal
    fecha_vencimiento: date
    estado: EstadoCuota = EstadoCuota.VIGENTE
    codigo_soporte: Optional[str] = None
    abono_capital: Optional[Decimal] = None

    def __post_init__(self) -> None:
        self.valor = Decimal(str(self.valor))
        if self.abono_capital is None:
            self.abono_capital = self.valor
        else:
            self.abono_capital = Decimal(str(self.abono_capital))
        if self.numero < 1 or self.valor <= 0:
            raise DatosInvalidos("Número y valor de cuota deben ser positivos")
        if self.abono_capital <= 0 or self.abono_capital > self.valor:
            raise DatosInvalidos(
                "El abono a capital debe ser positivo y no superar el valor de cuota"
            )

    def valor_pendiente(self) -> Decimal:
        """Information Expert: la cuota sabe si su valor sigue pendiente.

        V(G) = 2: una sola decisión (PAGADA o no).
        """
        if self.estado == EstadoCuota.PAGADA:
            return Decimal("0")
        return self.valor

    def dias_atraso(self, fecha: date | datetime) -> int:
        if isinstance(fecha, datetime):
            fecha = fecha.date()
        return max(0, (fecha - self.fecha_vencimiento).days)

    def marcar_en_verificacion(self) -> None:
        self.estado = EstadoCuota.EN_VERIFICACION

    def marcar_pagada(self) -> None:
        self.estado = EstadoCuota.PAGADA

    def marcar_atrasada(self) -> None:
        self.estado = EstadoCuota.ATRASADA

    def marcar_en_cobranza(self) -> None:
        self.estado = EstadoCuota.EN_COBRANZA

    def marcar_pago_rechazado(self) -> None:
        self.estado = EstadoCuota.PAGO_RECHAZADO

    def revertir_a_atrasada(self, codigo_soporte: Optional[str] = None) -> None:
        self.estado = EstadoCuota.ATRASADA
        self.codigo_soporte = codigo_soporte
