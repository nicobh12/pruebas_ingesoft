"""RF05 — Panel de solicitudes pendientes del asesor."""

from __future__ import annotations

from .puertos import RepositorioSolicitudes


class ServicioPanelAsesor:
    def __init__(self, solicitudes: RepositorioSolicitudes):
        self.solicitudes = solicitudes

    def solicitudes_pendientes(self, asesor: str, zona: str):
        return [
            solicitud
            for solicitud in self.solicitudes.listar()
            if solicitud.esta_pendiente()
            and solicitud.asesor_id == asesor
            and solicitud.cliente.zona == zona
        ]
