"""Simulador de crédito: cuota, total y explicación de la tasa."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP

from .calculadora import CalculadoraAmortizacion
from .configuracion import Configuracion
from .politicas import PoliticaCupo


@dataclass(frozen=True)
class SimulacionCredito:
    monto: Decimal
    plazo_meses: int
    cuota_mensual: Decimal
    total_a_pagar: Decimal
    tasa_mensual: Decimal
    tasa_efectiva_anual: Decimal
    explicacion_tasa: str
    monto_maximo: Decimal
    ajustado: bool = False
    mensaje_ajuste: str = ""


class SimuladorCredito:
    def __init__(
        self,
        calculadora: CalculadoraAmortizacion | None = None,
        config: Configuracion | None = None,
    ):
        self.calculadora = calculadora or CalculadoraAmortizacion()
        self.config = config or Configuracion()

    def simular(
        self,
        monto: Decimal,
        plazo: int,
        cliente,
        politica: PoliticaCupo,
    ) -> SimulacionCredito:
        monto = Decimal(str(monto))
        maximo = cliente.calcular_monto_maximo(politica)
        ajustado = monto > maximo
        mensaje = ""
        if ajustado:
            monto = maximo
            mensaje = "El monto se ajustó al máximo autorizado."
        tasa = self.config.tasa_mensual
        cuota = self.calculadora.calcular_cuota(monto, tasa, plazo)
        total = (cuota * plazo).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        tasa_ea = ((Decimal("1") + tasa) ** 12 - Decimal("1")).quantize(
            Decimal("0.0001"), rounding=ROUND_HALF_UP
        )
        explicacion = (
            f"Tasa de interés: {(tasa * 100):.2f}% mensual "
            f"({(tasa_ea * 100):.2f}% E.A.). La cuota incluye capital e intereses."
        )
        return SimulacionCredito(
            monto=monto,
            plazo_meses=plazo,
            cuota_mensual=cuota,
            total_a_pagar=total,
            tasa_mensual=tasa,
            tasa_efectiva_anual=tasa_ea,
            explicacion_tasa=explicacion,
            monto_maximo=maximo,
            ajustado=ajustado,
            mensaje_ajuste=mensaje,
        )
