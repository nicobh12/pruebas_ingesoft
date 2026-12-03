# Reporte de la Fase 3 — Construcción con el agente

## 1. Alcance ejecutado

Se implementó `src/` completo para los cuatro casos de uso aprobados. La
primera iteración de la Fase 3 no modificó ningún archivo de `tests/`; después,
con aprobación explícita del usuario, se corrigió una contradicción puntual en
dos pruebas de aceptación (sección 4) y se regeneró el manifiesto de
congelamiento.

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
125 passed
```

Los 125 casos cubren unidad, componente, sistema, rendimiento y aceptación.

Comprobación del congelamiento:

```powershell
python tools/congelar_pruebas.py
# 27 archivos congelados en tests\FROZEN.sha256
python tools/verificar_congelamiento.py
# Congelamiento intacto.
```

El manifiesto se regeneró una sola vez, después de la corrección aprobada de
las dos pruebas de aceptación. La verificación posterior confirma que los 27
hashes coinciden.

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

## 4. Hallazgo detectado y corregido: dos pruebas de aceptación se contradecían con CP-CU01-013

### 4.1 Hecho observado

En la primera ejecución fallaron exactamente:

- `tests/acceptance/test_cu04_aceptacion.py::test_cp_cu04_044_pago_bloquea_recordatorios_y_entrega_comprobante`
- `tests/acceptance/test_cu04_aceptacion.py::test_cp_cu04_045_pago_rechazado_no_se_pierde_y_es_trazable`

Ambas hacían:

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

### 4.2 Por qué no era un defecto de `src/`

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

### 4.3 Corrección aplicada con aprobación del usuario

Se eliminó la llamada redundante `registrar_cliente(sistema)` de `CP-CU04-044` y
`CP-CU04-045`, porque `preparar_credito` ya registra al cliente. También se
retiró el import que quedó sin uso. No se relajó ninguna aserción ni se cambió
el comportamiento de producción.

Después de la corrección:

```text
125 passed
27 archivos congelados en tests/FROZEN.sha256
Congelamiento intacto.
```

## 5. Estado de salida de la Fase 3

- `src/` implementado y ejecutable.
- 125/125 casos en verde.
- `tests/` corregido solo en las dos pruebas contradictorias, con aprobación y
  justificación documentada.
- `tests/FROZEN.sha256` regenerado y verificado.
- Pendiente: aprobación del usuario para avanzar a la Fase 4 (validación).
