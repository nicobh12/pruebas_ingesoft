"""Pruebas de sistema del CU03 — Evaluar solicitud.

Trazabilidad: RF02, RF03, RF04, RF10 y RNF01.
"""

from __future__ import annotations

from decimal import Decimal

from src.domain.enums import DecisionEvaluacion, EstadoSolicitud
from src.domain.evaluacion import ReporteCentral
from src.infrastructure.adaptadores import ConsultorCentralStub

from tests.support import D, nuevos_sistema, solicitud_enviada


def _reporte() -> ReporteCentral:
    return ReporteCentral(puntaje=800, moras_12m=0, endeudamiento=D("0"))


def test_cp_cu03_028_sistema_aprueba_solicitud_y_notifica_al_cliente():
    """CP-CU03-028 | CU03/RF02/RF03 | Flujo completo: aprobación y notificación."""
    sistema = nuevos_sistema(central=ConsultorCentralStub(reporte=_reporte()))
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.APROBADA
    assert resultado.decision == DecisionEvaluacion.APROBADA
    assert resultado.notificado is True
    assert sistema.solicitudes.buscar(solicitud.numero).estado == EstadoSolicitud.APROBADA


def test_cp_cu03_029_sistema_deja_en_revision_manual_si_la_central_no_responde():
    """CP-CU03-029 | CU03/RF10 | Timeout: revisión manual sin decisión automática."""
    sistema = nuevos_sistema(central=ConsultorCentralStub(disponible=False))
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.EN_REVISION_MANUAL
    assert resultado.revision_manual is True
    assert solicitud.evaluacion is None
