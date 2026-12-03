"""CU04 — Conciliación, reversión y escalamiento de pagos."""

from __future__ import annotations

from datetime import timedelta

from ..domain.auditoria import EventoAuditoria
from ..domain.configuracion import Configuracion
from ..domain.enums import EstadoConciliacion
from ..domain.errores import PagoNoEncontrado, ReversionNoAutorizada
from ..domain.pago import Pago
from .puertos import (
    BitacoraAuditoria,
    Notificador,
    Reloj,
    RepositorioClientes,
    RepositorioPagos,
)


class ServicioConciliacionPagos:
    """RF18/RF25/RF26: cierra el ciclo del pago.

    GRASP Information Expert: delega en ``Pago.confirmar``/``Pago.rechazar`` el
    cambio de estado y en ``Cuota`` la marca de pago. GRASP Low Coupling: solo
    conoce los puertos que necesita para notificar y auditar.
    """

    def __init__(
        self,
        *,
        pagos: RepositorioPagos,
        clientes: RepositorioClientes,
        notificador: Notificador,
        bitacora: BitacoraAuditoria,
        reloj: Reloj,
        config: Configuracion | None = None,
    ):
        self.pagos = pagos
        self.clientes = clientes
        self.notificador = notificador
        self.bitacora = bitacora
        self.reloj = reloj
        self.config = config or Configuracion()

    def confirmar(self, pago: Pago, monto_conciliado, exito: bool) -> Pago:
        if self.pagos.buscar(pago.id_transaccion) is None:
            raise PagoNoEncontrado("Pago no encontrado")

        celular = self._celular(pago)
        if exito:
            pago.confirmar()
            self.pagos.guardar(pago)
            self.notificador.notificar_confirmacion(celular, pago)
            self.bitacora.registrar(
                EventoAuditoria(
                    tipo="CONCILIACION",
                    fecha=self.reloj.ahora(),
                    usuario="TESORERIA",
                    resultado=EstadoConciliacion.CONFIRMADO.value,
                    detalle=str(pago.id_transaccion),
                )
            )
        else:
            pago.rechazar("Conciliación fallida: fondos insuficientes")
            self.pagos.guardar(pago)
            self.notificador.notificar_rechazo(celular, pago)
            self.bitacora.registrar(
                EventoAuditoria(
                    tipo="CONCILIACION",
                    fecha=self.reloj.ahora(),
                    usuario="TESORERIA",
                    resultado=EstadoConciliacion.RECHAZADO.value,
                    detalle=str(pago.id_transaccion),
                )
            )
        return pago

    def revertir(
        self, pago: Pago, codigo_soporte: str, autorizado: bool
    ) -> Pago:
        if not autorizado:
            raise ReversionNoAutorizada(
                "La reversión requiere autorización de Cobranzas"
            )
        if self.pagos.buscar(pago.id_transaccion) is None:
            raise PagoNoEncontrado("Pago no encontrado")

        pago.revertir_cuotas(codigo_soporte)
        self.pagos.guardar(pago)
        self.bitacora.registrar(
            EventoAuditoria(
                tipo="REVERSION",
                fecha=self.reloj.ahora(),
                usuario="COBRANZAS",
                resultado="AUTORIZADA",
                detalle=f"{pago.id_transaccion} / {codigo_soporte}",
            )
        )
        self.notificador.notificar_reversion(self._celular(pago), codigo_soporte)
        return pago

    def escalar_si_tardio(self, pago: Pago) -> bool:
        """RF26: T+1 sin conciliar dispara el escalamiento una sola vez."""
        if pago.estado != EstadoConciliacion.EN_CONCILIACION or pago.escalado:
            return False

        transcurrido = self.reloj.ahora() - pago.fecha_pago
        if transcurrido < timedelta(days=self.config.dias_conciliacion):
            return False

        pago.escalado = True
        self.pagos.guardar(pago)
        self.notificador.notificar_escalacion(self._celular(pago), pago)
        self.bitacora.registrar(
            EventoAuditoria(
                tipo="ESCALACION",
                fecha=self.reloj.ahora(),
                usuario="TESORERIA",
                resultado="ESCALADO",
                detalle=str(pago.id_transaccion),
            )
        )
        return True

    def _celular(self, pago: Pago) -> str:
        cliente = self.clientes.buscar_por_documento(pago.documento_cliente)
        return cliente.celular if cliente is not None else ""
