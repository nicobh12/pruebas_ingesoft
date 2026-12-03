"""Enumeraciones del dominio. Evitan cadenas mágicas en estados y canales."""

from __future__ import annotations

from enum import Enum


class EstadoCliente(str, Enum):
    PENDIENTE = "PENDIENTE"
    VALIDADA = "VALIDADA"
    EN_REVISION_MANUAL = "EN_REVISION_MANUAL"


class EstadoSolicitud(str, Enum):
    BORRADOR = "BORRADOR"
    PENDIENTE_DOCUMENTOS = "PENDIENTE_DOCUMENTOS"
    ENVIADA = "ENVIADA"
    EN_EVALUACION = "EN_EVALUACION"
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    EN_REVISION_MANUAL = "EN_REVISION_MANUAL"
    DESEMBOLSADA = "DESEMBOLSADA"


class DecisionEvaluacion(str, Enum):
    APROBADA = "APROBADA"
    RECHAZADA = "RECHAZADA"
    REVISION_MANUAL = "REVISION_MANUAL"


class EstadoCredito(str, Enum):
    ACTIVO = "ACTIVO"
    PAGADO = "PAGADO"
    DESEMBOLSADO = "DESEMBOLSADO"


class EstadoCuota(str, Enum):
    VIGENTE = "VIGENTE"
    ATRASADA = "ATRASADA"
    EN_COBRANZA = "EN_COBRANZA"
    EN_VERIFICACION = "EN_VERIFICACION"
    PAGADA = "PAGADA"
    PAGO_RECHAZADO = "PAGO_RECHAZADO"


class EstadoConciliacion(str, Enum):
    EN_CONCILIACION = "EN_CONCILIACION"
    CONFIRMADO = "CONFIRMADO"
    RECHAZADO = "RECHAZADO"


class CanalRecaudo(str, Enum):
    EFECTIVO = "EFECTIVO"
    PSE = "PSE"


class TipoRecordatorio(str, Enum):
    RECORDATORIO = "RECORDATORIO"
    COBRANZA = "COBRANZA"
