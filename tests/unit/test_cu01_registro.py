"""Pruebas unitarias del CU01 — Registrar cliente.

Trazabilidad: RF01 (KYC) y RF14 (autorización de tratamiento de datos).
"""

from __future__ import annotations

from decimal import Decimal

from src.domain.cliente import Cliente
from src.domain.enums import EstadoCliente

from tests.support import FECHA_BASE, cliente_directo

D = Decimal


def test_cp_cu01_001_autorizacion_registra_fecha_version_y_consentimiento():
    """CP-CU01-001 | RF14 | autorizar_tratamiento guarda fecha, versión y aceptación."""
    cliente = cliente_directo(autorizacion=False)

    assert cliente.autorizacion_datos is False

    cliente.autorizar_tratamiento(FECHA_BASE, "1.0")

    assert cliente.autorizacion_datos is True
    assert cliente.fecha_autorizacion == FECHA_BASE
    assert cliente.version_politica == "1.0"


def test_cp_cu01_002_primer_fallo_kyc_deja_cliente_pendiente_con_un_intento():
    """CP-CU01-002 | RF01 | V(G) camino 1: fallo no terminal, intentos=1."""
    cliente = cliente_directo(estado=EstadoCliente.PENDIENTE)

    cliente.registrar_intento_kyc(False)

    assert cliente.estado == EstadoCliente.PENDIENTE
    assert cliente.intentos_kyc == 1
    assert cliente.esta_validado() is False


def test_cp_cu01_003_segundo_fallo_kyc_deja_cliente_pendiente_con_dos_intentos():
    """CP-CU01-003 | RF01 | V(G) camino 2: fallo no terminal, intentos=2."""
    cliente = cliente_directo(estado=EstadoCliente.PENDIENTE)
    cliente.registrar_intento_kyc(False)

    cliente.registrar_intento_kyc(False)

    assert cliente.estado == EstadoCliente.PENDIENTE
    assert cliente.intentos_kyc == 2


def test_cp_cu01_004_tercer_fallo_kyc_pasa_a_revision_manual():
    """CP-CU01-004 | RF01 | V(G) camino 3: tercer fallo → EN_REVISION_MANUAL."""
    cliente = cliente_directo(estado=EstadoCliente.PENDIENTE)
    cliente.registrar_intento_kyc(False)
    cliente.registrar_intento_kyc(False)

    cliente.registrar_intento_kyc(False)

    assert cliente.estado == EstadoCliente.EN_REVISION_MANUAL
    assert cliente.intentos_kyc == 3
    assert cliente.esta_validado() is False


def test_cp_cu01_005_kyc_exitoso_deja_cliente_validado():
    """CP-CU01-005 | RF01 | Validación biométrica exitosa → VALIDADA."""
    cliente = cliente_directo(estado=EstadoCliente.PENDIENTE)

    cliente.registrar_intento_kyc(True)

    assert cliente.estado == EstadoCliente.VALIDADA
    assert cliente.esta_validado() is True


def test_cp_cu01_006_cliente_en_revision_manual_no_esta_validado():
    """CP-CU01-006 | RF01/RF14 | Revisión manual no habilita el flujo automático."""
    cliente = cliente_directo(estado=EstadoCliente.EN_REVISION_MANUAL)

    assert cliente.esta_validado() is False
