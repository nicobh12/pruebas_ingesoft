"""Puertos (interfaces) de la capa de aplicación.

La infraestructura implementa estos contratos; los servicios nunca conocen
adaptadores concretos.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Any

from ..domain.auditoria import EventoAuditoria
from ..domain.cliente import Cliente
from ..domain.credito import Credito
from ..domain.evaluacion import ReporteCentral, ResultadoListas
from ..domain.pago import Pago
from ..domain.solicitud import Solicitud


class Reloj(ABC):
    @abstractmethod
    def ahora(self) -> datetime:
        raise NotImplementedError


class ServicioOTP(ABC):
    @abstractmethod
    def enviar(self, celular: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def validar(self, celular: str, codigo: str) -> bool:
        raise NotImplementedError


class ProveedorKYC(ABC):
    @abstractmethod
    def validar(self, documento: str, imagenes) -> bool:
        raise NotImplementedError


class CompresorImagenes(ABC):
    @abstractmethod
    def comprimir(self, imagen: bytes) -> bytes:
        raise NotImplementedError


class Cifrador(ABC):
    @abstractmethod
    def cifrar(self, datos: bytes) -> bytes:
        raise NotImplementedError


class ConsultorListasRestrictivas(ABC):
    @abstractmethod
    def consultar(self, documento: str) -> ResultadoListas:
        raise NotImplementedError


class ConsultorCentralRiesgo(ABC):
    @abstractmethod
    def consultar(self, documento: str) -> ReporteCentral:
        raise NotImplementedError


class Notificador(ABC):
    @abstractmethod
    def notificar_decision(
        self,
        celular: str,
        decision,
        motivo: str | None = None,
        canal: str = "PRINCIPAL",
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_rechazo_generico(
        self, celular: str, canal: str = "PRINCIPAL"
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def enviar_comprobante(
        self, celular: str, comprobante, canal: str = "PRINCIPAL"
    ) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_confirmacion(self, celular: str, pago: Pago) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_rechazo(self, celular: str, pago: Pago) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_reversion(self, celular: str, codigo_soporte: str) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_escalacion(self, celular: str, pago: Pago) -> None:
        raise NotImplementedError

    @abstractmethod
    def notificar_pago_en_revision(self, celular: str, pago: Pago) -> None:
        raise NotImplementedError


class GeneradorComprobante(ABC):
    @abstractmethod
    def generar(self, pago: Pago, cliente: Cliente):
        raise NotImplementedError


class GeneradorId(ABC):
    @abstractmethod
    def siguiente(self, prefijo: str) -> str:
        raise NotImplementedError


class PublicadorEventos(ABC):
    @abstractmethod
    def publicar(self, evento: Any) -> None:
        raise NotImplementedError


class BitacoraAuditoria(ABC):
    @abstractmethod
    def registrar(self, evento: EventoAuditoria) -> None:
        raise NotImplementedError

    @abstractmethod
    def listar(self) -> tuple[EventoAuditoria, ...]:
        raise NotImplementedError


class RepositorioClientes(ABC):
    @abstractmethod
    def guardar(self, cliente: Cliente) -> None:
        raise NotImplementedError

    @abstractmethod
    def buscar_por_documento(self, documento: str) -> Cliente | None:
        raise NotImplementedError


class RepositorioSolicitudes(ABC):
    @abstractmethod
    def guardar(self, solicitud: Solicitud) -> None:
        raise NotImplementedError

    @abstractmethod
    def buscar(self, numero: str) -> Solicitud | None:
        raise NotImplementedError

    @abstractmethod
    def listar(self) -> list[Solicitud]:
        raise NotImplementedError

    @abstractmethod
    def por_documento(self, documento: str) -> list[Solicitud]:
        raise NotImplementedError


class RepositorioCreditos(ABC):
    @abstractmethod
    def guardar(self, credito: Credito) -> None:
        raise NotImplementedError

    @abstractmethod
    def buscar(self, numero: str) -> Credito | None:
        raise NotImplementedError

    @abstractmethod
    def por_documento(self, documento: str) -> list[Credito]:
        raise NotImplementedError

    @abstractmethod
    def activos_por_documento(self, documento: str) -> list[Credito]:
        raise NotImplementedError


class RepositorioPagos(ABC):
    @abstractmethod
    def guardar(self, pago: Pago) -> None:
        raise NotImplementedError

    @abstractmethod
    def buscar(self, id_transaccion: str) -> Pago | None:
        raise NotImplementedError

    @abstractmethod
    def listar(self) -> list[Pago]:
        raise NotImplementedError

    @abstractmethod
    def en_conciliacion_por_credito(self, credito) -> list[Pago]:
        raise NotImplementedError


class RepositorioBorradores(ABC):
    """Puerto de persistencia local de borradores (RNF09, alcance parcial)."""

    @abstractmethod
    def guardar(self, documento: str, borrador: Solicitud) -> None:
        raise NotImplementedError

    @abstractmethod
    def recuperar(self, documento: str) -> Solicitud | None:
        raise NotImplementedError
