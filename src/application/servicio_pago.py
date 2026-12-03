"""CU04 — Servicio de registro y consulta de pagos (aplicación)."""

from __future__ import annotations

from ..domain.errores import (
    ClienteNoEncontrado,
    CreditoNoEncontrado,
    CuotaNoEncontrada,
    SinCreditoActivo,
)
from ..domain.eventos import PagoRegistrado
from ..domain.pago import Pago
from .dto import ClienteCuotasDTO, CreditoCuotasDTO
from .puertos import (
    GeneradorComprobante,
    GeneradorId,
    Notificador,
    PublicadorEventos,
    Reloj,
    RepositorioClientes,
    RepositorioCreditos,
    RepositorioPagos,
)


class ServicioPagoCuota:
    """RF19/RF20/RF21: consulta el crédito y registra el pago de forma síncrona.

    GRASP Creator: este servicio reúne los datos de la transacción y crea el
    ``Pago``. GRASP High Cohesion: el registro y la consulta del cliente viven
    juntos; la conciliación queda en otro servicio.
    """

    def __init__(
        self,
        *,
        clientes: RepositorioClientes,
        creditos: RepositorioCreditos,
        pagos: RepositorioPagos,
        comprobante: GeneradorComprobante,
        notificador: Notificador,
        reloj: Reloj,
        ids: GeneradorId,
        eventos: PublicadorEventos | None = None,
    ):
        self.clientes = clientes
        self.creditos = creditos
        self.pagos = pagos
        self.comprobante = comprobante
        self.notificador = notificador
        self.reloj = reloj
        self.ids = ids
        self.eventos = eventos

    def consultar_cliente(self, documento: str) -> ClienteCuotasDTO:
        cliente = self.clientes.buscar_por_documento(documento)
        if cliente is None:
            raise ClienteNoEncontrado("Cliente no encontrado")

        creditos = [
            CreditoCuotasDTO(
                numero=credito.numero,
                monto_aprobado=credito.monto_aprobado,
                saldo_pendiente=credito.saldo_pendiente,
                cuotas_pendientes=credito.cuotas_pendientes(),
            )
            for credito in self.creditos.activos_por_documento(documento)
        ]
        return ClienteCuotasDTO(
            documento=cliente.numero_documento,
            nombre=cliente.nombre_completo,
            creditos=creditos,
        )

    def seleccionar_credito(self, documento: str, numero_credito: str):
        credito = self.creditos.buscar(numero_credito)
        if (
            credito is None
            or credito.documento_cliente != documento
            or not credito.esta_activo()
        ):
            raise SinCreditoActivo(
                "El cliente no tiene ese crédito activo"
            )
        return credito

    def registrar_pago(
        self,
        documento: str,
        numero_credito: str,
        cuotas,
        monto,
        canal,
    ) -> Pago:
        cliente = self.clientes.buscar_por_documento(documento)
        if cliente is None:
            raise ClienteNoEncontrado("Cliente no encontrado")

        credito = self.creditos.buscar(numero_credito)
        if credito is None:
            raise CreditoNoEncontrado("Crédito no encontrado")

        cuotas = list(cuotas)
        for cuota in cuotas:
            if cuota not in credito.cuotas:
                raise CuotaNoEncontrada(
                    "La cuota no pertenece al crédito indicado"
                )
            # RF17: mientras se concilia, la cuota no genera recordatorios.
            cuota.marcar_en_verificacion()

        pago = Pago(
            id_transaccion=self.ids.siguiente("PAG"),
            credito_numero=credito.numero,
            documento_cliente=documento,
            monto_pagado=monto,
            fecha_pago=self.reloj.ahora(),
            canal=canal,
            cuotas=cuotas,
        )
        # RF19: el pago queda persistido antes de retornar al usuario.
        self.pagos.guardar(pago)

        comprobante = self.comprobante.generar(pago, cliente)
        self.notificador.enviar_comprobante(cliente.celular, comprobante)
        self.notificador.notificar_pago_en_revision(cliente.celular, pago)

        if self.eventos is not None:
            self.eventos.publicar(
                PagoRegistrado(
                    id_pago=pago.id_transaccion,
                    credito_numero=pago.credito_numero,
                    documento=pago.documento_cliente,
                    fecha=pago.fecha_pago,
                )
            )
        return pago
