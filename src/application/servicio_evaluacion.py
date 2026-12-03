"""CU03 — Servicio de evaluación de solicitudes (aplicación)."""

from __future__ import annotations

from ..domain.auditoria import EventoAuditoria
from ..domain.configuracion import Configuracion
from ..domain.enums import DecisionEvaluacion, EstadoSolicitud
from ..domain.errores import (
    ErrorNotificacion,
    EstadoSolicitudInvalido,
    SolicitudNoEncontrada,
    TimeoutConsulta,
)
from ..domain.evaluador import EvaluadorRiesgo
from .dto import ResultadoEvaluacion
from .puertos import (
    BitacoraAuditoria,
    ConsultorCentralRiesgo,
    ConsultorListasRestrictivas,
    Notificador,
    Reloj,
    RepositorioSolicitudes,
)


class ServicioEvaluacionSolicitud:
    """Orquesta el CU03 sin conocer los adaptadores concretos.

    GRASP Indirection: listas, central, scoring y notificación quedan detrás de
    puertos. GRASP Protected Variations: un cambio de proveedor no toca el
    flujo del caso de uso.
    """

    def __init__(
        self,
        *,
        solicitudes: RepositorioSolicitudes,
        listas: ConsultorListasRestrictivas,
        central: ConsultorCentralRiesgo,
        evaluador: EvaluadorRiesgo,
        notificador: Notificador,
        bitacora: BitacoraAuditoria,
        reloj: Reloj,
        config: Configuracion | None = None,
    ):
        self.solicitudes = solicitudes
        self.listas = listas
        self.central = central
        self.evaluador = evaluador
        self.notificador = notificador
        self.bitacora = bitacora
        self.reloj = reloj
        self.config = config or Configuracion()

    def evaluar(self, numero_solicitud: str) -> ResultadoEvaluacion:
        solicitud = self.solicitudes.buscar(numero_solicitud)
        if solicitud is None:
            raise SolicitudNoEncontrada("Solicitud no encontrada")
        if solicitud.estado != EstadoSolicitud.ENVIADA:
            raise EstadoSolicitudInvalido(
                "Solo una solicitud ENVIADA puede evaluarse"
            )

        solicitud.marcar_en_evaluacion()
        resultado_listas = self.listas.consultar(
            solicitud.cliente.numero_documento
        )

        reporte = None
        central_disponible = True
        if not resultado_listas.coincidencia:
            try:
                reporte = self.central.consultar(
                    solicitud.cliente.numero_documento
                )
            except TimeoutConsulta:
                central_disponible = False

        decision = self.evaluador.decidir(
            solicitud, resultado_listas, reporte, central_disponible
        )
        fecha = self.reloj.ahora()

        if decision.requiere_revision:
            solicitud.marcar_revision_manual(self.config.analista_default)
            self.solicitudes.guardar(solicitud)
            self.bitacora.registrar(
                EventoAuditoria(
                    tipo="EVALUACION",
                    fecha=fecha,
                    usuario=self.config.analista_default,
                    resultado=EstadoSolicitud.EN_REVISION_MANUAL.value,
                    detalle=decision.motivo,
                )
            )
            return ResultadoEvaluacion(
                numero_solicitud=solicitud.numero,
                estado=solicitud.estado,
                decision=DecisionEvaluacion.REVISION_MANUAL,
                puntaje=decision.puntaje,
                motivo=decision.motivo,
                revision_manual=True,
                notificado=False,
                fecha_decision=fecha,
                fecha_notificacion=fecha,
            )

        evaluacion = solicitud.registrar_evaluacion(
            decision.puntaje,
            decision.decision,
            decision.motivo,
            fecha,
        )
        self.solicitudes.guardar(solicitud)

        detalle = decision.motivo
        if resultado_listas.coincidencia and resultado_listas.listas:
            detalle = f"{detalle}: {', '.join(resultado_listas.listas)}"
        self.bitacora.registrar(
            EventoAuditoria(
                tipo="EVALUACION",
                fecha=fecha,
                usuario="SISTEMA",
                resultado=solicitud.estado.value,
                detalle=detalle,
            )
        )

        notificado = self._notificar(solicitud, decision)
        fecha_notificacion = self.reloj.ahora()
        return ResultadoEvaluacion(
            numero_solicitud=solicitud.numero,
            estado=solicitud.estado,
            decision=decision.decision,
            puntaje=decision.puntaje,
            motivo=decision.motivo,
            revision_manual=False,
            notificado=notificado,
            fecha_decision=fecha,
            fecha_notificacion=fecha_notificacion,
            evaluacion=evaluacion,
        )

    def _notificar(self, solicitud, decision) -> bool:
        """RF03: reintenta por el canal alterno si el principal falla.

        La evaluación ya está persistida antes de notificar: una falla de
        mensajería no revierte la decisión.
        """
        celular = solicitud.cliente.celular
        rechazo_por_listas = (
            decision.decision == DecisionEvaluacion.RECHAZADA
            and "listas" in decision.motivo.lower()
        )

        for canal in ("PRINCIPAL", "ALTERNO"):
            try:
                if rechazo_por_listas:
                    # RF11/ENT03: no se revela el detalle de las listas.
                    self.notificador.notificar_rechazo_generico(celular, canal)
                else:
                    self.notificador.notificar_decision(
                        celular,
                        decision.decision.value,
                        decision.motivo or None,
                        canal,
                    )
                return True
            except ErrorNotificacion:
                continue
        return False
