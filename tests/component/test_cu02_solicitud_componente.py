"""Pruebas de componente del CU02 — Solicitar crédito.

Trazabilidad: RF05, RF09, RF12, RF15, RF16 y defensa de cupo en backend.
"""

from __future__ import annotations

import pytest

from src.domain.enums import EstadoSolicitud
from src.domain.errores import CreditoActivoBloquea, MontoExcedeCupo, OtpInvalido

from tests.support import (
    D,
    credito_directo,
    nuevos_sistema,
    registrar_cliente,
    solicitud_directa,
)


def _registrar(
    sistema,
    documento: str = "1000000001",
    monto=D("1500000"),
    *,
    asesor: str | None = None,
    otp: str | None = None,
):
    return sistema.controlador_solicitud.registrar(
        documento,
        monto,
        12,
        D("1000000"),
        "EMPLEADO",
        True,
        asesor,
        otp,
    )


def test_cp_cu02_021_registro_exitoso_persiste_enviada_y_publica_evento():
    """CP-CU02-021 | CU02 | Alta de solicitud: ENVIADA, repositorio y evento."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    solicitud = _registrar(sistema)

    assert solicitud.estado == EstadoSolicitud.ENVIADA
    assert sistema.solicitudes.buscar(solicitud.numero) is solicitud
    assert "SolicitudEnviada" in sistema.eventos.tipos


def test_cp_cu02_022_credito_activo_al_75_por_ciento_bloquea_la_solicitud():
    """CP-CU02-022 | RF09 | Saldo pagado 75 % < 80 %: se bloquea."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.creditos.guardar(
        credito_directo(total_cuotas=4, pagadas=3)
    )

    with pytest.raises(CreditoActivoBloquea):
        _registrar(sistema)

    assert sistema.solicitudes.por_documento("1000000001") == []


def test_cp_cu02_023_credito_activo_al_80_por_ciento_permite_la_solicitud():
    """CP-CU02-023 | RF09 | Umbral inclusivo: 80 % pagado permite solicitar."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.creditos.guardar(
        credito_directo(total_cuotas=5, pagadas=4)
    )

    solicitud = _registrar(sistema)

    assert solicitud.estado == EstadoSolicitud.ENVIADA


def test_cp_cu02_024_sin_credito_activo_permite_la_solicitud():
    """CP-CU02-024 | RF09 | Sin crédito activo no hay bloqueo."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.creditos.guardar(
        credito_directo(total_cuotas=4, pagadas=4)
    )

    solicitud = _registrar(sistema)

    assert solicitud.estado == EstadoSolicitud.ENVIADA


def test_cp_cu02_025_modo_asistido_sin_otp_bloquea():
    """CP-CU02-025 | RF16 | Diligenciamiento por asesor exige OTP."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    with pytest.raises(OtpInvalido):
        _registrar(sistema, asesor="ASESOR-1", otp=None)


def test_cp_cu02_026_modo_asistido_con_otp_invalido_bloquea():
    """CP-CU02-026 | RF16 | OTP incorrecto no permite enviar."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    sistema.otp.enviar(cliente.celular)

    with pytest.raises(OtpInvalido):
        _registrar(sistema, asesor="ASESOR-1", otp="000000")


def test_cp_cu02_027_modo_asistido_con_otp_valido_permite():
    """CP-CU02-027 | RF16 | OTP válido del titular permite enviar."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    sistema.otp.enviar(cliente.celular)

    solicitud = _registrar(
        sistema, asesor="ASESOR-1", otp=sistema.otp.codigo_actual
    )

    assert solicitud.estado == EstadoSolicitud.ENVIADA
    assert solicitud.asesor_id == "ASESOR-1"


def test_cp_cu02_028_borrador_se_recupera_a_las_71_horas():
    """CP-CU02-028 | RF15 | Dentro de 72 h el borrador sigue disponible."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.controlador_solicitud.guardar_borrador(
        "1000000001", D("1500000"), 12, D("1000000"), "EMPLEADO"
    )

    sistema.reloj.avanzar(horas=71)
    borrador = sistema.controlador_solicitud.recuperar_borrador("1000000001")

    assert borrador is not None
    assert borrador.estado == EstadoSolicitud.BORRADOR


def test_cp_cu02_029_borrador_expira_a_las_73_horas():
    """CP-CU02-029 | RF15 | Pasadas 72 h el borrador ya no se recupera."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.controlador_solicitud.guardar_borrador(
        "1000000001", D("1500000"), 12, D("1000000"), "EMPLEADO"
    )

    sistema.reloj.avanzar(horas=73)

    assert sistema.controlador_solicitud.recuperar_borrador("1000000001") is None


def _guardar_solicitud_panel(
    sistema,
    numero: str,
    *,
    asesor: str,
    zona: str,
    estado: EstadoSolicitud,
):
    solicitud = solicitud_directa(
        numero=numero,
        documento=f"DOC-{numero}",
        zona=zona,
        estado=estado,
        asesor=asesor,
    )
    sistema.clientes.guardar(solicitud.cliente)
    sistema.solicitudes.guardar(solicitud)


def test_cp_cu02_030_panel_solo_muestra_pendientes_de_la_zona_del_asesor():
    """CP-CU02-030 | RF05 | Panel: solo pendientes, zona y asesor correctos."""
    sistema = nuevos_sistema()
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-01", asesor="A1", zona="NORTE",
        estado=EstadoSolicitud.ENVIADA,
    )
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-02", asesor="A1", zona="NORTE",
        estado=EstadoSolicitud.PENDIENTE_DOCUMENTOS,
    )
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-03", asesor="A1", zona="NORTE",
        estado=EstadoSolicitud.APROBADA,
    )
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-04", asesor="A1", zona="SUR",
        estado=EstadoSolicitud.ENVIADA,
    )
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-05", asesor="A2", zona="NORTE",
        estado=EstadoSolicitud.ENVIADA,
    )

    panel = sistema.servicio_panel.solicitudes_pendientes("A1", "NORTE")

    assert {solicitud.numero for solicitud in panel} == {
        "SOL-PANEL-01",
        "SOL-PANEL-02",
    }


def test_cp_cu02_031_panel_no_filtra_solicitudes_de_otros_asesores():
    """CP-CU02-031 | RF05 | Un asesor no ve solicitudes de otro asesor."""
    sistema = nuevos_sistema()
    _guardar_solicitud_panel(
        sistema, "SOL-PANEL-06", asesor="A2", zona="NORTE",
        estado=EstadoSolicitud.ENVIADA,
    )

    panel = sistema.servicio_panel.solicitudes_pendientes("A1", "NORTE")

    assert panel == []


def test_cp_cu02_032_backend_rechaza_monto_sobre_el_cupo():
    """CP-CU02-032 | RF07 | Defensa en profundidad: monto > cupo no se envía."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)

    with pytest.raises(MontoExcedeCupo):
        _registrar(sistema, monto=D("2500000"))

    assert sistema.solicitudes.por_documento("1000000001") == []
