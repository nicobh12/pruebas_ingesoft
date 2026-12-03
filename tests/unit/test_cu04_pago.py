"""Pruebas unitarias del CU04 — Pagar cuota.

Trazabilidad: RF06, RF09, RF17, RF18, RF21 y RF25.
Cubre V(G)=2 de Cuota.valor_pendiente y V(G)=3 de Pago.confirmar.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from src.domain.cuota import Cuota
from src.domain.enums import CanalRecaudo, EstadoConciliacion, EstadoCredito, EstadoCuota
from src.domain.errores import FondosInsuficientes, PagoNoEnConciliacion
from src.domain.pago import Pago

from tests.support import D, FECHA_BASE, credito_directo


def _cuota(
    valor=D("500000"),
    *,
    numero: int = 1,
    estado: EstadoCuota = EstadoCuota.VIGENTE,
    vencimiento: date = date(2026, 1, 15),
) -> Cuota:
    return Cuota(
        numero=numero,
        valor=valor,
        fecha_vencimiento=vencimiento,
        estado=estado,
    )


def _pago(cuotas, monto=D("500000"), estado=EstadoConciliacion.EN_CONCILIACION) -> Pago:
    return Pago(
        id_transaccion="PAG-0001",
        credito_numero="CRE-0001",
        documento_cliente="1000000001",
        monto_pagado=monto,
        fecha_pago=FECHA_BASE,
        canal=CanalRecaudo.EFECTIVO,
        cuotas=list(cuotas),
        estado=estado,
    )


def test_cp_cu04_001_cuota_vigente_conserva_su_valor_pendiente():
    """CP-CU04-001 | RF18 | V(G) camino 1: cuota no pagada conserva el valor."""
    cuota = _cuota()

    assert cuota.valor_pendiente() == D("500000")


def test_cp_cu04_002_cuota_pagada_tiene_valor_pendiente_cero():
    """CP-CU04-002 | RF18 | V(G) camino 2: cuota pagada → valor pendiente 0."""
    cuota = _cuota(estado=EstadoCuota.PAGADA)

    assert cuota.valor_pendiente() == D("0")


def test_cp_cu04_003_sin_atraso_cuando_la_fecha_es_anterior_al_vencimiento():
    """CP-CU04-003 | RF06 | Sin mora antes de la fecha de vencimiento."""
    cuota = _cuota(vencimiento=date(2026, 1, 20))

    assert cuota.dias_atraso(date(2026, 1, 15)) == 0


def test_cp_cu04_004_dias_de_atraso_a_los_tres_dias():
    """CP-CU04-004 | RF06 | Valor límite de recordatorio: 3 días."""
    cuota = _cuota(vencimiento=date(2026, 1, 12))

    assert cuota.dias_atraso(date(2026, 1, 15)) == 3


def test_cp_cu04_005_dias_de_atraso_a_los_siete_dias():
    """CP-CU04-005 | RF06 | Valor límite de cobranza: 7 días."""
    cuota = _cuota(vencimiento=date(2026, 1, 8))

    assert cuota.dias_atraso(date(2026, 1, 15)) == 7


def test_cp_cu04_006_saldo_del_credito_es_la_suma_de_cuotas_pendientes():
    """CP-CU04-006 | RF18 | saldo_pendiente = suma de valor_pendiente()."""
    credito = credito_directo(total_cuotas=4, pagadas=3)

    assert credito.saldo_pendiente == D("250000")


def test_cp_cu04_007_porcentaje_pagado_inicia_en_cero():
    """CP-CU04-007 | RF09 | Crédito sin cuotas pagadas: 0 %."""
    credito = credito_directo(total_cuotas=4, pagadas=0)

    assert credito.porcentaje_pagado() == D("0.00")


def test_cp_cu04_008_porcentaje_pagado_al_75_por_ciento():
    """CP-CU04-008 | RF09 | Tres de cuatro cuotas pagadas: 75 %."""
    credito = credito_directo(total_cuotas=4, pagadas=3)

    assert credito.porcentaje_pagado() == D("0.75")


def test_cp_cu04_009_porcentaje_pagado_al_80_por_ciento():
    """CP-CU04-009 | RF09 | Cuatro de cinco cuotas pagadas: 80 %."""
    credito = credito_directo(total_cuotas=5, pagadas=4)

    assert credito.porcentaje_pagado() == D("0.80")


def test_cp_cu04_010_credito_sin_cuotas_pendientes_no_esta_activo():
    """CP-CU04-010 | RF23 | Un crédito totalmente pagado no está activo."""
    credito = credito_directo(total_cuotas=4, pagadas=4)

    assert credito.esta_activo() is False


def test_cp_cu04_011_cuotas_pendientes_excluye_pagadas_e_incluye_en_verificacion():
    """CP-CU04-011 | RF17/RF18 | Pendientes: no PAGADA; EN_VERIFICACION sigue."""
    primera = _cuota(numero=1, estado=EstadoCuota.PAGADA)
    segunda = _cuota(numero=2, estado=EstadoCuota.EN_VERIFICACION)
    tercera = _cuota(numero=3, estado=EstadoCuota.VIGENTE)
    credito = credito_directo(total_cuotas=3, pagadas=0)
    credito.cuotas = [primera, segunda, tercera]

    assert [cuota.numero for cuota in credito.cuotas_pendientes()] == [2, 3]


def test_cp_cu04_012_pago_de_dos_cuotas_marca_distribucion_pendiente():
    """CP-CU04-012 | RF21 | Un pago con N>1 cuotas: distribución pendiente."""
    cuotas = [_cuota(numero=1), _cuota(numero=2)]
    pago = _pago(cuotas, monto=D("1000000"))

    assert pago.total_cuotas() == D("1000000")
    assert pago.distribucion_pendiente is True


def test_cp_cu04_013_pago_confirmar_exitoso_marca_cuotas_pagadas():
    """CP-CU04-013 | RF18 | V(G) camino 1: estado y monto válidos → CONFIRMADO."""
    cuota = _cuota()
    pago = _pago([cuota])

    pago.confirmar()

    assert pago.estado == EstadoConciliacion.CONFIRMADO
    assert cuota.estado == EstadoCuota.PAGADA


def test_cp_cu04_014_pago_no_se_confirma_si_no_esta_en_conciliacion():
    """CP-CU04-014 | RF18 | V(G) camino 2: estado inválido → excepción."""
    pago = _pago([_cuota()], estado=EstadoConciliacion.CONFIRMADO)

    with pytest.raises(PagoNoEnConciliacion):
        pago.confirmar()


def test_cp_cu04_015_pago_no_se_confirma_si_falta_dinero():
    """CP-CU04-015 | RF18 | V(G) camino 3: monto < total → excepción."""
    pago = _pago([_cuota()], monto=D("499999.99"))

    with pytest.raises(FondosInsuficientes):
        pago.confirmar()


def test_cp_cu04_016_confirmar_actualiza_el_saldo_del_credito():
    """CP-CU04-016 | RF18 | Al confirmar, el saldo del crédito baja a cero."""
    credito = credito_directo(total_cuotas=1, pagadas=0)
    pago = _pago(credito.cuotas, monto=D("1000000"))
    for cuota in credito.cuotas:
        cuota.marcar_en_verificacion()

    pago.confirmar()

    assert credito.saldo_pendiente == D("0.00")


def test_cp_cu04_017_rechazar_pago_marca_cuotas_en_pago_rechazado():
    """CP-CU04-017 | RF18/RF25 | Pago rechazado: cuotas a PAGO_RECHAZADO."""
    cuota = _cuota()
    pago = _pago([cuota])
    cuota.marcar_en_verificacion()

    pago.rechazar("Fondos insuficientes")

    assert pago.estado == EstadoConciliacion.RECHAZADO
    assert pago.motivo_rechazo == "Fondos insuficientes"
    assert cuota.estado == EstadoCuota.PAGO_RECHAZADO


def test_cp_cu04_018_revertir_devuelve_cuotas_a_atrasadas_sin_borrar_pago():
    """CP-CU04-018 | RF25 | Reversión: cuota ATRASADA, pago conservado."""
    cuota = _cuota()
    pago = _pago([cuota])
    cuota.marcar_en_verificacion()
    pago.rechazar("Fondos insuficientes")

    pago.revertir_cuotas("SOP-001")

    assert pago.estado == EstadoConciliacion.RECHAZADO
    assert pago.id_transaccion == "PAG-0001"
    assert cuota.estado == EstadoCuota.ATRASADA
    assert pago.codigo_soporte == "SOP-001"
