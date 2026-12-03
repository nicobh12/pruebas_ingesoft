"""Datos, dobles y constructores comunes de la suite.

Este archivo también hace parte del contrato congelado: define cómo se preparan
los escenarios de cada caso de prueba.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from decimal import Decimal

from src.application.dto import DatosRegistroCliente, ImagenesKYC
from src.domain.auditoria import EventoAuditoria
from src.domain.calculadora import CalculadoraAmortizacion
from src.domain.cliente import Cliente
from src.domain.configuracion import Configuracion
from src.domain.credito import Credito
from src.domain.cuota import Cuota
from src.domain.enums import (
    CanalRecaudo,
    DecisionEvaluacion,
    EstadoCliente,
    EstadoConciliacion,
    EstadoCredito,
    EstadoCuota,
    EstadoSolicitud,
)
from src.domain.evaluacion import Evaluacion, ReporteCentral, ResultadoListas
from src.domain.politicas import CupoEstandar, CupoHistorialPositivo
from src.domain.solicitud import Solicitud
from src.infrastructure.composicion import crear_sistema
from src.infrastructure.reloj import RelojFijo

FECHA_BASE = datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)
D = Decimal


def nuevos_sistema(**overrides):
    """Crea un sistema con reloj fijo salvo que el escenario indique otro."""
    reloj = overrides.pop("reloj", RelojFijo(FECHA_BASE))
    return crear_sistema(reloj=reloj, **overrides)


def datos_registro(
    documento: str = "1000000001",
    *,
    nombre: str = "Ana Pérez",
    celular: str = "3001234567",
    correo: str = "ana@example.com",
    ingreso: Decimal = D("1000000"),
    zona: str = "NORTE",
    autorizacion: bool = True,
    version: str = "1.0",
) -> DatosRegistroCliente:
    return DatosRegistroCliente(
        numero_documento=documento,
        nombre_completo=nombre,
        celular=celular,
        correo=correo,
        ingreso_mensual=ingreso,
        zona=zona,
        autorizacion_datos=autorizacion,
        version_politica=version,
    )


def imagenes_ok() -> ImagenesKYC:
    return ImagenesKYC(
        frente=b"frente-" * 100,
        reverso=b"reverso-" * 100,
        selfie=b"selfie-" * 100,
    )


def cliente_directo(
    documento: str = "1000000001",
    *,
    ingreso: Decimal = D("1000000"),
    zona: str = "NORTE",
    estado: EstadoCliente = EstadoCliente.VALIDADA,
    historial_positivo: bool = False,
    autorizacion: bool = True,
) -> Cliente:
    cliente = Cliente(
        numero_documento=documento,
        nombre_completo="Ana Pérez",
        celular="3001234567",
        correo="ana@example.com",
        ingreso_mensual=ingreso,
        zona=zona,
        estado=estado,
        historial_positivo=historial_positivo,
        celular_verificado=True,
    )
    if autorizacion:
        cliente.autorizar_tratamiento(FECHA_BASE, "1.0")
    return cliente


def registrar_cliente(
    sistema,
    documento: str = "1000000001",
    *,
    ingreso: Decimal = D("1000000"),
    zona: str = "NORTE",
    historial_positivo: bool = False,
    codigo: str | None = None,
) -> Cliente:
    datos = datos_registro(documento, ingreso=ingreso, zona=zona)
    sistema.controlador_registro.solicitar_codigo(
        datos.celular, datos.correo, datos.autorizacion_datos
    )
    codigo = codigo or sistema.otp.codigo_actual
    sistema.controlador_registro.verificar_codigo(datos.celular, codigo)
    cliente = sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
    cliente.historial_positivo = historial_positivo
    return cliente


def solicitud_directa(
    *,
    numero: str = "SOL-0001",
    documento: str = "1000000001",
    monto: Decimal = D("1500000"),
    plazo: int = 12,
    estado: EstadoSolicitud = EstadoSolicitud.BORRADOR,
    autorizacion: bool = True,
    asesor: str | None = None,
    zona: str = "NORTE",
    ingreso: Decimal = D("1000000"),
    historial_positivo: bool = False,
) -> Solicitud:
    cliente = cliente_directo(
        documento,
        ingreso=ingreso,
        zona=zona,
        historial_positivo=historial_positivo,
    )
    politica = (
        CupoHistorialPositivo() if historial_positivo else CupoEstandar()
    )
    solicitud = cliente.crear_solicitud(
        monto, plazo, autorizacion, politica, numero=numero
    )
    solicitud.asesor_id = asesor
    if estado == EstadoSolicitud.ENVIADA:
        solicitud.marcar_enviada(FECHA_BASE)
    elif estado != EstadoSolicitud.BORRADOR:
        solicitud.estado = estado
    return solicitud


def solicitud_enviada(
    sistema,
    *,
    numero: str = "SOL-0001",
    documento: str = "1000000001",
    monto: Decimal = D("1500000"),
    plazo: int = 12,
    asesor: str | None = None,
    zona: str = "NORTE",
    ingreso: Decimal = D("1000000"),
) -> Solicitud:
    solicitud = solicitud_directa(
        numero=numero,
        documento=documento,
        monto=monto,
        plazo=plazo,
        estado=EstadoSolicitud.ENVIADA,
        asesor=asesor,
        zona=zona,
        ingreso=ingreso,
    )
    sistema.clientes.guardar(solicitud.cliente)
    sistema.solicitudes.guardar(solicitud)
    return solicitud


def credito_directo(
    *,
    numero: str = "CRE-0001",
    documento: str = "1000000001",
    monto: Decimal = D("1000000"),
    tasa: Decimal = D("0.02"),
    total_cuotas: int = 4,
    pagadas: int = 0,
    estado: EstadoCredito = EstadoCredito.ACTIVO,
    fecha_desembolso: date = date(2026, 1, 1),
) -> Credito:
    valor = (monto / total_cuotas).quantize(D("0.01"))
    cuotas = []
    for indice in range(1, total_cuotas + 1):
        cuota = Cuota(
            numero=indice,
            valor=valor,
            fecha_vencimiento=date(2026, indice, 1),
        )
        if indice <= pagadas:
            cuota.marcar_pagada()
        cuotas.append(cuota)
    return Credito(
        numero=numero,
        documento_cliente=documento,
        monto_aprobado=monto,
        tasa_mensual=tasa,
        fecha_desembolso=fecha_desembolso,
        cuotas=cuotas,
        estado=estado,
    )


def credito_simple(
    *,
    numero: str = "CRE-0001",
    documento: str = "1000000001",
    monto: Decimal = D("1000000"),
    total_cuotas: int = 2,
) -> Credito:
    return credito_directo(
        numero=numero,
        documento=documento,
        monto=monto,
        total_cuotas=total_cuotas,
    )


def preparar_credito(
    sistema,
    *,
    documento: str = "1000000001",
    monto: Decimal = D("1000000"),
    plazo: int = 12,
    ingreso: Decimal = D("1000000"),
) -> Credito:
    """Flujo CU01 → CU02 → CU03 → desembolso [SOPORTE] para llegar a CU04."""
    registrar_cliente(sistema, documento, ingreso=ingreso)
    solicitud = sistema.controlador_solicitud.registrar(
        documento,
        monto,
        plazo,
        ingreso,
        "EMPLEADO",
        True,
        None,
        None,
    )
    sistema.controlador_evaluacion.evaluar(solicitud.numero)
    return sistema.servicio_desembolso.desembolsar(solicitud.numero)


class MotorFijo:
    """Doble de MotorScoring para fijar el puntaje en las pruebas de umbral."""

    def __init__(self, puntaje: int):
        self.puntaje = puntaje
        self.llamadas = 0

    def calcular(self, cliente, solicitud, reporte) -> int:
        self.llamadas += 1
        return self.puntaje


def evento(tipo: str = "PRUEBA", resultado: str = "OK") -> EventoAuditoria:
    return EventoAuditoria(
        tipo=tipo,
        fecha=FECHA_BASE,
        usuario="test",
        resultado=resultado,
        detalle="",
    )
