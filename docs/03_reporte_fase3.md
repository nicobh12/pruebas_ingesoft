# Reporte de la Fase 3 — Construcción con el agente

## 1. Alcance ejecutado

Se implementó `src/` completo para los cuatro casos de uso aprobados, sin
modificar ningún archivo de `tests/`:

| Capa | Archivos |
|---|---|
| Dominio | `enums.py`, `errores.py`, `configuracion.py`, `cliente.py`, `solicitud.py`, `evaluacion.py`, `credito.py`, `cuota.py`, `pago.py`, `politicas.py`, `calculadora.py`, `scoring.py`, `evaluador.py`, `simulador.py`, `auditoria.py`, `eventos.py` |
| Aplicación | `dto.py`, `puertos.py`, `servicio_registro.py`, `servicio_solicitud.py`, `servicio_panel.py`, `servicio_evaluacion.py`, `servicio_pago.py`, `servicio_conciliacion.py`, `servicio_recordatorios.py`, `servicio_desembolso.py`, `controladores.py` |
| Infraestructura | `reloj.py`, `repositorios.py`, `adaptadores.py`, `composicion.py` |

El código de producción usa únicamente la biblioteca estándar. `pytest` solo se
usa desde `tests/`.

## 2. Resultado de la ejecución

Comando:

```powershell
python -m pytest -q
```

Resultado:

```text
125 tests collected
123 passed
2 failed
```

Los 123 casos restantes cubren unidad, componente, sistema y rendimiento. Las
dos fallas son de aceptación y provienen de una contradicción interna del
contrato congelado, no del código de producción (ver sección 4).

Comprobación del congelamiento:

```powershell
python tools/verificar_congelamiento.py
# Congelamiento intacto.
```

Los 27 hashes de `tests/FROZEN.sha256` siguen intactos.

## 3. Trazabilidad de la construcción

| CU | Servicio / controlador | Patrones GRASP visibles en el código |
|---|---|---|
| CU01 | `ServicioRegistroCliente`, `ControladorRegistrarCliente` | Controller, Creator, Information Expert, Indirection, Protected Variations |
| CU02 | `ServicioSolicitudCredito`, `ServicioPanelAsesor`, `ControladorSolicitarCredito` | Controller, Creator, Polymorphism (`PoliticaCupo`), Pure Fabrication, Low Coupling |
| CU03 | `ServicioEvaluacionSolicitud`, `ControladorEvaluarSolicitud` | Controller, Information Expert, Indirection, Protected Variations |
| CU04 | `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, `ControladorPagarCuota` | Controller, Creator, High Cohesion, Low Coupling, Polymorphism, Pure Fabrication |
| Apoyo | `ServicioDesembolso` `[SOPORTE]` | Creator; no agrega requerimientos nuevos |

Las operaciones medidas conservan las decisiones declaradas en
`docs/02_diseno_pruebas.md`:

| Operación | Predicados | V(G) |
|---|---:|---:|
| `Cliente.registrar_intento_kyc` | 2 | 3 |
| `Solicitud.respeta_limite` | 2 | 3 |
| `EvaluadorRiesgo.decidir` | 3 | 4 |
| `Cuota.valor_pendiente` | 1 | 2 |
| `Pago.confirmar` | 2 | 3 |

## 4. Hallazgo `[VALIDAR]`: dos pruebas de aceptación se contradicen con CP-CU01-013

### 4.1 Hecho observado

Fallan exactamente:

- `tests/acceptance/test_cu04_aceptacion.py::test_cp_cu04_044_pago_bloquea_recordatorios_y_entrega_comprobante`
- `tests/acceptance/test_cu04_aceptacion.py::test_cp_cu04_045_pago_rechazado_no_se_pierde_y_es_trazable`

Ambas hacen:

```python
sistema = nuevos_sistema()
registrar_cliente(sistema)          # primer registro del documento 1000000001
credito = preparar_credito(sistema) # support.py vuelve a registrar el mismo documento
```

`preparar_credito` (`tests/support.py`, línea 236) llama internamente a
`registrar_cliente(sistema, documento, ingreso=ingreso)` con el mismo documento
por defecto (`1000000001`). El segundo registro entra a
`ServicioRegistroCliente.registrar`, encuentra un cliente ya `VALIDADA` y lanza
`DocumentoDuplicado`.

### 4.2 Por qué no es un defecto de `src/`

`CP-CU01-013` exige exactamente ese comportamiento:

```python
registrar_cliente(sistema)
datos = datos_registro()
codigo = _solicitar_y_verificar(sistema, datos)
with pytest.raises(DocumentoDuplicado):
    sistema.controlador_registro.registrar(datos, imagenes_ok(), codigo)
```

Las dos secuencias son indistinguibles desde el servicio: mismo documento,
mismo OTP válido, misma autorización, cliente previamente validado. Si se
hiciera idempotente el alta para satisfacer CP-CU04-044/045, se rompería
CP-CU01-013. No existe una implementación que satisfaga ambas pruebas a la vez.

### 4.3 Decisión tomada

Conforme a la regla de la Fase 3, **no se modificó `tests/`**. El hallazgo queda
marcado `[VALIDAR]` y se propone, para decisión del usuario en la Fase 4:

1. Eliminar la llamada redundante `registrar_cliente(sistema)` de
   `CP-CU04-044` y `CP-CU04-045`, porque `preparar_credito` ya registra al
   cliente; o
2. hacer que `preparar_credito` reciba un cliente ya registrado y omita el alta.

La opción 1 es la corrección mínima y no altera ningún requisito. Cualquiera de
las dos obliga a regenerar `tests/FROZEN.sha256` con justificación explícita.

## 5. Estado de salida de la Fase 3

- `src/` implementado y ejecutable.
- 123/125 casos en verde.
- 2/125 casos bloqueados por contradicción del contrato congelado, marcados
  `[VALIDAR]`.
- `tests/` sin cambios; congelamiento intacto.
- Pendiente: aprobación del usuario para la Fase 4 (validación y decisión sobre
  el hallazgo).
