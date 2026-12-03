"""Pruebas unitarias del CU03 — Evaluar solicitud.

Trazabilidad: RF02, RF04, RF10 y RF11. Cubre V(G)=4 de EvaluadorRiesgo.decidir.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.domain.enums import DecisionEvaluacion, EstadoSolicitud
from src.domain.errores import DatosInvalidos, MotivoRechazoRequerido
from src.domain.evaluacion import Evaluacion, ReporteCentral, ResultadoListas
from src.domain.evaluador import EvaluadorRiesgo
from src.domain.scoring import MotorScoring
from tests.support import D, FECHA_BASE, MotorFijo, cliente_directo, solicitud_directa


def _reporte(*, moras: int = 0, endeudamiento=Decimal("0")) -> ReporteCentral:
    return ReporteCentral(
        puntaje=800, moras_12m=moras, endeudamiento=endeudamiento
    )


def test_cp_cu03_001_scoring_de_perfil_bueno_esta_en_rango_y_sobre_el_minimo():
    """CP-CU03-001 | RF02 | Perfil bueno: puntaje en [0,1000] y ≥ 600."""
    cliente = cliente_directo(ingreso=D("2000000"), historial_positivo=True)
    solicitud = solicitud_directa(ingreso=D("2000000"))

    puntaje = MotorScoring().calcular(cliente, solicitud, _reporte())

    assert 0 <= puntaje <= 1000
    assert puntaje >= 600


def test_cp_cu03_002_scoring_de_perfil_malo_esta_en_rango_y_bajo_el_minimo():
    """CP-CU03-002 | RF02 | Perfil malo: puntaje en [0,1000] y < 600."""
    cliente = cliente_directo(ingreso=D("300000"), historial_positivo=False)
    solicitud = solicitud_directa(ingreso=D("300000"))

    puntaje = MotorScoring().calcular(
        cliente, solicitud, _reporte(moras=6, endeudamiento=D("0.9"))
    )

    assert 0 <= puntaje <= 1000
    assert puntaje < 600


def test_cp_cu03_003_mas_ingreso_no_reduce_el_puntaje():
    """CP-CU03-003 | RF02 | Monotonía: mayor ingreso no empeora el score."""
    bajo = cliente_directo(ingreso=D("400000"))
    alto = cliente_directo(ingreso=D("1200000"))
    solicitud = solicitud_directa(ingreso=D("400000"))
    motor = MotorScoring()

    assert motor.calcular(alto, solicitud, _reporte()) >= motor.calcular(
        bajo, solicitud, _reporte()
    )


def test_cp_cu03_004_mas_moras_reduce_el_puntaje():
    """CP-CU03-004 | RF02 | Más moras en 12 meses => menor puntaje."""
    cliente = cliente_directo(ingreso=D("1000000"))
    solicitud = solicitud_directa(ingreso=D("1000000"))
    motor = MotorScoring()

    sin_mora = motor.calcular(cliente, solicitud, _reporte(moras=0))
    con_mora = motor.calcular(cliente, solicitud, _reporte(moras=4))

    assert con_mora < sin_mora


def test_cp_cu03_005_historial_positivo_aumenta_el_puntaje():
    """CP-CU03-005 | RF02 | Historial positivo suma al score."""
    sin_historial = cliente_directo(ingreso=D("1000000"), historial_positivo=False)
    con_historial = cliente_directo(ingreso=D("1000000"), historial_positivo=True)
    solicitud = solicitud_directa(ingreso=D("1000000"))
    motor = MotorScoring()

    assert motor.calcular(con_historial, solicitud, _reporte()) > motor.calcular(
        sin_historial, solicitud, _reporte()
    )


def test_cp_cu03_006_scoring_no_baja_de_cero():
    """CP-CU03-006 | RF02 | Cota inferior: el puntaje se recorta a 0."""
    cliente = cliente_directo(ingreso=D("100000"), historial_positivo=False)
    solicitud = solicitud_directa(ingreso=D("100000"))

    puntaje = MotorScoring().calcular(
        cliente, solicitud, _reporte(moras=99, endeudamiento=D("9.9"))
    )

    assert puntaje == 0


def test_cp_cu03_007_scoring_no_supera_mil():
    """CP-CU03-007 | RF02 | Cota superior: el puntaje nunca supera 1000."""
    cliente = cliente_directo(ingreso=D("99000000"), historial_positivo=True)
    solicitud = solicitud_directa(ingreso=D("99000000"))

    puntaje = MotorScoring().calcular(cliente, solicitud, _reporte())

    assert puntaje <= 1000


def test_cp_cu03_008_coincidencia_en_listas_rechaza_sin_calcular_scoring():
    """CP-CU03-008 | RF04 | V(G) camino 1: listas → rechazo, motor no se usa."""
    motor = MotorFijo(900)
    evaluador = EvaluadorRiesgo(motor=motor)
    solicitud = solicitud_directa(estado=EstadoSolicitud.ENVIADA)

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=True, listas=("SARLAFT",)),
        reporte=None,
        central_disponible=True,
    )

    assert resultado.decision == DecisionEvaluacion.RECHAZADA
    assert "listas" in resultado.motivo.lower()
    assert motor.llamadas == 0


def test_cp_cu03_009_central_no_disponible_envia_a_revision_manual():
    """CP-CU03-009 | RF10 | V(G) camino 2: timeout → revisión manual."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(900))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=None,
        central_disponible=False,
    )

    assert resultado.decision == DecisionEvaluacion.REVISION_MANUAL
    assert resultado.requiere_revision is True


def test_cp_cu03_010_puntaje_599_rechaza():
    """CP-CU03-010 | RF02 | V(G) camino 3: puntaje bajo el umbral."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(599))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=_reporte(),
        central_disponible=True,
    )

    assert resultado.decision == DecisionEvaluacion.RECHAZADA
    assert resultado.puntaje == 599
    assert "puntaje" in resultado.motivo.lower()


def test_cp_cu03_011_puntaje_600_aprueba():
    """CP-CU03-011 | RF02 | V(G) camino 4: umbral inclusivo de 600."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(600))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=_reporte(),
        central_disponible=True,
    )

    assert resultado.decision == DecisionEvaluacion.APROBADA
    assert resultado.puntaje == 600


def test_cp_cu03_012_puntaje_1000_aprueba():
    """CP-CU03-012 | RF02 | Valor máximo de puntaje: aprueba."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(1000))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=_reporte(),
        central_disponible=True,
    )

    assert resultado.decision == DecisionEvaluacion.APROBADA
    assert resultado.puntaje == 1000


def test_cp_cu03_013_evaluacion_rechaza_puntaje_negativo():
    """CP-CU03-013 | RF02/RF11 | Invariante: puntaje ≥ 0."""
    with pytest.raises(DatosInvalidos):
        Evaluacion(
            puntaje=-1,
            decision=DecisionEvaluacion.RECHAZADA,
            motivo_rechazo="x",
            fecha_decision=FECHA_BASE,
            origen="AUTOMATICO",
        )


def test_cp_cu03_014_evaluacion_rechaza_puntaje_mayor_a_mil():
    """CP-CU03-014 | RF02/RF11 | Invariante: puntaje ≤ 1000."""
    with pytest.raises(DatosInvalidos):
        Evaluacion(
            puntaje=1001,
            decision=DecisionEvaluacion.APROBADA,
            motivo_rechazo="",
            fecha_decision=FECHA_BASE,
            origen="AUTOMATICO",
        )


def test_cp_cu03_015_rechazo_sin_motivo_es_invalido():
    """CP-CU03-015 | RF11 | Un rechazo exige motivo específico."""
    with pytest.raises(MotivoRechazoRequerido):
        Evaluacion(
            puntaje=500,
            decision=DecisionEvaluacion.RECHAZADA,
            motivo_rechazo="   ",
            fecha_decision=FECHA_BASE,
            origen="AUTOMATICO",
        )


def test_cp_cu03_016_rechazo_con_motivo_conserva_el_motivo():
    """CP-CU03-016 | RF11 | El motivo del rechazo queda en la evaluación."""
    evaluacion = Evaluacion(
        puntaje=500,
        decision=DecisionEvaluacion.RECHAZADA,
        motivo_rechazo="Puntaje insuficiente",
        fecha_decision=FECHA_BASE,
        origen="AUTOMATICO",
    )

    assert evaluacion.motivo_rechazo == "Puntaje insuficiente"


def test_cp_cu03_017_revision_manual_marca_requiere_revision():
    """CP-CU03-017 | RF10 | La revisión manual se distingue de una decisión."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(900))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=None,
        central_disponible=False,
    )

    assert resultado.requiere_revision is True
    assert resultado.decision == DecisionEvaluacion.REVISION_MANUAL


def test_cp_cu03_018_aprobacion_conserva_el_puntaje_calculado():
    """CP-CU03-018 | RF02 | La decisión aprobada conserva el puntaje del motor."""
    evaluador = EvaluadorRiesgo(motor=MotorFijo(700))
    solicitud = solicitud_directa()

    resultado = evaluador.decidir(
        solicitud,
        ResultadoListas(coincidencia=False, listas=()),
        reporte=_reporte(),
        central_disponible=True,
    )

    assert resultado.decision == DecisionEvaluacion.APROBADA
    assert resultado.puntaje == 700
