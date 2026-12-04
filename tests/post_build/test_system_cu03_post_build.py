"""Ampliaciones post-construcción de sistema para CU03."""

from __future__ import annotations

from src.domain.enums import DecisionEvaluacion, EstadoSolicitud
from src.domain.evaluacion import ReporteCentral, ResultadoListas
from src.infrastructure.adaptadores import (
    ConsultorCentralStub,
    ConsultorListasStub,
    NotificadorEnMemoria,
)

from tests.support import D, nuevos_sistema, registrar_cliente


def _crear_solicitud_enviada(sistema):
    cliente = registrar_cliente(sistema)
    return sistema.controlador_solicitud.registrar(
        cliente.numero_documento,
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
        True,
    )


def test_cp_post_027_system_cu03_lista_restrictiva_rechaza_y_notifica_generico():
    """CP-POST-027 | RF04/RF11 | Coincidencia se persiste y notifica sin detalle."""
    listas = ConsultorListasStub(
        resultado=ResultadoListas(
            coincidencia=True, listas=("SARLAFT",)
        )
    )
    central = ConsultorCentralStub(
        reporte=ReporteCentral(
            puntaje=800, moras_12m=0, endeudamiento=D("0")
        )
    )
    sistema = nuevos_sistema(listas=listas, central=central)
    solicitud = _crear_solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.RECHAZADA
    assert resultado.decision == DecisionEvaluacion.RECHAZADA
    assert resultado.notificado is True
    assert sistema.solicitudes.buscar(solicitud.numero).estado == EstadoSolicitud.RECHAZADA
    assert sistema.solicitudes.buscar(solicitud.numero).evaluacion is not None
    assert central.llamadas == 0
    assert sistema.notificador.decisiones[-1]["decision"] == "RECHAZADA"
    assert sistema.notificador.decisiones[-1]["motivo"] is None
    assert any(
        evento.tipo == "EVALUACION"
        and "SARLAFT" in evento.detalle
        for evento in sistema.bitacora.listar()
    )


def test_cp_post_028_system_cu03_fallo_de_notificacion_reintenta_canal_alterno():
    """CP-POST-028 | RF03 | La evaluación persiste y se notifica por canal alterno."""
    notificador = NotificadorEnMemoria(fallar_decision_una_vez=True)
    central = ConsultorCentralStub(
        reporte=ReporteCentral(
            puntaje=800, moras_12m=0, endeudamiento=D("0")
        )
    )
    sistema = nuevos_sistema(notificador=notificador, central=central)
    solicitud = _crear_solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.estado == EstadoSolicitud.APROBADA
    assert resultado.notificado is True
    assert sistema.solicitudes.buscar(solicitud.numero).estado == EstadoSolicitud.APROBADA
    assert sistema.solicitudes.buscar(solicitud.numero).evaluacion is not None
    assert [envio["canal"] for envio in notificador.decisiones] == [
        "PRINCIPAL",
        "ALTERNO",
    ]
