"""CU01 — Servicio de registro de cliente (aplicación)."""

from __future__ import annotations

from ..domain.auditoria import EventoAuditoria
from ..domain.cliente import Cliente
from ..domain.configuracion import Configuracion
from ..domain.enums import EstadoCliente
from ..domain.errores import (
    AutorizacionRequerida,
    DocumentoDuplicado,
    ImagenExcedida,
    KYCEnRevisionManual,
    KYCRechazado,
    OtpInvalido,
)
from .dto import DatosRegistroCliente, ImagenesKYC
from .puertos import (
    BitacoraAuditoria,
    Cifrador,
    CompresorImagenes,
    Notificador,
    ProveedorKYC,
    Reloj,
    RepositorioClientes,
    ServicioOTP,
)

LIMITE_IMAGEN = 300 * 1024


class ServicioRegistroCliente:
    def __init__(
        self,
        *,
        otp: ServicioOTP,
        kyc: ProveedorKYC,
        compresor: CompresorImagenes,
        cifrador: Cifrador,
        repositorio: RepositorioClientes,
        bitacora: BitacoraAuditoria,
        reloj: Reloj,
        notificador: Notificador,
        config: Configuracion | None = None,
    ):
        self.otp = otp
        self.kyc = kyc
        self.compresor = compresor
        self.cifrador = cifrador
        self.repositorio = repositorio
        self.bitacora = bitacora
        self.reloj = reloj
        self.notificador = notificador
        self.config = config or Configuracion()
        self._verificados: set[str] = set()

    def solicitar_codigo(
        self, celular: str, correo: str, autorizacion: bool
    ) -> None:
        if not autorizacion:
            raise AutorizacionRequerida(
                "Debe aceptar la autorización de tratamiento de datos"
            )
        self.otp.enviar(celular)

    def verificar_codigo(self, celular: str, codigo: str) -> bool:
        if not self.otp.validar(celular, codigo):
            raise OtpInvalido("Código OTP inválido o expirado")
        self._verificados.add(celular)
        return True

    def registrar(
        self,
        datos: DatosRegistroCliente,
        imagenes: ImagenesKYC,
        codigo: str,
    ) -> Cliente:
        if not datos.autorizacion_datos:
            raise AutorizacionRequerida(
                "Debe aceptar la autorización de tratamiento de datos"
            )
        if not self.otp.validar(datos.celular, codigo):
            raise OtpInvalido("Código OTP inválido o expirado")

        existente = self.repositorio.buscar_por_documento(
            datos.numero_documento
        )
        if existente is not None:
            if existente.esta_validado():
                raise DocumentoDuplicado(
                    "El documento ya está registrado y validado"
                )
            if existente.estado == EstadoCliente.EN_REVISION_MANUAL:
                raise KYCEnRevisionManual(
                    "El cliente está en revisión manual"
                )

        comprimidas = [
            self.compresor.comprimir(imagen)
            for imagen in (imagenes.frente, imagenes.reverso, imagenes.selfie)
        ]
        for comprimida in comprimidas:
            if len(comprimida) > LIMITE_IMAGEN:
                raise ImagenExcedida(
                    "La imagen supera los 300 KB después de comprimir"
                )

        cifradas = [self.cifrador.cifrar(imagen) for imagen in comprimidas]
        identidad_valida = bool(
            self.kyc.validar(datos.numero_documento, cifradas)
        )

        cliente = existente or self._nuevo_cliente(datos)
        cliente.nombre_completo = datos.nombre_completo
        cliente.celular = datos.celular
        cliente.correo = datos.correo
        cliente.ingreso_mensual = datos.ingreso_mensual
        cliente.zona = datos.zona
        cliente.celular_verificado = True
        cliente.autorizar_tratamiento(
            self.reloj.ahora(), datos.version_politica
        )

        if not identidad_valida:
            cliente.registrar_intento_kyc(False)
            self.repositorio.guardar(cliente)
            self.bitacora.registrar(
                EventoAuditoria(
                    tipo="KYC_FALLIDO",
                    fecha=self.reloj.ahora(),
                    usuario=datos.numero_documento,
                    resultado=cliente.estado.value,
                    detalle=f"Intento {cliente.intentos_kyc}",
                )
            )
            if cliente.estado == EstadoCliente.EN_REVISION_MANUAL:
                raise KYCEnRevisionManual(
                    "Tercer fallo biométrico: pasa a revisión manual"
                )
            restantes = max(0, 3 - cliente.intentos_kyc)
            raise KYCRechazado(restantes)

        cliente.registrar_intento_kyc(True)
        self.repositorio.guardar(cliente)
        self.bitacora.registrar(
            EventoAuditoria(
                tipo="CLIENTE_VALIDADO",
                fecha=self.reloj.ahora(),
                usuario=datos.numero_documento,
                resultado=cliente.estado.value,
                detalle="Alta de cliente completada",
            )
        )
        return cliente

    @staticmethod
    def _nuevo_cliente(datos: DatosRegistroCliente) -> Cliente:
        return Cliente(
            numero_documento=datos.numero_documento,
            nombre_completo=datos.nombre_completo,
            celular=datos.celular,
            correo=datos.correo,
            ingreso_mensual=datos.ingreso_mensual,
            zona=datos.zona,
            estado=EstadoCliente.PENDIENTE,
        )
