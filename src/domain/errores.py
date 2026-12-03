"""Excepciones de negocio. Nombres explícitos, sin `Exception` genérica."""

from __future__ import annotations


class ErrorDominio(Exception):
    """Base de los errores de negocio."""


class DatosInvalidos(ErrorDominio):
    pass


class AutorizacionRequerida(ErrorDominio):
    pass


class ClienteNoValidado(ErrorDominio):
    pass


class DocumentoDuplicado(ErrorDominio):
    pass


class ImagenExcedida(ErrorDominio):
    pass


class OtpInvalido(ErrorDominio):
    pass


class KYCRechazado(ErrorDominio):
    def __init__(self, intentos_restantes: int):
        self.intentos_restantes = intentos_restantes
        super().__init__(f"KYC rechazado; quedan {intentos_restantes} intentos")


class KYCEnRevisionManual(ErrorDominio):
    pass


class CreditoActivoBloquea(ErrorDominio):
    pass


class MontoExcedeCupo(ErrorDominio):
    pass


class EstadoSolicitudInvalido(ErrorDominio):
    pass


class MotivoRechazoRequerido(ErrorDominio):
    pass


class SinCreditoActivo(ErrorDominio):
    pass


class ClienteNoEncontrado(ErrorDominio):
    pass


class SolicitudNoEncontrada(ErrorDominio):
    pass


class CreditoNoEncontrado(ErrorDominio):
    pass


class CuotaNoEncontrada(ErrorDominio):
    pass


class PagoNoEncontrado(ErrorDominio):
    pass


class PagoNoEnConciliacion(ErrorDominio):
    pass


class FondosInsuficientes(ErrorDominio):
    pass


class ReversionNoAutorizada(ErrorDominio):
    pass


class TimeoutConsulta(ErrorDominio):
    """El proveedor externo no respondió dentro del plazo configurado."""


class ErrorNotificacion(ErrorDominio):
    """El canal de notificación falló; el caso de uso puede reintentar."""
