"""Motor de scoring determinista. La fórmula es un supuesto [VALIDAR]."""

from __future__ import annotations

from decimal import Decimal

from .evaluacion import ReporteCentral


class MotorScoring:
    """Fórmula simple y explicable:

    base 500 + ingreso (hasta 200) + historial (100)
    - moras (40 por mora, hasta 240) - endeudamiento (puntos porcentuales).
    """

    def calcular(self, cliente, solicitud, reporte: ReporteCentral | None) -> int:
        ingreso_score = min(
            200, int(Decimal(str(cliente.ingreso_mensual)) / Decimal("10000"))
        )
        historial = 100 if cliente.historial_positivo else 0
        moras = min(240, int(reporte.moras_12m) * 40) if reporte else 0
        deuda = int(Decimal(str(reporte.endeudamiento)) * 100) if reporte else 0
        puntaje = 500 + ingreso_score + historial - moras - deuda
        return max(0, min(1000, puntaje))
