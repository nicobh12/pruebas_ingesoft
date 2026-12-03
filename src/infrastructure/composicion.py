"""Composición del sistema para las pruebas y la demostración.

``crear_sistema`` es el único punto que conoce implementaciones concretas.
Cada colaborador puede sustituirse por un doble mediante ``overrides``.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..application.controladores import (
    ControladorEvaluarSolicitud,
    ControladorPagarCuota,
    ControladorRegistrarCliente,
    ControladorSolicitarCredito,
)
from ..application.puertos import Reloj
from ..application.servicio_conciliacion import ServicioConciliacionPagos
from ..application.servicio_desembolso import ServicioDesembolso
from ..application.servicio_evaluacion import ServicioEvaluacionSolicitud
from ..application.servicio_pago import ServicioPagoCuota
from ..application.servicio_panel import ServicioPanelAsesor
from ..application.servicio_recordatorios import ServicioRecordatorios
from ..application.servicio_registro import ServicioRegistroCliente
from ..application.servicio_solicitud import ServicioSolicitudCredito
from ..domain.configuracion import Configuracion
from ..domain.evaluador import EvaluadorRiesgo
from ..domain.simulador import SimuladorCredito
from .adaptadores import (
    BitacoraEnMemoria,
    BusEventosEnMemoria,
    CifradorSimulado,
    CompresorImagenesStub,
    ConsultorCentralStub,
    ConsultorListasStub,
    GeneradorComprobanteFake,
    GeneradorIdSecuencial,
    NotificadorEnMemoria,
    ProveedorKYCStub,
    ServicioOTPEnMemoria,
)
from .reloj import RelojSistema
from .repositorios import (
    BorradoresMemoria,
    ClientesMemoria,
    CreditosMemoria,
    PagosMemoria,
    SolicitudesMemoria,
)


@dataclass
class Sistema:
    """Contenedor explícito de puertos, repositorios, servicios y controladores."""

    reloj: Reloj
    config: Configuracion
    otp: ServicioOTPEnMemoria
    kyc: ProveedorKYCStub
    compresor: CompresorImagenesStub
    cifrador: CifradorSimulado
    listas: ConsultorListasStub
    central: ConsultorCentralStub
    notificador: NotificadorEnMemoria
    comprobante: GeneradorComprobanteFake
    ids: GeneradorIdSecuencial
    eventos: BusEventosEnMemoria
    bitacora: BitacoraEnMemoria
    borradores: BorradoresMemoria
    clientes: ClientesMemoria
    solicitudes: SolicitudesMemoria
    creditos: CreditosMemoria
    pagos: PagosMemoria
    simulador: SimuladorCredito
    evaluador: EvaluadorRiesgo
    servicio_registro: ServicioRegistroCliente
    servicio_solicitud: ServicioSolicitudCredito
    servicio_panel: ServicioPanelAsesor
    servicio_evaluacion: ServicioEvaluacionSolicitud
    servicio_pago: ServicioPagoCuota
    servicio_conciliacion: ServicioConciliacionPagos
    servicio_recordatorios: ServicioRecordatorios
    servicio_desembolso: ServicioDesembolso
    controlador_registro: ControladorRegistrarCliente
    controlador_solicitud: ControladorSolicitarCredito
    controlador_evaluacion: ControladorEvaluarSolicitud
    controlador_pago: ControladorPagarCuota


def _tomar(overrides: dict, nombre: str, fabrica):
    valor = overrides.pop(nombre, None)
    return valor if valor is not None else fabrica()


def crear_sistema(
    *,
    reloj: Reloj | None = None,
    config: Configuracion | None = None,
    **overrides,
) -> Sistema:
    config = config or Configuracion()
    reloj = reloj or RelojSistema()

    otp = _tomar(overrides, "otp", lambda: ServicioOTPEnMemoria(reloj))
    kyc = _tomar(overrides, "kyc", ProveedorKYCStub)
    compresor = _tomar(overrides, "compresor", CompresorImagenesStub)
    cifrador = _tomar(overrides, "cifrador", CifradorSimulado)
    listas = _tomar(overrides, "listas", ConsultorListasStub)
    central = _tomar(overrides, "central", ConsultorCentralStub)
    notificador = _tomar(overrides, "notificador", NotificadorEnMemoria)
    comprobante = _tomar(overrides, "comprobante", GeneradorComprobanteFake)
    ids = _tomar(overrides, "ids", GeneradorIdSecuencial)
    eventos = _tomar(overrides, "eventos", BusEventosEnMemoria)
    bitacora = _tomar(overrides, "bitacora", BitacoraEnMemoria)

    clientes = _tomar(overrides, "clientes", ClientesMemoria)
    solicitudes = _tomar(overrides, "solicitudes", SolicitudesMemoria)
    creditos = _tomar(overrides, "creditos", CreditosMemoria)
    pagos = _tomar(overrides, "pagos", PagosMemoria)
    borradores = _tomar(overrides, "borradores", BorradoresMemoria)

    simulador = _tomar(
        overrides, "simulador", lambda: SimuladorCredito(config=config)
    )
    evaluador = _tomar(
        overrides, "evaluador", lambda: EvaluadorRiesgo(config=config)
    )

    servicio_registro = ServicioRegistroCliente(
        otp=otp,
        kyc=kyc,
        compresor=compresor,
        cifrador=cifrador,
        repositorio=clientes,
        bitacora=bitacora,
        reloj=reloj,
        notificador=notificador,
        config=config,
    )
    servicio_solicitud = ServicioSolicitudCredito(
        clientes=clientes,
        solicitudes=solicitudes,
        creditos=creditos,
        otp=otp,
        reloj=reloj,
        eventos=eventos,
        ids=ids,
        simulador=simulador,
        config=config,
    )
    servicio_panel = ServicioPanelAsesor(solicitudes)
    servicio_evaluacion = ServicioEvaluacionSolicitud(
        solicitudes=solicitudes,
        listas=listas,
        central=central,
        evaluador=evaluador,
        notificador=notificador,
        bitacora=bitacora,
        reloj=reloj,
        config=config,
    )
    servicio_pago = ServicioPagoCuota(
        clientes=clientes,
        creditos=creditos,
        pagos=pagos,
        comprobante=comprobante,
        notificador=notificador,
        reloj=reloj,
        ids=ids,
        eventos=eventos,
    )
    servicio_conciliacion = ServicioConciliacionPagos(
        pagos=pagos,
        clientes=clientes,
        notificador=notificador,
        bitacora=bitacora,
        reloj=reloj,
        config=config,
    )
    servicio_recordatorios = ServicioRecordatorios(pagos=pagos)
    servicio_desembolso = ServicioDesembolso(
        solicitudes=solicitudes,
        creditos=creditos,
        ids=ids,
        reloj=reloj,
        config=config,
    )

    if overrides:
        # Un override mal escrito debe fallar ruidosamente, no ignorarse.
        desconocidos = ", ".join(sorted(overrides))
        raise TypeError(f"Overrides no reconocidos: {desconocidos}")

    return Sistema(
        reloj=reloj,
        config=config,
        otp=otp,
        kyc=kyc,
        compresor=compresor,
        cifrador=cifrador,
        listas=listas,
        central=central,
        notificador=notificador,
        comprobante=comprobante,
        ids=ids,
        eventos=eventos,
        bitacora=bitacora,
        borradores=borradores,
        clientes=clientes,
        solicitudes=solicitudes,
        creditos=creditos,
        pagos=pagos,
        simulador=simulador,
        evaluador=evaluador,
        servicio_registro=servicio_registro,
        servicio_solicitud=servicio_solicitud,
        servicio_panel=servicio_panel,
        servicio_evaluacion=servicio_evaluacion,
        servicio_pago=servicio_pago,
        servicio_conciliacion=servicio_conciliacion,
        servicio_recordatorios=servicio_recordatorios,
        servicio_desembolso=servicio_desembolso,
        controlador_registro=ControladorRegistrarCliente(servicio_registro),
        controlador_solicitud=ControladorSolicitarCredito(
            servicio_solicitud, servicio_panel
        ),
        controlador_evaluacion=ControladorEvaluarSolicitud(
            servicio_evaluacion
        ),
        controlador_pago=ControladorPagarCuota(
            servicio_pago, servicio_conciliacion
        ),
    )
