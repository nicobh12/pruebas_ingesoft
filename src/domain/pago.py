"""Pago: registro del abono monetario en cualquier canal."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from typing import Optional

from .cuota import Cuota
from .enums import CanalRecaudo, EstadoConciliacion
from .errores import (
    DatosInvalidos,
    FondosInsuficientes,
    PagoNoEnConciliacion,
)


@dataclass
class Pago:
    id_transaccion: str
    credito_numero: str
    documento_cliente: str
    monto_pagado: Decimal
    fecha_pago: datetime
    canal: CanalRecaudo
    cuotas: list[Cuota] = field(default_factory=list)
    estado: EstadoConciliacion = EstadoConciliacion.EN_CONCILIACION
    distribucion_pendiente: Optional[bool] = None
    escalado: bool = False
    motivo_rechazo: Optional[str] = None
    codigo_soporte: Optional[str] = None

    def __post_init__(self) -> None:
        self.monto_pagado = Decimal(str(self.monto_pagado))
        if self.monto_pagado <= 0:
            raise DatosInvalidos("El monto del pago debe ser positivo")
        if not self.cuotas:
            raise DatosInvalidos("El pago debe aplicar al menos a una cuota")
        if self.distribucion_pendiente is None:
            self.distribucion_pendiente = len(self.cuotas) > 1

    def total_cuotas(self) -> Decimal:
        return sum(
            (cuota.valor_pendiente() for cuota in self.cuotas),
            Decimal("0"),
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)

    def esta_en_conciliacion(self) -> bool:
        return self.estado == EstadoConciliacion.EN_CONCILIACION

    def confirmar(self) -> None:
        """Confirma el pago. V(G) = 3: estado y monto suficiente.

        Las dos guardas son las declaradas en el diseño; no se agregan
        validaciones extra para que el grafo de flujo coincida con V(G)=3.
        """
        if self.estado != EstadoConciliacion.EN_CONCILIACION:
            raise PagoNoEnConciliacion("El pago no está en conciliación")
        if self.monto_pagado < self.total_cuotas():
            raise FondosInsuficientes("El monto pagado no cubre las cuotas")
        self.estado = EstadoConciliacion.CONFIRMADO
        for cuota in self.cuotas:
            cuota.marcar_pagada()

    def rechazar(self, motivo: str) -> None:
        if self.estado != EstadoConciliacion.EN_CONCILIACION:
            raise PagoNoEnConciliacion("El pago no está en conciliación")
        self.estado = EstadoConciliacion.RECHAZADO
        self.motivo_rechazo = motivo
        for cuota in self.cuotas:
            cuota.marcar_pago_rechazado()

    def revertir_cuotas(self, codigo_soporte: str = "") -> None:
        if self.estado != EstadoConciliacion.RECHAZADO:
            raise PagoNoEnConciliacion(
                "Solo un pago rechazado puede revertir sus cuotas"
            )
        self.codigo_soporte = codigo_soporte
        for cuota in self.cuotas:
            cuota.revertir_a_atrasada(codigo_soporte= codigo_soporte or None)
