"""Regresión post-construcción para RF09 y capital amortizado."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.domain.calculadora import CalculadoraAmortizacion
from src.domain.credito import Credito
from src.domain.cuota import Cuota
from src.domain.enums import EstadoCredito
from src.domain.errores import CreditoActivoBloquea
from tests.support import D, nuevos_sistema, registrar_cliente


_ESCENARIOS = (
    (
        (D("3000"), D("2999"), D("2000"), D("2001")),
        D("0.7999"),
        False,
    ),
    (
        (D("3000"), D("2999"), D("2001"), D("2000")),
        D("0.8"),
        True,
    ),
    (
        (D("3000"), D("3000"), D("2001"), D("1999")),
        D("0.8001"),
        True,
    ),
)


def _credito_con_abonos(capital_programado: tuple[Decimal, ...]) -> Credito:
    cuotas = []
    for numero, abono_capital in enumerate(capital_programado, start=1):
        cuota = Cuota(
            numero=numero,
            valor=abono_capital + D("1000"),
            fecha_vencimiento=date(2026, numero, 1),
            abono_capital=abono_capital,
        )
        if numero < len(capital_programado):
            cuota.marcar_pagada()
        cuotas.append(cuota)

    return Credito(
        numero="CRE-RF09",
        documento_cliente="1000000001",
        monto_aprobado=D("10000"),
        tasa_mensual=D("0.02"),
        fecha_desembolso=date(2026, 1, 1),
        cuotas=cuotas,
        estado=EstadoCredito.ACTIVO,
    )


@pytest.mark.parametrize(
    ("capital_programado", "porcentaje_esperado"),
    tuple((capital, porcentaje) for capital, porcentaje, _ in _ESCENARIOS),
    ids=("79.99-por-ciento", "80-por-ciento", "80.01-por-ciento"),
)
def test_rf09_porcentaje_se_calcula_sobre_capital_y_respeta_umbral(
    capital_programado: tuple[Decimal, ...],
    porcentaje_esperado: Decimal,
):
    """CP-CU04-046 | El total de cuotas incluye interés; RF09 usa capital."""
    credito = _credito_con_abonos(capital_programado)

    assert credito.porcentaje_pagado() == porcentaje_esperado


@pytest.mark.parametrize(
    ("capital_programado", "elegible"),
    tuple((capital, elegible) for capital, _, elegible in _ESCENARIOS),
    ids=("79.99-bloquea", "80-permite", "80.01-permite"),
)
def test_rf09_elegibilidad_de_cu02_usa_capital_amortizado(
    capital_programado: tuple[Decimal, ...],
    elegible: bool,
):
    """CP-CU02-036 | Menos del 80 % bloquea; 80 % o más permite."""
    sistema = nuevos_sistema()
    registrar_cliente(sistema)
    sistema.creditos.guardar(_credito_con_abonos(capital_programado))

    if not elegible:
        with pytest.raises(CreditoActivoBloquea):
            sistema.controlador_solicitud.registrar(
                "1000000001",
                D("1500000"),
                12,
                D("1000000"),
                "EMPLEADO",
                True,
            )
        assert sistema.solicitudes.por_documento("1000000001") == []
        return

    solicitud = sistema.controlador_solicitud.registrar(
        "1000000001",
        D("1500000"),
        12,
        D("1000000"),
        "EMPLEADO",
        True,
    )

    assert solicitud.estado.value == "ENVIADA"


def test_amortizacion_francesa_registra_abonos_a_capital_desiguales():
    """CP-CU04-047 | El capital total se conserva y se amortiza desigualmente."""
    cuotas = CalculadoraAmortizacion().generar_cuotas(
        D("10000"), D("0.02"), 4, date(2026, 1, 1)
    )
    abonos = [cuota.abono_capital for cuota in cuotas]

    assert sum(abonos, D("0")) == D("10000")
    assert all(
        actual < siguiente for actual, siguiente in zip(abonos, abonos[1:])
    )
