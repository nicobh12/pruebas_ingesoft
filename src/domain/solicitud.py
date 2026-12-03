"""Solicitud: petición formal de financiamiento."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING, Optional

from .enums import DecisionEvaluacion, EstadoSolicitud
from .errores import (
    AutorizacionRequerida,
    ClienteNoValidado,
    DatosInvalidos,
    EstadoSolicitudInvalido,
    MontoExcedeCupo,
)
from .evaluacion import Evaluacion
from .politicas import PoliticaCupo

if TYPE_CHECKING:
    from .cliente import Cliente
    from .credito import Credito


@dataclass
class Solicitud:
    numero: str
    cliente: "Cliente"
    monto: Decimal
    plazo_meses: int
    politica: PoliticaCupo
    fecha_envio: Optional[datetime] = None
    estado: EstadoSolicitud = EstadoSolicitud.BORRADOR
    autorizacion_centrales: bool = False
    asesor_id: Optional[str] = None
    evaluacion: Optional[Evaluacion] = None
    credito: Optional["Credito"] = None
    analista_id: Optional[str] = None
    fecha_borrador: Optional[datetime] = None

    def __post_init__(self) -> None:
        self.monto = Decimal(str(self.monto))
        if self.monto <= 0:
            raise DatosInvalidos("El monto debe ser positivo")
        if not 1 <= self.plazo_meses <= 36:
            raise DatosInvalidos("El plazo debe estar entre 1 y 36 meses")

    def respeta_limite(self) -> bool:
        """RF07/RF08. V(G) = 3: ingreso, tope o aceptación."""
        if self.monto > self.politica.limite_por_ingreso(
            self.cliente.ingreso_mensual
        ):
            return False
        if self.monto > self.politica.tope_absoluto():
            return False
        return True

    def monto_maximo_autorizado(self) -> Decimal:
        return self.cliente.calcular_monto_maximo(self.politica)

    def marcar_enviada(self, fecha: datetime) -> None:
        if not self.autorizacion_centrales:
            raise AutorizacionRequerida(
                "Se requiere autorización para consultar centrales"
            )
        if not self.cliente.esta_validado():
            raise ClienteNoValidado("El cliente debe estar validado")
        if not self.respeta_limite():
            raise MontoExcedeCupo("El monto supera el cupo autorizado")
        self.estado = EstadoSolicitud.ENVIADA
        self.fecha_envio = fecha

    def marcar_en_evaluacion(self) -> None:
        if self.estado != EstadoSolicitud.ENVIADA:
            raise EstadoSolicitudInvalido(
                "Solo una solicitud ENVIADA puede pasar a evaluación"
            )
        self.estado = EstadoSolicitud.EN_EVALUACION

    def registrar_evaluacion(
        self,
        puntaje: int,
        decision: DecisionEvaluacion,
        motivo: str,
        fecha: datetime,
        origen: str = "AUTOMATICO",
    ) -> Evaluacion:
        evaluacion = Evaluacion(
            puntaje=puntaje,
            decision=decision,
            motivo_rechazo=motivo,
            fecha_decision=fecha,
            origen=origen,
        )
        self.evaluacion = evaluacion
        if decision == DecisionEvaluacion.APROBADA:
            self.estado = EstadoSolicitud.APROBADA
        elif decision == DecisionEvaluacion.RECHAZADA:
            self.estado = EstadoSolicitud.RECHAZADA
        else:
            self.estado = EstadoSolicitud.EN_REVISION_MANUAL
        return evaluacion

    def aprobar(self, evaluacion: Evaluacion, fecha: datetime) -> None:
        self.evaluacion = evaluacion
        self.estado = EstadoSolicitud.APROBADA

    def rechazar(self, evaluacion: Evaluacion, fecha: datetime) -> None:
        self.evaluacion = evaluacion
        self.estado = EstadoSolicitud.RECHAZADA

    def marcar_revision_manual(self, analista: str) -> None:
        self.estado = EstadoSolicitud.EN_REVISION_MANUAL
        self.analista_id = analista

    def otorgar_credito(
        self,
        tasa: Decimal,
        fecha: date | datetime,
        numero: str | None = None,
    ) -> "Credito":
        from .calculadora import CalculadoraAmortizacion
        from .credito import Credito
        from .enums import EstadoCredito

        if self.estado != EstadoSolicitud.APROBADA:
            raise EstadoSolicitudInvalido(
                "Solo una solicitud aprobada puede originar un crédito"
            )
        if isinstance(fecha, datetime):
            fecha_desembolso = fecha.date()
        else:
            fecha_desembolso = fecha
        cuotas = CalculadoraAmortizacion().generar_cuotas(
            self.monto, Decimal(str(tasa)), self.plazo_meses, fecha_desembolso
        )
        credito = Credito(
            numero=numero or f"CRE-{self.numero}",
            documento_cliente=self.cliente.numero_documento,
            monto_aprobado=self.monto,
            tasa_mensual=Decimal(str(tasa)),
            fecha_desembolso=fecha_desembolso,
            cuotas=cuotas,
            estado=EstadoCredito.ACTIVO,
        )
        self.credito = credito
        return credito

    def esta_pendiente(self) -> bool:
        return self.estado in {
            EstadoSolicitud.ENVIADA,
            EstadoSolicitud.PENDIENTE_DOCUMENTOS,
        }
