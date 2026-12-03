"""Controladores delgados del sistema (GRASP Controller).

Cada controlador recibe los eventos de la interfaz y delega en los servicios.
No conoce repositorios, cálculos ni adaptadores concretos.
"""

from __future__ import annotations

from ..domain.errores import SinCreditoActivo
from .servicio_evaluacion import ServicioEvaluacionSolicitud
from .servicio_pago import ServicioPagoCuota
from .servicio_conciliacion import ServicioConciliacionPagos
from .servicio_panel import ServicioPanelAsesor
from .servicio_registro import ServicioRegistroCliente
from .servicio_solicitud import ServicioSolicitudCredito


class ControladorRegistrarCliente:
    def __init__(self, servicio: ServicioRegistroCliente):
        self.servicio = servicio

    def solicitar_codigo(self, celular: str, correo: str, autorizacion: bool):
        return self.servicio.solicitar_codigo(celular, correo, autorizacion)

    def verificar_codigo(self, celular: str, codigo: str) -> bool:
        return self.servicio.verificar_codigo(celular, codigo)

    def registrar(self, datos, imagenes, codigo: str):
        return self.servicio.registrar(datos, imagenes, codigo)


class ControladorSolicitarCredito:
    def __init__(
        self,
        servicio: ServicioSolicitudCredito,
        panel: ServicioPanelAsesor,
    ):
        self.servicio = servicio
        self.panel_servicio = panel

    def simular(self, documento: str, monto, plazo: int):
        return self.servicio.simular(documento, monto, plazo)

    def registrar(
        self,
        documento: str,
        monto,
        plazo: int,
        ingreso,
        ocupacion: str,
        autorizacion: bool,
        asesor: str | None = None,
        otp: str | None = None,
    ):
        return self.servicio.registrar(
            documento,
            monto,
            plazo,
            ingreso,
            ocupacion,
            autorizacion,
            asesor,
            otp,
        )

    def guardar_borrador(
        self, documento: str, monto, plazo: int, ingreso, ocupacion: str
    ):
        return self.servicio.guardar_borrador(
            documento, monto, plazo, ingreso, ocupacion
        )

    def recuperar_borrador(self, documento: str):
        return self.servicio.recuperar_borrador(documento)

    def panel(self, asesor: str, zona: str):
        return self.panel_servicio.solicitudes_pendientes(asesor, zona)


class ControladorEvaluarSolicitud:
    def __init__(self, servicio: ServicioEvaluacionSolicitud):
        self.servicio = servicio

    def evaluar(self, numero_solicitud: str):
        return self.servicio.evaluar(numero_solicitud)


class ControladorPagarCuota:
    def __init__(
        self,
        servicio_pago: ServicioPagoCuota,
        servicio_conciliacion: ServicioConciliacionPagos,
    ):
        self.servicio_pago = servicio_pago
        self.servicio_conciliacion = servicio_conciliacion

    def identificar_cliente(self, cedula: str):
        dto = self.servicio_pago.consultar_cliente(cedula)
        if not dto.creditos:
            raise SinCreditoActivo(
                "El cliente no tiene créditos activos para pagar"
            )
        return dto

    def seleccionar_credito(self, cedula: str, numero_credito: str):
        return self.servicio_pago.seleccionar_credito(
            cedula, numero_credito
        )

    def registrar_pago(self, cedula, credito, cuotas, monto, canal):
        return self.servicio_pago.registrar_pago(
            cedula, credito, cuotas, monto, canal
        )

    def confirmar_conciliacion(self, pago, monto, exito: bool):
        return self.servicio_conciliacion.confirmar(pago, monto, exito)

    def revertir_pago(self, pago, codigo: str, autorizado: bool):
        return self.servicio_conciliacion.revertir(
            pago, codigo, autorizado
        )

    def escalar_conciliacion(self, pago) -> bool:
        return self.servicio_conciliacion.escalar_si_tardio(pago)
