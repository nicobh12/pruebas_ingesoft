"""Evaluador de riesgo: combina listas, central y scoring."""

from __future__ import annotations

from dataclasses import dataclass

from .configuracion import Configuracion
from .enums import DecisionEvaluacion
from .evaluacion import ReporteCentral, ResultadoListas
from .scoring import MotorScoring


@dataclass(frozen=True)
class ResultadoDecision:
    decision: DecisionEvaluacion
    puntaje: int = 0
    motivo: str = ""
    requiere_revision: bool = False


class EvaluadorRiesgo:
    def __init__(self, motor=None, config: Configuracion | None = None):
        self.motor = motor or MotorScoring()
        self.config = config or Configuracion()

    def decidir(
        self,
        solicitud,
        listas: ResultadoListas,
        reporte: ReporteCentral | None,
        central_disponible: bool,
    ) -> ResultadoDecision:
        """V(G) = 4: listas; timeout; puntaje bajo; aprobación."""
        if listas.coincidencia:
            return ResultadoDecision(
                decision=DecisionEvaluacion.RECHAZADA,
                puntaje=0,
                motivo="Coincidencia en listas restrictivas",
            )
        if not central_disponible:
            return ResultadoDecision(
                decision=DecisionEvaluacion.REVISION_MANUAL,
                puntaje=0,
                motivo="Central de riesgo no disponible",
                requiere_revision=True,
            )
        puntaje = self.motor.calcular(solicitud.cliente, solicitud, reporte)
        if puntaje < self.config.puntaje_minimo:
            return ResultadoDecision(
                decision=DecisionEvaluacion.RECHAZADA,
                puntaje=puntaje,
                motivo="Puntaje insuficiente",
            )
        return ResultadoDecision(
            decision=DecisionEvaluacion.APROBADA,
            puntaje=puntaje,
        )
