"""Pruebas unitarias del CU02 — Solicitar crédito.

Trazabilidad: RF07, RF08, RF12, RF13 y reglas de cupo/plazo.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.domain.errores import (
    AutorizacionRequerida,
    ClienteNoValidado,
    DatosInvalidos,
)
from src.infrastructure.adaptadores import RelojFijo
from src.domain.calculadora import CalculadoraAmortizacion
from src.domain.configuracion import Configuracion
from src.domain.enums import EstadoCliente
from src.domain.politicas import CupoEstandar, CupoHistorialPositivo
from src.domain.simulador import SimuladorCredito

from tests.support import D, FECHA_BASE, cliente_directo, solicitud_directa


def test_cp_cu02_001_politica_estandar_es_tres_veces_ingreso_y_dos_millones():
    """CP-CU02-001 | RF07 | CupoEstandar: multiplicador 3 y tope $2.000.000."""
    politica = CupoEstandar()

    assert politica.multiplicador() == 3
    assert politica.tope_absoluto() == D("2000000")
    assert politica.limite_por_ingreso(D("600000")) == D("1800000")


def test_cp_cu02_002_monto_exactamente_tres_veces_el_ingreso_es_aceptado():
    """CP-CU02-002 | RF07 | Valor límite superior del multiplicador: inclusivo."""
    solicitud = solicitud_directa(
        monto=D("1800000"), ingreso=D("600000"), numero="SOL-RF07-01"
    )

    assert solicitud.respeta_limite() is True


def test_cp_cu02_003_un_centavo_sobre_tres_veces_el_ingreso_es_rechazado():
    """CP-CU02-003 | RF07 | V(G) camino 1: rechazo por límite de ingreso."""
    solicitud = solicitud_directa(
        monto=D("1800000.01"), ingreso=D("600000"), numero="SOL-RF07-02"
    )

    assert solicitud.respeta_limite() is False


def test_cp_cu02_004_monto_exactamente_en_el_tope_es_aceptado():
    """CP-CU02-004 | RF07 | Valor límite del tope absoluto: inclusivo."""
    solicitud = solicitud_directa(
        monto=D("2000000"), ingreso=D("1000000"), numero="SOL-RF07-03"
    )

    assert solicitud.respeta_limite() is True


def test_cp_cu02_005_un_centavo_sobre_el_tope_es_rechazado():
    """CP-CU02-005 | RF07 | V(G) camino 2: rechazo por tope absoluto."""
    solicitud = solicitud_directa(
        monto=D("2000000.01"), ingreso=D("1000000"), numero="SOL-RF07-04"
    )

    assert solicitud.respeta_limite() is False


def test_cp_cu02_006_monto_dentro_de_ambos_limites_es_aceptado():
    """CP-CU02-006 | RF07 | V(G) camino 3: aceptación."""
    solicitud = solicitud_directa(
        monto=D("1500000"), ingreso=D("1000000"), numero="SOL-RF07-05"
    )

    assert solicitud.respeta_limite() is True


def test_cp_cu02_007_historial_positivo_permite_cuatro_veces_el_ingreso():
    """CP-CU02-007 | RF08 | CupoHistorialPositivo: 4× ingreso dentro del tope."""
    solicitud = solicitud_directa(
        monto=D("1800000"),
        ingreso=D("450000"),
        historial_positivo=True,
        numero="SOL-RF08-01",
    )

    assert solicitud.respeta_limite() is True


def test_cp_cu02_008_historial_positivo_rechaza_sobre_cuatro_veces_el_ingreso():
    """CP-CU02-008 | RF08 | 4× ingreso + $0,01 se rechaza."""
    solicitud = solicitud_directa(
        monto=D("1800000.01"),
        ingreso=D("450000"),
        historial_positivo=True,
        numero="SOL-RF08-02",
    )

    assert solicitud.respeta_limite() is False


def test_cp_cu02_009_historial_positivo_mantiene_el_tope_de_dos_millones():
    """CP-CU02-009 | RF08 | El historial positivo no elimina el tope absoluto."""
    dentro = solicitud_directa(
        monto=D("2000000"),
        ingreso=D("600000"),
        historial_positivo=True,
        numero="SOL-RF08-03",
    )
    fuera = solicitud_directa(
        monto=D("2000000.01"),
        ingreso=D("600000"),
        historial_positivo=True,
        numero="SOL-RF08-04",
    )

    assert dentro.respeta_limite() is True
    assert fuera.respeta_limite() is False


def test_cp_cu02_010_monto_maximo_usa_el_menor_entre_ingreso_y_tope():
    """CP-CU02-010 | RF07/RF08 | monto_maximo_autorizado = min(4× o 3×, tope)."""
    cliente = cliente_directo(ingreso=D("400000"))

    assert cliente.calcular_monto_maximo(CupoEstandar()) == D("1200000")
    assert cliente.calcular_monto_maximo(CupoHistorialPositivo()) == D("1600000")

    cliente_rico = cliente_directo(ingreso=D("1000000"))
    assert cliente_rico.calcular_monto_maximo(CupoEstandar()) == D("2000000")


def test_cp_cu02_011_plazo_minimo_de_un_mes_es_valido():
    """CP-CU02-011 | CU02 | Valor límite inferior del plazo: 1 mes."""
    cliente = cliente_directo()

    solicitud = cliente.crear_solicitud(
        D("1000000"), 1, True, CupoEstandar(), numero="SOL-PLAZO-01"
    )

    assert solicitud.plazo_meses == 1


def test_cp_cu02_012_plazo_maximo_de_treinta_y_seis_meses_es_valido():
    """CP-CU02-012 | CU02 | Valor límite superior del plazo: 36 meses."""
    cliente = cliente_directo()

    solicitud = cliente.crear_solicitud(
        D("1000000"), 36, True, CupoEstandar(), numero="SOL-PLAZO-02"
    )

    assert solicitud.plazo_meses == 36


def test_cp_cu02_013_plazo_cero_es_invalido():
    """CP-CU02-013 | CU02 | Partición inválida: plazo 0."""
    cliente = cliente_directo()

    with pytest.raises(DatosInvalidos):
        cliente.crear_solicitud(
            D("1000000"), 0, True, CupoEstandar(), numero="SOL-PLAZO-03"
        )


def test_cp_cu02_014_plazo_mayor_a_treinta_y_seis_es_invalido():
    """CP-CU02-014 | CU02 | Partición inválida: plazo 37."""
    cliente = cliente_directo()

    with pytest.raises(DatosInvalidos):
        cliente.crear_solicitud(
            D("1000000"), 37, True, CupoEstandar(), numero="SOL-PLAZO-04"
        )


def test_cp_cu02_015_cliente_no_validado_no_puede_crear_solicitud():
    """CP-CU02-015 | CU02 | Precondición: cliente VALIDADA."""
    cliente = cliente_directo(estado=EstadoCliente.PENDIENTE)

    with pytest.raises(ClienteNoValidado):
        cliente.crear_solicitud(
            D("1000000"), 12, True, CupoEstandar(), numero="SOL-PRE-01"
        )


def test_cp_cu02_016_sin_autorizacion_de_centrales_no_se_envia():
    """CP-CU02-016 | CU02 | La autorización de consultas es obligatoria al enviar."""
    solicitud = solicitud_directa(
        autorizacion=False, numero="SOL-AUT-01"
    )

    with pytest.raises(AutorizacionRequerida):
        solicitud.marcar_enviada(FECHA_BASE)


def test_cp_cu02_017_simulacion_expone_cuota_y_total_coherentes():
    """CP-CU02-017 | RF12 | Cuota y total a pagar presentes y coherentes."""
    calculadora = CalculadoraAmortizacion()
    simulador = SimuladorCredito(calculadora=calculadora, config=Configuracion())
    cliente = cliente_directo(ingreso=D("1000000"))

    simulacion = simulador.simular(
        D("1500000"), 12, cliente, CupoEstandar()
    )
    cuota_esperada = calculadora.calcular_cuota(D("1500000"), D("0.02"), 12)

    assert simulacion.cuota_mensual == cuota_esperada
    assert simulacion.total_a_pagar == (cuota_esperada * 12).quantize(D("0.01"))
    assert simulacion.cuota_mensual > 0
    assert simulacion.total_a_pagar >= simulacion.cuota_mensual


def test_cp_cu02_018_simulacion_ajusta_al_maximo_autorizado():
    """CP-CU02-018 | RF07/RF12 | Monto sobre cupo: ajuste y aviso al usuario."""
    simulador = SimuladorCredito(
        calculadora=CalculadoraAmortizacion(), config=Configuracion()
    )
    cliente = cliente_directo(ingreso=D("1000000"))

    simulacion = simulador.simular(
        D("2500000"), 12, cliente, CupoEstandar()
    )

    assert simulacion.monto == D("2000000")
    assert simulacion.ajustado is True
    assert "máximo" in simulacion.mensaje_ajuste.lower()


def test_cp_cu02_019_explicacion_de_tasa_incluye_tasa_ea_y_valor():
    """CP-CU02-019 | RF13 | La explicación de la tasa es legible y no vacía."""
    simulador = SimuladorCredito(
        calculadora=CalculadoraAmortizacion(), config=Configuracion()
    )
    cliente = cliente_directo()

    simulacion = simulador.simular(D("1500000"), 12, cliente, CupoEstandar())

    assert simulacion.explicacion_tasa
    assert "E.A." in simulacion.explicacion_tasa
    assert "2" in simulacion.explicacion_tasa


def test_cp_cu02_020_simulacion_en_el_maximo_no_marca_ajuste():
    """CP-CU02-020 | RF07 | Valor límite: monto == máximo no requiere ajuste."""
    simulador = SimuladorCredito(
        calculadora=CalculadoraAmortizacion(), config=Configuracion()
    )
    cliente = cliente_directo(ingreso=D("1000000"))

    simulacion = simulador.simular(D("2000000"), 12, cliente, CupoEstandar())

    assert simulacion.ajustado is False
