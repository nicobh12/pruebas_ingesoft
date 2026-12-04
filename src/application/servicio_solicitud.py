"""CU02 — Servicio de solicitud de crédito."""

from __future__ import annotations

from datetime import timedelta
from decimal import Decimal

from ..domain.configuracion import Configuracion
from ..domain.enums import EstadoSolicitud
from ..domain.errores import (
    ClienteNoEncontrado,
    ClienteNoValidado,
    CreditoActivoBloquea,
    OtpInvalido,
)
from ..domain.eventos import SolicitudEnviada
from ..domain.politicas import CupoEstandar, CupoHistorialPositivo
from ..domain.simulador import SimulacionCredito, SimuladorCredito
from .puertos import (
    GeneradorId,
    PublicadorEventos,
    Reloj,
    RepositorioClientes,
    RepositorioCreditos,
    RepositorioSolicitudes,
    ServicioOTP,
)


class ServicioSolicitudCredito:
    def __init__(
        self,
        *,
        clientes: RepositorioClientes,
        solicitudes: RepositorioSolicitudes,
        creditos: RepositorioCreditos,
        otp: ServicioOTP,
        reloj: Reloj,
        eventos: PublicadorEventos,
        ids: GeneradorId,
        simulador: SimuladorCredito,
        config: Configuracion | None = None,
        politica_estandar: CupoEstandar | None = None,
        politica_historial: CupoHistorialPositivo | None = None,
    ):
        self.clientes = clientes
        self.solicitudes = solicitudes
        self.creditos = creditos
        self.otp = otp
        self.reloj = reloj
        self.eventos = eventos
        self.ids = ids
        self.simulador = simulador
        self.config = config or Configuracion()
        self.politica_estandar = politica_estandar or CupoEstandar(
            self.config.tope_monto
        )
        self.politica_historial = politica_historial or CupoHistorialPositivo(
            self.config.tope_monto
        )

    def _cliente(self, documento: str):
        cliente = self.clientes.buscar_por_documento(documento)
        if cliente is None:
            raise ClienteNoEncontrado("Cliente no encontrado")
        return cliente

    def _politica(self, cliente):
        if cliente.historial_positivo:
            return self.politica_historial
        return self.politica_estandar

    def simular(
        self, documento: str, monto: Decimal, plazo: int
    ) -> SimulacionCredito:
        cliente = self._cliente(documento)
        if not cliente.esta_validado():
            raise ClienteNoValidado("El cliente debe estar validado")
        return self.simulador.simular(
            monto, plazo, cliente, self._politica(cliente)
        )

    def registrar(
        self,
        documento: str,
        monto: Decimal,
        plazo: int,
        ingreso: Decimal,
        ocupacion: str,
        autorizacion: bool,
        asesor: str | None = None,
        otp: str | None = None,
    ):
        cliente = self._cliente(documento)
        if not cliente.esta_validado():
            raise ClienteNoValidado("El cliente debe estar validado")
        cliente.actualizar_datos_laborales(ingreso, ocupacion)

        if asesor is not None:
            if not otp or not self.otp.validar(cliente.celular, otp):
                raise OtpInvalido("OTP requerido para el modo asistido")

        for credito in self.creditos.activos_por_documento(documento):
            if (
                credito.esta_activo()
                and not credito.alcanza_porcentaje_pagado(
                    self.config.umbral_pagado
                )
            ):
                raise CreditoActivoBloquea(
                    "Existe un crédito activo con menos del 80 % pagado"
                )

        solicitud = cliente.crear_solicitud(
            monto,
            plazo,
            autorizacion,
            self._politica(cliente),
            numero=self.ids.siguiente("SOL"),
        )
        solicitud.asesor_id = asesor
        solicitud.marcar_enviada(self.reloj.ahora())
        self.solicitudes.guardar(solicitud)
        self.clientes.guardar(cliente)
        self.eventos.publicar(
            SolicitudEnviada(
                numero_solicitud=solicitud.numero,
                documento=documento,
                fecha=self.reloj.ahora(),
            )
        )
        return solicitud

    def guardar_borrador(
        self,
        documento: str,
        monto: Decimal,
        plazo: int,
        ingreso: Decimal,
        ocupacion: str,
    ):
        cliente = self._cliente(documento)
        cliente.actualizar_datos_laborales(ingreso, ocupacion)
        solicitud = cliente.crear_solicitud(
            monto,
            plazo,
            False,
            self._politica(cliente),
            numero=self.ids.siguiente("SOL"),
        )
        solicitud.estado = EstadoSolicitud.BORRADOR
        solicitud.fecha_borrador = self.reloj.ahora()
        self.solicitudes.guardar(solicitud)
        self.clientes.guardar(cliente)
        return solicitud

    def recuperar_borrador(self, documento: str):
        candidatos = [
            solicitud
            for solicitud in self.solicitudes.por_documento(documento)
            if solicitud.estado
            in {EstadoSolicitud.BORRADOR, EstadoSolicitud.PENDIENTE_DOCUMENTOS}
            and solicitud.fecha_borrador is not None
        ]
        if not candidatos:
            return None
        borrador = max(candidatos, key=lambda solicitud: solicitud.fecha_borrador)
        vigencia = timedelta(hours=self.config.horas_borrador)
        if self.reloj.ahora() - borrador.fecha_borrador > vigencia:
            return None
        return borrador
