"""Parámetros del sistema. Los valores ambiguos están marcados [VALIDAR]."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class Configuracion:
    tope_monto: Decimal = Decimal("2000000")
    puntaje_minimo: int = 600
    tasa_mensual: Decimal = Decimal("0.02")
    umbral_pagado: Decimal = Decimal("0.80")
    horas_borrador: int = 72
    max_intentos_kyc: int = 3
    dias_conciliacion: int = 1
    timeout_central_seg: int = 10
    analista_default: str = "ANALISTA-01"

    def __post_init__(self) -> None:
        self.tope_monto = Decimal(str(self.tope_monto))
        self.tasa_mensual = Decimal(str(self.tasa_mensual))
        self.umbral_pagado = Decimal(str(self.umbral_pagado))
