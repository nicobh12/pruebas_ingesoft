"""Ampliaciones post-construcción de sistema para CU01."""

from __future__ import annotations

import pytest

from src.domain.enums import EstadoCliente
from src.domain.errores import KYCEnRevisionManual, KYCRechazado, OtpInvalido
from src.infrastructure.adaptadores import ProveedorKYCStub

from tests.support import datos_registro, imagenes_ok, nuevos_sistema


def _solicitar_codigo(sistema):
    datos = datos_registro()
    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, datos.autorizacion_datos
    )
    return datos, sistema.otp.codigo_actual


def test_cp_post_020_system_cu01_otp_invalido_no_persiste_cliente():
    """CP-POST-020 | CU01 | Un OTP incorrecto impide el alta integrada."""
    sistema = nuevos_sistema()
    datos, _ = _solicitar_codigo(sistema)

    with pytest.raises(OtpInvalido):
        sistema.controlador_registro.registrar(
            datos, imagenes_ok(), "000000"
        )

    assert sistema.clientes.buscar_por_documento(datos.numero_documento) is None
    assert sistema.kyc.llamadas == []


def test_cp_post_021_system_cu01_otp_expirado_no_persiste_cliente():
    """CP-POST-021 | CU01 | Un OTP expirado impide el alta integrada."""
    sistema = nuevos_sistema()
    datos, codigo = _solicitar_codigo(sistema)
    assert codigo is not None
    sistema.reloj.avanzar(minutos=4)

    with pytest.raises(OtpInvalido):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    assert sistema.clientes.buscar_por_documento(datos.numero_documento) is None
    assert sistema.kyc.llamadas == []


def test_cp_post_022_system_cu01_tercer_fallo_kyc_persiste_revision_manual():
    """CP-POST-022 | RF01 | Tres fallos KYC dejan el cliente en revisión."""
    sistema = nuevos_sistema(
        kyc=ProveedorKYCStub(resultados=[False, False, False])
    )
    datos, codigo = _solicitar_codigo(sistema)
    assert codigo is not None
    assert sistema.controlador_registro.verificar_codigo(
        datos.celular, codigo
    )

    with pytest.raises(KYCRechazado):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    with pytest.raises(KYCRechazado):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    with pytest.raises(KYCEnRevisionManual):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    cliente = sistema.clientes.buscar_por_documento(datos.numero_documento)
    assert cliente is not None
    assert cliente.estado == EstadoCliente.EN_REVISION_MANUAL
    assert cliente.intentos_kyc == 3
    assert cliente.esta_validado() is False
    assert len(sistema.kyc.llamadas) == 3
    fallos = [
        evento
        for evento in sistema.bitacora.listar()
        if evento.tipo == "KYC_FALLIDO"
    ]
    assert len(fallos) == 3
    assert not any(
        evento.tipo == "CLIENTE_VALIDADO"
        for evento in sistema.bitacora.listar()
    )
