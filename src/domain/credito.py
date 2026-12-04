"""Crédito: obligación creada tras la aprobación y el desembolso."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from .cuota import Cuota
from .enums import EstadoCredito, EstadoCuota


@dataclass
class Credito:
    numero: str
    documento_cliente: str
    monto_aprobado: Decimal
    tasa_mensual: Decimal
    fecha_desembolso: date
    cuotas: list[Cuota] = field(default_factory=list)
    estado: EstadoCredito = EstadoCredito.ACTIVO

    def __post_init__(self) -> None:
        self.monto_aprobado = Decimal(str(self.monto_aprobado))
        self.tasa_mensual = Decimal(str(self.tasa_mensual))

    @property
    def saldo_pendiente(self) -> Decimal:
        """Information Expert: el crédito suma el valor pendiente de sus cuotas."""
        return sum(
            (cuota.valor_pendiente() for cuota in self.cuotas),
            Decimal("0"),
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    @property
    def capital_amortizado(self) -> Decimal:
        return sum(
            (
                cuota.abono_capital
                for cuota in self.cuotas
                if cuota.estado == EstadoCuota.PAGADA
            ),
            Decimal("0"),
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def porcentaje_pagado(self) -> Decimal:
        if self.monto_aprobado <= 0:
            return Decimal("0.00")
        return self.capital_amortizado / self.monto_aprobado

    def alcanza_porcentaje_pagado(self, umbral: Decimal) -> bool:
        if self.monto_aprobado <= 0:
            return False
        return self.capital_amortizado >= (
            self.monto_aprobado * Decimal(str(umbral))
        )

    def esta_activo(self) -> bool:
        return self.estado == EstadoCredito.ACTIVO and any(
            cuota.estado != EstadoCuota.PAGADA for cuota in self.cuotas
        )

    def cuotas_pendientes(self) -> list[Cuota]:
        return [cuota for cuota in self.cuotas if cuota.estado != EstadoCuota.PAGADA]

    def siguiente_cuota(self) -> Optional[Cuota]:
        pendientes = self.cuotas_pendientes()
        return pendientes[0] if pendientes else None
