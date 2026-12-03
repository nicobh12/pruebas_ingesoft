"""Calculadora de amortización francesa. Servicio de dominio puro."""

from __future__ import annotations

import calendar
from datetime import date
from decimal import Decimal, ROUND_HALF_UP

from .cuota import Cuota
from .errores import DatosInvalidos


class CalculadoraAmortizacion:
    def calcular_cuota(
        self, monto: Decimal, tasa: Decimal, plazo: int
    ) -> Decimal:
        monto = Decimal(str(monto))
        tasa = Decimal(str(tasa))
        if monto <= 0 or plazo <= 0:
            raise DatosInvalidos("Monto y plazo deben ser positivos")
        if tasa == 0:
            return (monto / plazo).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        factor = (Decimal("1") + tasa) ** plazo
        cuota = monto * tasa * factor / (factor - Decimal("1"))
        return cuota.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def generar_cuotas(
        self,
        monto: Decimal,
        tasa: Decimal,
        plazo: int,
        fecha: date,
    ) -> list[Cuota]:
        cuota = self.calcular_cuota(monto, tasa, plazo)
        cuotas: list[Cuota] = []
        for numero in range(1, plazo + 1):
            cuotas.append(
                Cuota(
                    numero=numero,
                    valor=cuota,
                    fecha_vencimiento=self._sumar_meses(fecha, numero),
                )
            )
        return cuotas

    @staticmethod
    def _sumar_meses(fecha: date, meses: int) -> date:
        mes = fecha.month - 1 + meses
        anio = fecha.year + mes // 12
        mes = mes % 12 + 1
        dia = min(fecha.day, calendar.monthrange(anio, mes)[1])
        return date(anio, mes, dia)
