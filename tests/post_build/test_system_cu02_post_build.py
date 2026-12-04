"""Ampliaciones post-construcción de sistema para CU02."""

from __future__ import annotations

import pytest

from src.domain.enums import EstadoSolicitud
from src.domain.errores import OtpInvalido

from tests.support import D, nuevos_sistema, registrar_cliente


def _registrar_asistida(sistema, cliente, otp):
    return sistema.controlador_solicitud.registrar(
        cliente.numero_documento,
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
        True,
        "ASESOR-01",
        otp,
    )


def test_cp_post_023_system_cu02_modo_asistido_sin_otp_no_crea_solicitud():
    """CP-POST-023 | RF16 | Sin OTP, la solicitud asistida no se envía."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)

    with pytest.raises(OtpInvalido):
        _registrar_asistida(sistema, cliente, None)

    assert sistema.solicitudes.por_documento(cliente.numero_documento) == []
    assert sistema.eventos.tipos == []


def test_cp_post_024_system_cu02_modo_asistido_otp_invalido_no_crea_solicitud():
    """CP-POST-024 | RF16 | OTP incorrecto no publica ni persiste solicitud."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    sistema.otp.enviar(cliente.celular)

    with pytest.raises(OtpInvalido):
        _registrar_asistida(sistema, cliente, "000000")

    assert sistema.solicitudes.por_documento(cliente.numero_documento) == []
    assert sistema.eventos.tipos == []


def test_cp_post_025_system_cu02_borrador_se_recupera_antes_de_72_horas():
    """CP-POST-025 | RF15 | El borrador integrado sigue disponible a las 71 h."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    borrador = sistema.controlador_solicitud.guardar_borrador(
        cliente.numero_documento,
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
    )
    assert sistema.solicitudes.buscar(borrador.numero) is borrador

    sistema.reloj.avanzar(horas=71)
    recuperado = sistema.controlador_solicitud.recuperar_borrador(
        cliente.numero_documento
    )

    assert recuperado is borrador
    assert recuperado.estado == EstadoSolicitud.BORRADOR


def test_cp_post_026_system_cu02_borrador_expirado_no_se_recupera():
    """CP-POST-026 | RF15 | A las 73 h el controlador no recupera el borrador."""
    sistema = nuevos_sistema()
    cliente = registrar_cliente(sistema)
    borrador = sistema.controlador_solicitud.guardar_borrador(
        cliente.numero_documento,
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
    )
    assert sistema.solicitudes.buscar(borrador.numero) is borrador
    sistema.reloj.avanzar(horas=73)

    recuperado = sistema.controlador_solicitud.recuperar_borrador(
        cliente.numero_documento
    )

    assert recuperado is None
