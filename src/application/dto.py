"""DTO de entrada/salida de los casos de uso."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from ..domain.cuota import Cuota
from ..domain.enums import DecisionEvaluacion, EstadoSolicitud
from ..domain.evaluacion import Evaluacion


@dataclass
class DatosRegistroCliente:
    numero_documento: str
    nombre_completo: str
    celular: str
    correo: str
    ingreso_mensual: Decimal
    zona: str
    autorizacion_datos: bool
    version_politica: str

    def __post_init__(self) -> None:
        self.ingreso_mensual = Decimal(str(self.ingreso_mensual))


@dataclass(frozen=True)
class ImagenesKYC:
    frente: bytes
    reverso: bytes
    selfie: bytes


@dataclass
class CreditoCuotasDTO:
    numero: str
    monto_aprobado: Decimal
    saldo_pendiente: Decimal
    cuotas_pendientes: list[Cuota] = field(default_factory=list)


@dataclass
class ClienteCuotasDTO:
    documento: str
    nombre: str
    creditos: list[CreditoCuotasDTO] = field(default_factory=list)


@dataclass
class ResultadoEvaluacion:
    numero_solicitud: str
    estado: EstadoSolicitud
    decision: DecisionEvaluacion | None
    puntaje: int
    motivo: str
    revision_manual: bool
    notificado: bool
    fecha_decision: datetime
    fecha_notificacion: datetime
    evaluacion: Evaluacion | None = None


@dataclass(frozen=True)
class Comprobante:
    numero: str
    pago_id: str
    contenido: str
    formato: str = "PDF"


@dataclass(frozen=True)
class Recordatorio:
    tipo: str
    cuota: Cuota
    dias_atraso: int
