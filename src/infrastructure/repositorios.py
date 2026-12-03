"""Repositorios en memoria. Implementan los puertos de la aplicación."""

from __future__ import annotations

from ..application.puertos import (
    RepositorioBorradores,
    RepositorioClientes,
    RepositorioCreditos,
    RepositorioPagos,
    RepositorioSolicitudes,
)
from ..domain.cliente import Cliente
from ..domain.credito import Credito
from ..domain.pago import Pago
from ..domain.solicitud import Solicitud


class ClientesMemoria(RepositorioClientes):
    def __init__(self):
        self._datos: dict[str, Cliente] = {}

    def guardar(self, cliente: Cliente) -> None:
        self._datos[cliente.numero_documento] = cliente

    def buscar_por_documento(self, documento: str) -> Cliente | None:
        return self._datos.get(documento)

    def listar(self) -> list[Cliente]:
        return list(self._datos.values())


class SolicitudesMemoria(RepositorioSolicitudes):
    def __init__(self):
        self._datos: dict[str, Solicitud] = {}

    def guardar(self, solicitud: Solicitud) -> None:
        self._datos[solicitud.numero] = solicitud

    def buscar(self, numero: str) -> Solicitud | None:
        return self._datos.get(numero)

    def listar(self) -> list[Solicitud]:
        return list(self._datos.values())

    def por_documento(self, documento: str) -> list[Solicitud]:
        return [
            solicitud
            for solicitud in self._datos.values()
            if solicitud.cliente.numero_documento == documento
        ]


class CreditosMemoria(RepositorioCreditos):
    def __init__(self):
        self._datos: dict[str, Credito] = {}

    def guardar(self, credito: Credito) -> None:
        self._datos[credito.numero] = credito

    def buscar(self, numero: str) -> Credito | None:
        return self._datos.get(numero)

    def por_documento(self, documento: str) -> list[Credito]:
        return [
            credito
            for credito in self._datos.values()
            if credito.documento_cliente == documento
        ]

    def activos_por_documento(self, documento: str) -> list[Credito]:
        return [
            credito
            for credito in self.por_documento(documento)
            if credito.esta_activo()
        ]


class PagosMemoria(RepositorioPagos):
    def __init__(self):
        self._datos: dict[str, Pago] = {}

    def guardar(self, pago: Pago) -> None:
        self._datos[pago.id_transaccion] = pago

    def buscar(self, id_transaccion: str) -> Pago | None:
        return self._datos.get(id_transaccion)

    def listar(self) -> list[Pago]:
        return list(self._datos.values())

    def en_conciliacion_por_credito(self, credito) -> list[Pago]:
        return [
            pago
            for pago in self._datos.values()
            if pago.credito_numero == credito.numero
            and pago.esta_en_conciliacion()
        ]


class BorradoresMemoria(RepositorioBorradores):
    """Persistencia local simple; el alcance de RNF09 es parcial [VALIDAR]."""

    def __init__(self):
        self._datos: dict[str, Solicitud] = {}

    def guardar(self, documento: str, borrador: Solicitud) -> None:
        self._datos[documento] = borrador

    def recuperar(self, documento: str) -> Solicitud | None:
        return self._datos.get(documento)
