# Criterios de aceptación — CU01 a CU04

> Documento congelado en la Fase 2. Los criterios se acuerdan **antes** de
> construir y antes de ejecutar las pruebas de aceptación. Las pruebas
> automatizadas de `tests/acceptance/` verifican el contrato observable; las
> sesiones con personas se registran en el informe final.

## 1. Etapas de aceptación

| Etapa | Qué se hace | Evidencia |
|---|---|---|
| 1. Definir criterios | Comercial, riesgo y tesorería acuerdan los criterios medibles de este documento. | Este archivo, con fecha y versión. |
| 2. Planear | Se eligen participantes, datos y ambiente (Android 9+, 2 GB para RNF04). | Plan de sesión en el anexo del informe. |
| 3. Derivar | Se derivan los casos de aceptación de los CU, no del código. | IDs `CP-CUxx-043` a `CP-CUxx-045` y este documento. |
| 4. Ejecutar | Se ejecutan las pruebas automatizadas y las sesiones alfa/beta. | Reporte `pytest` + acta de sesión. |
| 5. Negociar | Se registran desviaciones y se decide si son defecto, cambio o supuesto `[VALIDAR]`. | Bitácora de hallazgos. |
| 6. Aceptar/rechazar | El responsable de negocio firma la aceptación o el rechazo. | Acta final. |

## 2. Criterios por caso de uso

### CU01 — Registrar cliente

| Criterio | Medición | Fuente | Automatización |
|---|---|---|---|
| Alta completa con OTP y KYC | Cliente `VALIDADA`, celular verificado, autorización con fecha/versión y evidencia KYC. | RF01, RF14 | `CP-CU01-015` |
| Tercer fallo biométrico | Cliente `EN_REVISION_MANUAL`, sin alta automática. | RF01 | `CP-CU01-011` |
| Imagen comprimida | Ninguna imagen enviada a KYC supera 300 KB. | RNF08 | `CP-CU01-010`, `CP-CU01-014` |
| Cifrado en tránsito/reposo | El adaptador recibe todas las imágenes antes de KYC; inspección del adaptador. | RNF02 | `CP-CU01-014` + inspección |
| Uso en Android 9+ / 2 GB | La app completa el alta sin cierre inesperado en un dispositivo de referencia. | RNF04 | Sesión manual; fuera del backend |

**Criterio de usuario (alfa):** 3 asesores completan 5 altas simuladas; al menos
4 de 5 lo logran sin ayuda y explican para qué sirve la autorización de datos.

### CU02 — Solicitar crédito

| Criterio | Medición | Fuente | Automatización |
|---|---|---|---|
| Cupo estándar | `monto ≤ 3 × ingreso` y `monto ≤ $2.000.000`; ambos inclusivos. | RF07 | `CP-CU02-002` a `CP-CU02-006` |
| Cupo por historial | `monto ≤ 4 × ingreso`, con el mismo tope de $2.000.000. | RF08 | `CP-CU02-007` a `CP-CU02-009` |
| Bloqueo por crédito activo | Con saldo pagado < 80 % no se crea solicitud; con 80 % sí. | RF09 | `CP-CU02-022`, `CP-CU02-023` |
| Transparencia | La simulación muestra cuota, total y explicación de tasa E.A. con igual presencia. | RF12, RF13 | `CP-CU02-017`, `CP-CU02-019`, `CP-CU02-035` |
| Borrador | Recuperable a las 71 h; expirado a las 73 h. | RF15 | `CP-CU02-028`, `CP-CU02-029` |
| Asistido | Sin OTP o con OTP inválido no se envía; con OTP válido sí. | RF16 | `CP-CU02-025` a `CP-CU02-027` |
| Panel del asesor | Solo solicitudes pendientes de su zona y asignadas a él. | RF05 | `CP-CU02-030`, `CP-CU02-031` |

**Criterio de usuario (aceptación):** 9 de 10 clientes terminan una solicitud
sin ayuda en menos de 10 minutos `[VALIDAR]`, y al menos 9 de 10 identifican
correctamente la cuota mensual y el total a pagar.

### CU03 — Evaluar solicitud

| Criterio | Medición | Fuente | Automatización |
|---|---|---|---|
| Scoring | Puntaje entero en [0, 1000]; umbral 600 inclusivo. | RF02 | `CP-CU03-001` a `CP-CU03-012` |
| Listas | Coincidencia → rechazo; no se consulta la central. | RF04 | `CP-CU03-008`, `CP-CU03-019`, `CP-CU03-025` |
| Timeout | Sin respuesta en 10 s → `EN_REVISION_MANUAL` con analista. | RF10 | `CP-CU03-020`, `CP-CU03-029` |
| Motivo inmutable | Todo rechazo tiene motivo; el evento queda en bitácora inmutable. | RF11, RNF05, RNF11 | `CP-CU03-015`, `CP-CU03-019`, `CP-CU03-024` |
| Notificación | La decisión se notifica; si falla el canal principal se reintenta por el alterno. | RF03, RNF01 | `CP-CU03-023`, `CP-CU03-027` |
| Carga | 500 evaluaciones/hora sin pérdida y p95 < 30 s. | RNF03, RNF01 | `CP-CU03-030` |
| Scoring probado antes de desplegar | El pipeline exige la suite de scoring antes de cambiar la fórmula. | RNF06 | Verificación documental/CI |

**Criterio de usuario (negocio):** Riesgo acepta que el umbral 600 y la fórmula
sean parámetros `[VALIDAR]`, y que un rechazo por listas nunca revele el detalle
al cliente.

### CU04 — Pagar cuota

| Criterio | Medición | Fuente | Automatización |
|---|---|---|---|
| Consulta por cédula | Devuelve crédito(s) activo(s) y cuota(s) pendiente(s). | RF20, RF23, RF24 | `CP-CU04-019` a `CP-CU04-021`, `CP-CU04-034`, `CP-CU04-035` |
| Registro inmediato | Al retornar el registro, el pago ya está persistido y en `EN_CONCILIACION`. | RF19 | `CP-CU04-022`, `CP-CU04-033` |
| Confirmación provisional | La cajera recibe comprobante/aviso antes del T+1. | RF18, RF22, RNF10 | `CP-CU04-023`, `CP-CU04-044` |
| Bloqueo de recordatorios | Pago en conciliación → no se generan recordatorios de mora. | RF17 | `CP-CU04-025`, `CP-CU04-044` |
| Pago de dos cuotas | Un solo `Pago`, `distribucion_pendiente=True`. | RF21 | `CP-CU04-024`, `CP-CU04-036` |
| Conciliación | Éxito → `PAGADA` y saldo actualizado; fallo → `RECHAZADO`. | RF18, RF25 | `CP-CU04-028`, `CP-CU04-029`, `CP-CU04-037` |
| Reversión | Autorizada → cuota `ATRASADA`, pago conservado con código de soporte. | RF25 | `CP-CU04-030`, `CP-CU04-031`, `CP-CU04-038`, `CP-CU04-045` |
| Escalación T+1 | Un día hábil sin conciliar → `escalado=True` y aviso. | RF26 | `CP-CU04-032`, `CP-CU04-039` |
| Mora 3/7 | 3 días → recordatorio; 7 días → cobranza. | RF06 | `CP-CU04-026`, `CP-CU04-027` |
| Rendimiento | p95 de consulta/registro < 3 s y comprobante < 30 s. | RNF07, RNF10 | `CP-CU04-040` a `CP-CU04-042` |
| Bitácora append-only | Los eventos no se modifican ni se borran. | RNF11 | `CP-CU03-024`, `CP-CU04-032` |

**Criterio de usuario (beta/aceptación):** 20 tiendas aliadas registran pagos
durante un mes; ningún pago se pierde, la cajera completa el registro en menos
de 2 minutos y tesorería concilia en T+1. En la sesión de aceptación, 9 de 10
cajeras completan el flujo sin ayuda.

## 3. Condiciones de rechazo

Se rechaza la aceptación si ocurre cualquiera de estas condiciones:

1. Un pago desaparece del repositorio o no puede rastrearse por su ID.
2. Un rechazo de crédito queda sin motivo en la bitácora.
3. Un cliente puede enviar una solicitud por encima del cupo usando el backend.
4. Un pago en conciliación no bloquea los recordatorios de mora.
5. La suite de pruebas congeladas no puede reproducirse con el commit declarado.

## 4. Ambiente y datos

- Python 3.13, `pytest` 9.x, sin red para la suite automatizada.
- Reloj fijo `2026-01-15T10:00:00Z`; IDs `SOL-0001`, `CRE-0001`, `PAG-0001`.
- Documento `1000000001`; ingreso `$1.000.000`; tasa mensual 2,00 % `[VALIDAR]`.
- Las pruebas de usuario se ejecutan en Android 9+ con 2 GB para RNF04 y en las
  tiendas aliadas para la beta.
