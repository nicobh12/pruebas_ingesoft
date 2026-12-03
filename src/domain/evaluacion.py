"""Evaluación, reporte de central y resultado de listas restrictivas."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal

from .enums import DecisionEvaluacion
from .errores import DatosInvalidos, MotivoRechazoRequerido


@dataclass
class Evaluacion:
    puntaje: int
    decision: DecisionEvaluacion
    motivo_rechazo: str
    fecha_decision: datetime
    origen: str = "AUTOMATICO"

    def __post_init__(self) -> None:
        if not isinstance(self.puntaje, int) or not 0 <= self.puntaje <= 1000:
            raise DatosInvalidos("El puntaje debe ser un entero entre 0 y 1000")
        if self.decision == DecisionEvaluacion.RECHAZADA:
            if not self.motivo_rechazo or not self.motivo_rechazo.strip():
                raise MotivoRechazoRequerido(
                    "Todo rechazo debe registrar un motivo específico"
                )


@dataclass(frozen=True)
class ResultadoListas:
    coincidencia: bool
    listas: tuple[str, ...] = ()


@dataclass(frozen=True)
class ReporteCentral:
    puntaje: int = 0
    moras_12m: int = 0
    endeudamiento: Decimal = Decimal("0")

    def __post_init__(self) -> None:
        object.__setattr__(self, "endeudamiento", Decimal(str(self.endeudamiento)))
