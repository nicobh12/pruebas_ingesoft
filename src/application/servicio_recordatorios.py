"""CU04 — Recordatorios y cobranza según días de atraso."""

from __future__ import annotations

from ..domain.enums import EstadoCuota
from .dto import Recordatorio
from .puertos import RepositorioPagos


class ServicioRecordatorios:
    """RF06/RF17: calcula avisos sin enviarlos.

    GRASP Pure Fabrication: no existe una entidad natural que decida cuándo
    recordar; el servicio coordina el calendario y consulta los pagos en curso.
    """

    def __init__(self, *, pagos: RepositorioPagos):
        self.pagos = pagos

    def recordatorios_pendientes(self, credito, fecha):
        # RF17: un pago en conciliación suspende los recordatorios del crédito.
        if self.pagos.en_conciliacion_por_credito(credito):
            return []

        recordatorios: list[Recordatorio] = []
        for cuota in credito.cuotas:
            if cuota.estado in {
                EstadoCuota.PAGADA,
                EstadoCuota.EN_VERIFICACION,
            }:
                continue
            dias = cuota.dias_atraso(fecha)
            if dias >= 7:
                recordatorios.append(
                    Recordatorio(tipo="COBRANZA", cuota=cuota, dias_atraso=dias)
                )
            elif dias >= 3:
                recordatorios.append(
                    Recordatorio(
                        tipo="RECORDATORIO", cuota=cuota, dias_atraso=dias
                    )
                )
        return recordatorios
