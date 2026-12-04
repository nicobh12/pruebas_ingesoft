"""Ampliaciones post-construcción de particiones y valores límite."""

from __future__ import annotations

from datetime import timedelta

import pytest

from src.domain.configuracion import Configuracion
from src.domain.credito import Credito
from src.domain.cuota import Cuota
from src.domain.enums import (
    DecisionEvaluacion,
    EstadoCliente,
    EstadoCredito,
    EstadoCuota,
)
from src.domain.errores import DatosInvalidos, OtpInvalido
from src.domain.evaluador import EvaluadorRiesgo
from src.infrastructure.adaptadores import (
    CompresorImagenesStub,
    ConsultorCentralStub,
)
from tests.support import (
    D,
    FECHA_BASE,
    MotorFijo,
    datos_registro,
    imagenes_ok,
    nuevos_sistema,
    solicitud_directa,
    solicitud_enviada,
)


@pytest.mark.parametrize(
    "tamano_comprimido",
    [
        pytest.param(307199, id="CP-POST-008-307199"),
        pytest.param(307200, id="CP-POST-009-307200"),
    ],
)
def test_cu01_imagenes_en_o_bajo_limite_se_aceptan(tamano_comprimido: int):
    """CP-POST-008/009 | RNF08 | 300 KiB y un byte bajo el límite se aceptan."""
    compresor = CompresorImagenesStub(tamano_salida=tamano_comprimido)
    sistema = nuevos_sistema(compresor=compresor)
    datos = datos_registro()

    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, datos.autorizacion_datos
    )
    codigo = sistema.otp.codigo_actual
    assert codigo is not None
    cliente = sistema.controlador_registro.registrar(
        datos, imagenes_ok(), codigo
    )

    assert cliente.estado == EstadoCliente.VALIDADA
    assert len(compresor.llamadas) == 3
    assert len(sistema.kyc.llamadas) == 1


@pytest.mark.parametrize(
    ("segundos", "vigente"),
    [
        pytest.param(179, True, id="CP-POST-010-179-segundos"),
        pytest.param(181, False, id="CP-POST-011-181-segundos"),
    ],
)
def test_cu01_otp_antes_y_despues_de_la_vigencia(
    segundos: int, vigente: bool
):
    """CP-POST-010/011 | CU01 | Validez antes y después de tres minutos."""
    sistema = nuevos_sistema()
    datos = datos_registro()
    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, datos.autorizacion_datos
    )
    codigo = sistema.otp.codigo_actual
    assert codigo is not None

    sistema.reloj.avanzar(segundos=segundos)

    if vigente:
        assert sistema.controlador_registro.verificar_codigo(
            datos.celular, codigo
        )
    else:
        with pytest.raises(OtpInvalido):
            sistema.controlador_registro.verificar_codigo(
                datos.celular, codigo
            )


@pytest.mark.parametrize(
    "monto",
    [
        pytest.param(D("-0.01"), id="CP-POST-012-negativo"),
        pytest.param(D("0"), id="CP-POST-013-cero"),
    ],
)
def test_cu02_montos_no_positivos_se_rechazan(monto):
    """CP-POST-012/013 | CU02 | Regla de dominio: monto > 0."""
    with pytest.raises(DatosInvalidos):
        solicitud_directa(monto=monto)


def test_cu02_un_centavo_positivo_es_valido():
    """CP-POST-014 | CU02 | Regla de dominio: monto > 0."""
    solicitud = solicitud_directa(monto=D("0.01"))

    assert solicitud.monto == D("0.01")
    assert solicitud.respeta_limite() is True


def test_cu03_puntaje_cero_se_persiste_como_evaluacion_rechazada():
    """CP-POST-015 | RF02 | Cero es válido, pero menor al umbral 600."""
    evaluador = EvaluadorRiesgo(
        motor=MotorFijo(0),
        config=Configuracion(puntaje_minimo=600),
    )
    sistema = nuevos_sistema(
        evaluador=evaluador,
        central=ConsultorCentralStub(),
    )
    solicitud = solicitud_enviada(sistema)

    resultado = sistema.controlador_evaluacion.evaluar(solicitud.numero)

    assert resultado.puntaje == 0
    assert resultado.decision == DecisionEvaluacion.RECHAZADA
    assert solicitud.evaluacion is not None
    assert solicitud.evaluacion.puntaje == 0


def _credito_con_atraso(dias: int) -> Credito:
    fecha = FECHA_BASE.date()
    cuota = Cuota(
        numero=1,
        valor=D("500000"),
        fecha_vencimiento=fecha - timedelta(days=dias),
        estado=EstadoCuota.VIGENTE,
    )
    return Credito(
        numero=f"CRE-POST-MORA-{dias}",
        documento_cliente="1000000001",
        monto_aprobado=D("500000"),
        tasa_mensual=D("0.02"),
        fecha_desembolso=fecha,
        cuotas=[cuota],
        estado=EstadoCredito.ACTIVO,
    )


@pytest.mark.parametrize(
    ("dias", "tipo_esperado"),
    [
        pytest.param(2, None, id="CP-POST-016-2-dias"),
        pytest.param(4, "RECORDATORIO", id="CP-POST-017-4-dias"),
        pytest.param(6, "RECORDATORIO", id="CP-POST-018-6-dias"),
        pytest.param(8, "COBRANZA", id="CP-POST-019-8-dias"),
    ],
)
def test_cu04_particiones_de_mora_entre_umbrales(
    dias: int, tipo_esperado: str | None
):
    """CP-POST-016/019 | RF06 | Mora antes y entre umbrales de 3 y 7 días."""
    sistema = nuevos_sistema()
    credito = _credito_con_atraso(dias)

    recordatorios = sistema.servicio_recordatorios.recordatorios_pendientes(
        credito, FECHA_BASE
    )

    if tipo_esperado is None:
        assert recordatorios == []
    else:
        assert len(recordatorios) == 1
        assert recordatorios[0].tipo == tipo_esperado
        assert recordatorios[0].dias_atraso == dias
