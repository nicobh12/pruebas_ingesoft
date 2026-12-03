"""Eventos de dominio publicados por el bus en memoria."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class SolicitudEnviada:
    numero_solicitud: str
    documento: str
    fecha: datetime

    @property
    def nombre(self) -> str:
        return "SolicitudEnviada"


@dataclass(frozen=True)
class PagoRegistrado:
    id_pago: str
    credito_numero: str
    documento: str
    fecha: datetime

    @property
    def nombre(self) -> str:
        return "PagoRegistrado"
