"""Componente de apoyo [SOPORTE] — desembolso del crédito aprobado.

No es un quinto caso de uso ni un requerimiento nuevo: habilita la precondición
de CU04 (existencia de un crédito con cuotas) después de CU03.
"""

from __future__ import annotations

from ..domain.configuracion import Configuracion
from ..domain.enums import EstadoSolicitud
from ..domain.errores import (
    EstadoSolicitudInvalido,
    SolicitudNoEncontrada,
)
from .puertos import (
    GeneradorId,
    Reloj,
    RepositorioCreditos,
    RepositorioSolicitudes,
)


class ServicioDesembolso:
    def __init__(
        self,
        *,
        solicitudes: RepositorioSolicitudes,
        creditos: RepositorioCreditos,
        ids: GeneradorId,
        reloj: Reloj,
        config: Configuracion | None = None,
    ):
        self.solicitudes = solicitudes
        self.creditos = creditos
        self.ids = ids
        self.reloj = reloj
        self.config = config or Configuracion()

    def desembolsar(self, numero_solicitud: str):
        solicitud = self.solicitudes.buscar(numero_solicitud)
        if solicitud is None:
            raise SolicitudNoEncontrada("Solicitud no encontrada")
        if solicitud.estado != EstadoSolicitud.APROBADA:
            raise EstadoSolicitudInvalido(
                "Solo una solicitud aprobada puede desembolsarse"
            )

        # Creator: la solicitud conoce sus datos y origina el crédito.
        credito = solicitud.otorgar_credito(
            self.config.tasa_mensual,
            self.reloj.ahora(),
            numero=self.ids.siguiente("CRE"),
        )
        self.creditos.guardar(credito)
        solicitud.estado = EstadoSolicitud.DESEMBOLSADA
        self.solicitudes.guardar(solicitud)
        return credito
