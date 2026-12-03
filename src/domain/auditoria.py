"""Evento de auditoría inmutable y append-only."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class EventoAuditoria:
    tipo: str
    fecha: datetime
    usuario: str
    resultado: str
    detalle: str = ""
