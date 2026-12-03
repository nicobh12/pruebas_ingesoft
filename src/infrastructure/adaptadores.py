"""Adaptadores en memoria y dobles deterministas de la infraestructura.

Todos implementan los puertos de ``src.application.puertos``. Los dobles no
usan red, azar ni reloj real: la suite es reproducible.
"""

from __future__ import annotations

import itertools
from datetime import datetime, timedelta

from ..application.dto import Comprobante
from ..application.puertos import (
    BitacoraAuditoria,
    Cifrador,
    CompresorImagenes,
    ConsultorCentralRiesgo,
    ConsultorListasRestrictivas,
    GeneradorComprobante,
    GeneradorId,
    Notificador,
    ProveedorKYC,
    PublicadorEventos,
    ServicioOTP,
)
from ..domain.auditoria import EventoAuditoria
from ..domain.enums import EstadoConciliacion
from ..domain.errores import ErrorNotificacion, TimeoutConsulta
from ..domain.evaluacion import ReporteCentral, ResultadoListas
from ..domain.pago import Pago
from .reloj import RelojFijo, RelojSistema

# Relojes reexportados: algunas pruebas los importan desde este módulo.
__all__ = [
    "RelojFijo",
    "RelojSistema",
    "ServicioOTPEnMemoria",
    "ProveedorKYCStub",
    "CompresorImagenesStub",
    "CifradorSimulado",
    "ConsultorListasStub",
    "ConsultorCentralStub",
    "NotificadorEnMemoria",
    "GeneradorComprobanteFake",
    "GeneradorIdSecuencial",
    "BusEventosEnMemoria",
    "BitacoraEnMemoria",
]

# Contador compartido para verificar el orden comprimir → cifrar → KYC.
_orden_global = itertools.count(1)


def _siguiente_orden() -> int:
    return next(_orden_global)


class ServicioOTPEnMemoria(ServicioOTP):
    """OTP de 3 minutos que no se consume al validarlo."""

    def __init__(self, reloj=None, vigencia_minutos: int = 3):
        self.reloj = reloj or RelojSistema()
        self.vigencia = timedelta(minutes=vigencia_minutos)
        self.enviados: list[str] = []
        self.codigo_actual: str | None = None
        self._codigos: dict[str, tuple[str, datetime]] = {}
        self._secuencia = 0

    def enviar(self, celular: str) -> None:
        self._secuencia += 1
        codigo = "123456" if self._secuencia % 2 == 1 else "654321"
        self.codigo_actual = codigo
        self.enviados.append(celular)
        self._codigos[celular] = (codigo, self.reloj.ahora() + self.vigencia)

    def validar(self, celular: str, codigo: str) -> bool:
        registro = self._codigos.get(celular)
        if registro is None:
            return False
        esperado, expira = registro
        if self.reloj.ahora() > expira:
            return False
        return codigo == esperado


class ProveedorKYCStub(ProveedorKYC):
    def __init__(self, resultados: list[bool] | None = None):
        self.resultados = list(resultados) if resultados is not None else []
        self.llamadas: list[str] = []
        self.imagenes_recibidas: list[list[bytes]] = []
        self.orden = 0

    def validar(self, documento: str, imagenes) -> bool:
        self.orden = _siguiente_orden()
        self.llamadas.append(documento)
        self.imagenes_recibidas.append(list(imagenes))
        if self.resultados:
            return self.resultados.pop(0)
        return True


class CompresorImagenesStub(CompresorImagenes):
    def __init__(self, tamano_salida: int = 1024):
        self.tamano_salida = tamano_salida
        self.llamadas: list[bytes] = []
        self.orden = 0

    def comprimir(self, imagen: bytes) -> bytes:
        self.orden = _siguiente_orden()
        self.llamadas.append(imagen)
        return b"x" * self.tamano_salida


class CifradorSimulado(Cifrador):
    def __init__(self):
        self.llamadas: list[bytes] = []
        self.orden = 0

    def cifrar(self, datos: bytes) -> bytes:
        self.orden = _siguiente_orden()
        self.llamadas.append(datos)
        return b"CIF:" + datos


class ConsultorListasStub(ConsultorListasRestrictivas):
    def __init__(self, resultado: ResultadoListas | None = None):
        self.resultado = resultado or ResultadoListas(
            coincidencia=False, listas=()
        )
        self.llamadas = 0
        self.orden = 0

    def consultar(self, documento: str) -> ResultadoListas:
        self.orden = _siguiente_orden()
        self.llamadas += 1
        return self.resultado


class ConsultorCentralStub(ConsultorCentralRiesgo):
    def __init__(
        self,
        reporte: ReporteCentral | None = None,
        disponible: bool = True,
    ):
        self.reporte = reporte
        self.disponible = disponible
        self.llamadas = 0
        self.orden = 0

    def consultar(self, documento: str) -> ReporteCentral:
        self.orden = _siguiente_orden()
        self.llamadas += 1
        if not self.disponible:
            raise TimeoutConsulta("La central no respondió a tiempo")
        return self.reporte or ReporteCentral()


def _valor_decision(decision) -> str:
    return decision.value if hasattr(decision, "value") else str(decision)


class NotificadorEnMemoria(Notificador):
    """Registra cada envío y puede fallar una vez el canal principal.

    El registro ocurre *antes* de lanzar ``ErrorNotificacion`` para que la
    prueba CP-CU03-023 pueda verificar los dos intentos (principal y alterno).
    """

    def __init__(self, fallar_decision_una_vez: bool = False):
        self.fallar_decision_una_vez = fallar_decision_una_vez
        self._fallo_consumido = False
        self.decisiones: list[dict] = []
        self.comprobantes: list[dict] = []
        self.confirmaciones: list[dict] = []
        self.rechazos: list[dict] = []
        self.reversiones: list[dict] = []
        self.escalaciones: list[dict] = []
        self.revisiones: list[dict] = []

    def _registrar_decision(
        self, celular: str, decision, motivo, canal: str
    ) -> None:
        self.decisiones.append(
            {
                "celular": celular,
                "decision": _valor_decision(decision),
                "motivo": motivo,
                "canal": canal,
            }
        )
        if (
            self.fallar_decision_una_vez
            and canal == "PRINCIPAL"
            and not self._fallo_consumido
        ):
            self._fallo_consumido = True
            raise ErrorNotificacion("Falla simulada del canal principal")

    def notificar_decision(
        self,
        celular: str,
        decision,
        motivo: str | None = None,
        canal: str = "PRINCIPAL",
    ) -> None:
        self._registrar_decision(celular, decision, motivo, canal)

    def notificar_rechazo_generico(
        self, celular: str, canal: str = "PRINCIPAL"
    ) -> None:
        self._registrar_decision(celular, "RECHAZADA", None, canal)

    def enviar_comprobante(
        self, celular: str, comprobante, canal: str = "PRINCIPAL"
    ) -> None:
        self.comprobantes.append(
            {
                "celular": celular,
                "pago_id": comprobante.pago_id,
                "numero": comprobante.numero,
                "canal": canal,
            }
        )

    def notificar_confirmacion(self, celular: str, pago: Pago) -> None:
        self.confirmaciones.append(
            {"celular": celular, "pago_id": pago.id_transaccion}
        )

    def notificar_rechazo(self, celular: str, pago: Pago) -> None:
        self.rechazos.append(
            {"celular": celular, "pago_id": pago.id_transaccion}
        )

    def notificar_reversion(self, celular: str, codigo_soporte: str) -> None:
        self.reversiones.append(
            {"celular": celular, "codigo_soporte": codigo_soporte}
        )

    def notificar_escalacion(self, celular: str, pago: Pago) -> None:
        self.escalaciones.append(
            {"celular": celular, "pago_id": pago.id_transaccion}
        )

    def notificar_pago_en_revision(self, celular: str, pago: Pago) -> None:
        self.revisiones.append(
            {"celular": celular, "pago_id": pago.id_transaccion}
        )


class GeneradorComprobanteFake(GeneradorComprobante):
    def __init__(self):
        self.generados: list[Comprobante] = []

    def generar(self, pago: Pago, cliente):
        comprobante = Comprobante(
            numero=f"COMP-{pago.id_transaccion}",
            pago_id=pago.id_transaccion,
            contenido=(
                f"Comprobante de pago {pago.id_transaccion} "
                f"para {cliente.nombre_completo}"
            ),
        )
        self.generados.append(comprobante)
        return comprobante


class GeneradorIdSecuencial(GeneradorId):
    def __init__(self):
        self._contadores: dict[str, int] = {}

    def siguiente(self, prefijo: str) -> str:
        consecutivo = self._contadores.get(prefijo, 0) + 1
        self._contadores[prefijo] = consecutivo
        return f"{prefijo}-{consecutivo:04d}"


class BusEventosEnMemoria(PublicadorEventos):
    def __init__(self):
        self.tipos: list[str] = []
        self.eventos: list[object] = []

    def publicar(self, evento) -> None:
        self.eventos.append(evento)
        self.tipos.append(getattr(evento, "nombre", type(evento).__name__))


class BitacoraEnMemoria(BitacoraAuditoria):
    def __init__(self):
        self._eventos: list[EventoAuditoria] = []

    def registrar(self, evento: EventoAuditoria) -> None:
        self._eventos.append(evento)

    def listar(self) -> tuple[EventoAuditoria, ...]:
        return tuple(self._eventos)
