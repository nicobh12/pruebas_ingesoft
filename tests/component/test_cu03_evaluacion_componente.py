"""Pruebas de componente del CU03 — Evaluar solicitud.

Trazabilidad: RF02, RF03, RF04, RF10, RF11, RNF01 y RNF05.
"""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from decimal import Decimal

import pytest

from src.domain.configuracion import Configuracion
from src.domain.enums import DecisionEvaluacion, EstadoSolicitud
from src.domain.errores import EstadoSolicitudInvalido
from src.domain.evaluacion import ReporteCentral, ResultadoListas
from src.infrastructure.adaptadores import (
    ConsultorCentralStub,
    ConsultorListasStub,
    NotificadorEnMemoria,
)

from tests.support import D, FECHA_BASE, nuevos_sistema, solicitud_enviada


def _reporte() -> ReporteCentral:
    return ReporteCentral(puntaje=800, moras_12m=0, endeudamiento=D("0"))


def test_cp_cu03_019_coincidencia_en_listas_rechaza_y_audita_sin_central():
    """CP-CU03-019 | RF04/RF11 | Listas: rechazo, motivo, aviso genérico y no central."""
    listas = ConsultorListasStub(
        resultado=ResultadoListas(coincidencia=True, listas=("SARLAFT",))
    )
    central = ConsultorCentralStub(reporte=_reporte())
    sistema = nuevos_sistema(listas=listas, central=central)
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.RECHAZADA
    assert resultado.decision == DecisionEvaluacion.RECHAZADA
    assert central.llamadas == 0
    assert any(
        evento.tipo == "EVALUACION" and "SARLAFT" in evento.detalle
        for evento in sistema.bitacora.listar()
    )
    assert sistema.notificador.decisiones[-1]["decision"] == "RECHAZADA"
    assert sistema.notificador.decisiones[-1]["motivo"] is None


def test_cp_cu03_020_timeout_de_central_pasa_a_revision_manual():
    """CP-CU03-020 | RF10 | Sin respuesta de central: revisión manual asignada."""
    central = ConsultorCentralStub(disponible=False)
    sistema = nuevos_sistema(central=central)
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.EN_REVISION_MANUAL
    assert resultado.revision_manual is True
    assert solicitud.analista_id
    assert solicitud.estado == EstadoSolicitud.EN_REVISION_MANUAL


def test_cp_cu03_021_aprobacion_persiste_evaluacion_y_notifica():
    """CP-CU03-021 | RF02/RF03 | Flujo aprobado: evaluación, estado y aviso."""
    sistema = nuevos_sistema(central=ConsultorCentralStub(reporte=_reporte()))
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.APROBADA
    assert solicitud.evaluacion is not None
    assert solicitud.evaluacion.decision == DecisionEvaluacion.APROBADA
    assert sistema.solicitudes.buscar(solicitud.numero).estado == EstadoSolicitud.APROBADA
    assert sistema.notificador.decisiones[-1]["decision"] == "APROBADA"


def test_cp_cu03_022_rechazo_por_puntaje_guarda_motivo_en_bitacora():
    """CP-CU03-022 | RF02/RF11 | Puntaje bajo: rechazo con motivo inmutable."""
    config = Configuracion(puntaje_minimo=700)
    sistema = nuevos_sistema(
        config=config, central=ConsultorCentralStub(reporte=_reporte())
    )
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.RECHAZADA
    assert resultado.motivo
    eventos = [e for e in sistema.bitacora.listar() if e.tipo == "EVALUACION"]
    assert eventos
    assert "puntaje" in eventos[-1].detalle.lower()


def test_cp_cu03_023_falla_de_notificacion_reintenta_por_canal_alterno():
    """CP-CU03-023 | RF03 | La decisión persiste aunque falle el canal principal."""
    notificador = NotificadorEnMemoria(fallar_decision_una_vez=True)
    sistema = nuevos_sistema(
        notificador=notificador,
        central=ConsultorCentralStub(reporte=_reporte()),
    )
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.APROBADA
    assert len(notificador.decisiones) == 2
    assert notificador.decisiones[0]["canal"] == "PRINCIPAL"
    assert notificador.decisiones[1]["canal"] == "ALTERNO"


def test_cp_cu03_024_evento_de_auditoria_es_inmutable_y_completo():
    """CP-CU03-024 | RNF05/RNF11 | Bitácora: fecha, usuario, resultado; frozen."""
    sistema = nuevos_sistema(central=ConsultorCentralStub(reporte=_reporte()))
    solicitud = solicitud_enviada(sistema)
    sistema.controlador_evaluacion.evaluar(solicitud.numero)

    evento = [e for e in sistema.bitacora.listar() if e.tipo == "EVALUACION"][-1]

    assert evento.fecha == FECHA_BASE
    assert evento.usuario
    assert evento.resultado == "APROBADA"
    with pytest.raises(FrozenInstanceError):
        evento.resultado = "OTRO"  # type: ignore[misc]


def test_cp_cu03_025_consulta_listas_antes_que_central():
    """CP-CU03-025 | RF04 | Orden del flujo: listas limpias → central."""
    listas = ConsultorListasStub(
        resultado=ResultadoListas(coincidencia=False, listas=())
    )
    central = ConsultorCentralStub(reporte=_reporte())
    sistema = nuevos_sistema(listas=listas, central=central)
    solicitud = solicitud_enviada(sistema)

    sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert listas.llamadas == 1
    assert central.llamadas == 1
    assert listas.orden < central.orden


def test_cp_cu03_026_solicitud_que_no_esta_enviada_no_se_evalua():
    """CP-CU03-026 | CU03 | Precondición: solo se evalúa una solicitud ENVIADA."""
    sistema = nuevos_sistema()
    solicitud = solicitud_enviada(sistema)
    solicitud.estado = EstadoSolicitud.APROBADA
    sistema.solicitudes.guardar(solicitud)

    with pytest.raises(EstadoSolicitudInvalido):
        sistema.controlador_evaluacion.evaluar(solicitud.numero)


def test_cp_cu03_027_decision_y_notificacion_ocurren_en_menos_de_30_segundos():
    """CP-CU03-027 | RF03/RNF01 | Reloj fijo: decisión y aviso en < 30 s."""
    sistema = nuevos_sistema(central=ConsultorCentralStub(reporte=_reporte()))
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.fecha_decision == FECHA_BASE
    assert resultado.fecha_notificacion == FECHA_BASE
    assert (resultado.fecha_notificacion - resultado.fecha_decision).total_seconds() < 30
