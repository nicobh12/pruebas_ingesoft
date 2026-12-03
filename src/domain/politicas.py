"""Políticas de cupo (Strategy): la regla 3×/4× es intercambiable."""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal, ROUND_HALF_UP


class PoliticaCupo(ABC):
    def __init__(self, tope_absoluto: Decimal = Decimal("2000000")):
        self._tope = Decimal(str(tope_absoluto))

    @abstractmethod
    def multiplicador(self) -> int:
        raise NotImplementedError

    def tope_absoluto(self) -> Decimal:
        return self._tope

    def limite_por_ingreso(self, ingreso: Decimal) -> Decimal:
        return (Decimal(str(ingreso)) * self.multiplicador()).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )


class CupoEstandar(PoliticaCupo):
    def multiplicador(self) -> int:
        return 3


class CupoHistorialPositivo(PoliticaCupo):
    def multiplicador(self) -> int:
        return 4
