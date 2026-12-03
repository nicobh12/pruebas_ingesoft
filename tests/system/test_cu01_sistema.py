"""Pruebas de sistema del CU01 — Registrar cliente.

Trazabilidad: CU01, RF01, RF14 y RNF08.
"""

from __future__ import annotations

from tests.support import nuevos_sistema, registrar_cliente


def test_cp_cu01_015_alta_completa_por_controlador_persiste_cliente_validado():
    """CP-CU01-015 | CU01/RF14 | Flujo de sistema de alta completo y auditable."""
    sistema = nuevos_sistema()

    cliente = registrar_cliente(sistema)

    assert cliente.esta_validado() is True
    assert cliente.celular_verificado is True
    assert cliente.autorizacion_datos is True
    assert sistema.clientes.buscar_por_documento(cliente.numero_documento) is cliente
    assert any(
        evento.tipo == "CLIENTE_VALIDADO"
        for evento in sistema.bitacora.listar()
    )
