"""Relojes inyectables. Toda la suite usa ``RelojFijo``."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from ..application.puertos import Reloj


class RelojFijo(Reloj):
    """Reloj determinista que solo avanza cuando la prueba lo pide."""

    def __init__(self, momento: datetime):
        self._momento = momento

    def ahora(self) -> datetime:
        return self._momento

    def avanzar(
        self,
        *,
        dias: int = 0,
        horas: int = 0,
        minutos: int = 0,
        segundos: int = 0,
    ) -> None:
        self._momento = self._momento + timedelta(
            days=dias,
            hours=horas,
            minutes=minutos,
            seconds=segundos,
        )


class RelojSistema(Reloj):
    """Reloj real, usado solo como valor por defecto fuera de las pruebas."""

    def ahora(self) -> datetime:
        return datetime.now(timezone.utc)
