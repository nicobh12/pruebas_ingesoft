"""Pruebas de componente del CU01 — Registrar cliente.

Trazabilidad: RF01, RF14, RNF02 y RNF08.
"""

from __future__ import annotations

import pytest

from src.domain.enums import EstadoCliente
from src.domain.errores import (
    AutorizacionRequerida,
    DocumentoDuplicado,
    ImagenExcedida,
    KYCEnRevisionManual,
    KYCRechazado,
    OtpInvalido,
)
from src.infrastructure.adaptadores import (
    CifradorSimulado,
    CompresorImagenesStub,
    ProveedorKYCStub,
)

from tests.support import datos_registro, imagenes_ok, nuevos_sistema, registrar_cliente


def _solicitar_y_verificar(sistema, datos, codigo: str | None = None) -> str:
    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, datos.autorizacion_datos
    )
    codigo = codigo or sistema.otp.codigo_actual
    sistema.controlador_registro.verificar_codigo(datos.celular, codigo)
    return codigo


def test_cp_cu01_007_sin_autorizacion_no_se_envia_otp():
    """CP-CU01-007 | RF14 | La autorización es obligatoria antes del OTP."""
    sistema = nuevos_sistema()
    datos = datos_registro(autorizacion=False)

    with pytest.raises(AutorizacionRequerida):
        sistema.controlador_registro.solicitar_codigo(
            datos.celular, datos.correo, datos.autorizacion_datos
        )

    assert sistema.otp.enviados == []


def test_cp_cu01_008_codigo_otp_invalido_no_crea_cliente():
    """CP-CU01-008 | CU01 | OTP incorrecto: se rechaza y no hay cliente."""
    sistema = nuevos_sistema()
    datos = datos_registro()
    _solicitar_y_verificar(sistema, datos)

    with pytest.raises(OtpInvalido):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), "000000")

    assert sistema.clientes.buscar_por_documento(datos.numero_documento) is None


def test_cp_cu01_009_otp_expirado_y_reenvio_genera_codigo_nuevo():
    """CP-CU01-009 | CU01 | A los 3 minutos expira; el reenvío entrega otro código."""
    sistema = nuevos_sistema()
    datos = datos_registro()
    primer_codigo = _solicitar_y_verificar(sistema, datos)

    sistema.reloj.avanzar(minutos=4)

    with pytest.raises(OtpInvalido):
        sistema.controlador_registro.verificar_codigo(datos.celular, primer_codigo)

    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, True
    )
    segundo_codigo = sistema.otp.codigo_actual
    assert segundo_codigo != primer_codigo
    assert sistema.controlador_registro.verificar_codigo(
        datos.celular, segundo_codigo
    )


def test_cp_cu01_010_imagen_que_supera_300kb_se_rechaza_antes_de_kyc():
    """CP-CU01-010 | RNF08 | Imagen comprimida > 300 KB: no se llama a KYC."""
    sistema = nuevos_sistema(
        compresor=CompresorImagenesStub(tamano_salida=300 * 1024 + 1),
        kyc=ProveedorKYCStub(),
    )
    datos = datos_registro()
    codigo = _solicitar_y_verificar(sistema, datos)

    with pytest.raises(ImagenExcedida):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    assert sistema.kyc.llamadas == []
    assert sistema.clientes.buscar_por_documento(datos.numero_documento) is None


def test_cp_cu01_011_tres_fallos_kyc_dejan_caso_en_revision_manual():
    """CP-CU01-011 | RF01 | Tercer fallo biométrico: EN_REVISION_MANUAL persistido."""
    sistema = nuevos_sistema(
        kyc=ProveedorKYCStub(resultados=[False, False, False])
    )
    datos = datos_registro()
    codigo = _solicitar_y_verificar(sistema, datos)

    with pytest.raises(KYCRechazado) as primero:
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    assert primero.value.intentos_restantes == 2

    with pytest.raises(KYCRechazado) as segundo:
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    assert segundo.value.intentos_restantes == 1

    with pytest.raises(KYCEnRevisionManual):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    cliente = sistema.clientes.buscar_por_documento(datos.numero_documento)
    assert cliente is not None
    assert cliente.estado == EstadoCliente.EN_REVISION_MANUAL
    assert cliente.intentos_kyc == 3
    assert cliente.esta_validado() is False


def test_cp_cu01_012_kyc_exitoso_tras_dos_fallos_valida_al_cliente():
    """CP-CU01-012 | RF01 | El intento exitoso cierra el caso como VALIDADA."""
    sistema = nuevos_sistema(
        kyc=ProveedorKYCStub(resultados=[False, False, True])
    )
    datos = datos_registro()
    codigo = _solicitar_y_verificar(sistema, datos)

    with pytest.raises(KYCRechazado):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    with pytest.raises(KYCRechazado):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    cliente = sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    assert cliente.estado == EstadoCliente.VALIDADA
    assert cliente.intentos_kyc == 3
    assert cliente.esta_validado() is True
    assert sistema.clientes.buscar_por_documento(datos.numero_documento) is cliente


def test_cp_cu01_013_documento_ya_validado_no_se_duplica():
    """CP-CU01-013 | CU01 | Documento validado: se rechaza el duplicado."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    datos = datos_registro()
    codigo = _solicitar_y_verificar(sistema, datos)

    with pytest.raises(DocumentoDuplicado):
        sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)


def test_cp_cu01_014_comprime_cifra_y_entrega_imagenes_pequenas_a_kyc():
    """CP-CU01-014 | RNF02/RNF08 | Orden: comprimir → cifrar → KYC; ≤300 KB."""
    compresor = CompresorImagenesStub(tamano_salida=1024)
    cifrador = CifradorSimulado()
    kyc = ProveedorKYCStub()
    sistema = nuevos_sistema(compresor=compresor, cifrador=cifrador, kyc=kyc)
    datos = datos_registro()
    codigo = _solicitar_y_verificar(sistema, datos)

    sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)

    assert len(compresor.llamadas) == 3
    assert len(cifrador.llamadas) == 3
    assert len(kyc.llamadas) == 1
    for imagen in kyc.imagenes_recibidas[-1]:
        assert len(imagen) <= 300 * 1024
    assert compresor.orden < cifrador.orden < kyc.orden


