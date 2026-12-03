"""Cliente: persona natural que solicita y gestiona microcréditos."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from .enums import EstadoCliente
from .errores import ClienteNoValidado, DatosInvalidos
from .politicas import PoliticaCupo


@dataclass
class Cliente:
    numero_documento: str
    nombre_completo: str
    celular: str
    correo: str
    ingreso_mensual: Decimal
    zona: str
    estado: EstadoCliente = EstadoCliente.PENDIENTE
    intentos_kyc: int = 0
    celular_verificado: bool = False
    fecha_autorizacion: Optional[datetime] = None
    version_politica: Optional[str] = None
    historial_positivo: bool = False
    autorizacion_datos: bool = False
    ocupacion: str = ""

    def __post_init__(self) -> None:
        self.ingreso_mensual = Decimal(str(self.ingreso_mensual))
        if not self.numero_documento:
            raise DatosInvalidos("El documento es obligatorio")

    def autorizar_tratamiento(self, fecha: datetime, version: str) -> None:
        """RF14: aceptación explícita con fecha y versión de política."""
        if not version:
            raise DatosInvalidos("La versión de la política es obligatoria")
        self.autorizacion_datos = True
        self.fecha_autorizacion = fecha
        self.version_politica = version

    def registrar_intento_kyc(self, exitoso: bool) -> None:
        """RF01. V(G) = 3: éxito, fallo no terminal o tercer fallo.

        No se agrega una guarda de estado: el servicio impide llamarlo después
        de que el cliente ya está validado, tal como fija el diseño.
        """
        self.intentos_kyc += 1
        if exitoso:
            self.estado = EstadoCliente.VALIDADA
        elif self.intentos_kyc >= 3:
            self.estado = EstadoCliente.EN_REVISION_MANUAL
        else:
            self.estado = EstadoCliente.PENDIENTE

    def esta_validado(self) -> bool:
        return self.estado == EstadoCliente.VALIDADA

    def crear_solicitud(
        self,
        monto: Decimal,
        plazo: int,
        autorizacion: bool,
        politica: PoliticaCupo,
        numero: str | None = None,
    ):
        """Creator: el cliente crea sus propias solicitudes."""
        if not self.esta_validado():
            raise ClienteNoValidado("El cliente debe estar validado para solicitar")
        from .solicitud import Solicitud

        return Solicitud(
            numero=numero or "SOL-TEMP",
            cliente=self,
            monto=Decimal(str(monto)),
            plazo_meses=plazo,
            politica=politica,
            autorizacion_centrales=autorizacion,
        )

    def actualizar_datos_laborales(self, ingreso: Decimal, ocupacion: str) -> None:
        ingreso = Decimal(str(ingreso))
        if ingreso <= 0:
            raise DatosInvalidos("El ingreso mensual debe ser positivo")
        self.ingreso_mensual = ingreso
        self.ocupacion = ocupacion

    def calcular_monto_maximo(self, politica: PoliticaCupo) -> Decimal:
        return min(
            politica.limite_por_ingreso(self.ingreso_mensual),
            politica.tope_absoluto(),
        )
