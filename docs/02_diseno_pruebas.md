# Fase 2 — Diseño de pruebas y suite congelada

> Entregable de la Fase 2. Las pruebas se escribieron **antes** de cualquier
> clase de `src/`. En esta fase el resultado esperado de `pytest` es rojo por
> imports inexistentes; el objetivo es fijar el contrato observable, no aprobar.

## 1. Objetivo y alcance

Diseñar, escribir y congelar los casos de prueba de CU01–CU04 con:

- trazabilidad explícita a RF/RNF del consolidado;
- IDs únicos `CP-CUxx-nnn`;
- niveles de unidad, componente, sistema, rendimiento, aceptación y regresión;
- datos deterministas y dobles de puertos;
- análisis de caminos y V(G) para las operaciones críticas;
- criterios de aceptación acordados antes de construir.

Quedan fuera de pytest: RNF02 (AES-256/TLS real), RNF04 (dispositivo Android
9+), RNF06 (gobierno de CI) y la parte de RNF09 dependiente de almacenamiento
local del dispositivo. Se documentan como verificación externa o parcial.

## 2. Estrategia

| Nivel | Pregunta que responde | Aislamiento | Evidencia |
|---|---|---|---|
| Unidad | ¿La regla de dominio es correcta? | Entidad/value object puro | Aserción sobre estado/valor |
| Componente | ¿El servicio coordina bien sus puertos? | Servicio + repos en memoria + dobles | Estado persistido, eventos, avisos |
| Sistema | ¿El caso de uso completo funciona? | Controlador + composición en memoria | Resultado de la operación |
| Rendimiento | ¿Se cumple el presupuesto? | Sistema en memoria, lote declarado | p95 y conteo |
| Aceptación | ¿El negocio puede aceptarlo? | Flujo observable + sesión humana | Criterio medible + acta |
| Regresión | ¿Lo anterior sigue pasando? | Suite completa congelada | `pytest` verde y hashes |

La suite prioriza el **camino feliz y las fronteras** sobre el volumen. Las
pruebas de rendimiento son un arnés académico: demuestran que el diseño no tiene
un cuello obvio, no que producción cumpla con 500 solicitudes/hora reales.

## 3. Inventario de casos

| CU | Unidad | Componente | Sistema | Rendimiento | Aceptación | Total |
|---|---:|---:|---:|---:|---:|---:|
| CU01 Registrar cliente | 6 | 8 | 1 | 0 | 0 | 15 |
| CU02 Solicitar crédito | 20 | 12 | 2 | 0 | 1 | 35 |
| CU03 Evaluar solicitud | 18 | 9 | 2 | 1 | 0 | 30 |
| CU04 Pagar cuota | 18 | 14 | 7 | 3 | 3 | 45 |
| **Total** | **62** | **43** | **12** | **4** | **4** | **125** |

La matriz completa, generada desde los docstrings, está en
`tests/trazabilidad/matriz_cp.csv`. Cada fila contiene ID, CU, nivel, archivo,
prueba, RF/RNF, técnica, camino V(G), criterio y estado de congelamiento.

## 4. Técnicas por caso de uso

### CU01 — Registrar cliente

| Técnica | Aplicación | Casos |
|---|---|---|
| Transición de estados | `PENDIENTE` → fallo 1/2 → `EN_REVISION_MANUAL` al tercero; éxito → `VALIDADA`. | CP-CU01-002 a 005 |
| Particiones de equivalencia | Autorización presente/ausente; OTP válido/inválido/expirado; documento nuevo/duplicado. | CP-CU01-001, 007 a 009, 013 |
| Valor límite | Imagen comprimida de exactamente 300 KB vs. 300 KB + 1 byte. | CP-CU01-010 |
| Caja negra con dobles | KYC configurable, compresor y cifrador observables. | CP-CU01-011 a 014 |
| Flujo de sistema | Alta completa por controlador y persistencia. | CP-CU01-015 |

### CU02 — Solicitar crédito

| Técnica | Aplicación | Casos |
|---|---|---|
| Valor límite | `3× ingreso`, `3× + 0,01`, `$2.000.000`, `$2.000.000,01`, `4× ingreso`, 80 %. | CP-CU02-002 a 009, 022, 023 |
| Tabla de decisión | Política estándar vs. historial positivo; cupo por ingreso vs. tope absoluto. | CP-CU02-001 a 010 |
| Particiones inválidas | Plazo 0/37; monto sobre cupo; cliente no validado; sin consentimiento. | CP-CU02-013 a 016, 032 |
| Reloj inyectado | Borrador a 71 h y 73 h. | CP-CU02-028, 029 |
| Caja negra | Registro, evento, OTP asistido y panel del asesor. | CP-CU02-021 a 027, 030, 031 |
| Aceptación | Cuota, total y tasa visibles antes de enviar. | CP-CU02-035 |

### CU03 — Evaluar solicitud

| Técnica | Aplicación | Casos |
|---|---|---|
| Valor límite | Puntaje 599, 600, 1000; rango [0,1000]. | CP-CU03-010 a 014 |
| Tabla de decisión | Listas, disponibilidad de central y umbral. | CP-CU03-008 a 011 |
| Grafo/V(G) | Cuatro caminos básicos de `EvaluadorRiesgo.decidir`. | CP-CU03-008 a 011 |
| Caja negra | Rechazo por listas, timeout, aprobación, motivo y auditoría. | CP-CU03-019 a 026 |
| Tiempo | Decisión + notificación en el mismo instante del reloj fijo. | CP-CU03-027 |
| Carga | 500 evaluaciones, p95 < 30 s. | CP-CU03-030 |

### CU04 — Pagar cuota

| Técnica | Aplicación | Casos |
|---|---|---|
| Transición de estados | `EN_CONCILIACION` → `CONFIRMADO`/`RECHAZADO`; cuota → `PAGADA`/`PAGO_RECHAZADO`/`ATRASADA`. | CP-CU04-013 a 018, 028 a 031 |
| Valor límite | Mora 3/7 días; 75/80 % pagado; exactamente el total. | CP-CU04-003 a 005, 008, 009 |
| Grafo/V(G) | `Cuota.valor_pendiente` (2) y `Pago.confirmar` (3). | CP-CU04-001, 002, 013 a 015 |
| Caja negra | Consulta, registro, comprobante, bloqueo de recordatorios, conciliación. | CP-CU04-019 a 032 |
| Reloj/calendario | Un día hábil sin conciliar → escalación. | CP-CU04-032, 039 |
| Rendimiento | 200 consultas/registros/comprobantes; p95. | CP-CU04-040 a 042 |
| Aceptación | Flujo de cajera, comprobante, rechazo trazable. | CP-CU04-043 a 045 |

## 5. Análisis de caminos y V(G)

Las pruebas se diseñaron con los caminos esperados del RF, no con el código. En
la Fase 3 se verifica que el código tenga exactamente esas decisiones; en la
Fase 4 se recalcula V(G) por aristas−nodos+2, regiones y predicados+1.

| Operación | Predicados | V(G) | Caminos básicos | Casos |
|---|---:|---:|---|---|
| `Cliente.registrar_intento_kyc` | `exitoso`, `intentos >= 3` | 3 | fallo no terminal; tercer fallo; éxito | CP-CU01-002, 004, 005 |
| `Solicitud.respeta_limite` | límite por ingreso; tope absoluto | 3 | rechazo ingreso; rechazo tope; aceptación | CP-CU02-003, 005, 006 |
| `EvaluadorRiesgo.decidir` | listas; central disponible; puntaje | 4 | listas; timeout; puntaje bajo; aprobación | CP-CU03-008, 009, 010, 011 |
| `Cuota.valor_pendiente` | `estado == PAGADA` | 2 | pendiente; pagada | CP-CU04-001, 002 |
| `Pago.confirmar` | estado; monto suficiente | 3 | confirma; estado inválido; monto insuficiente | CP-CU04-013, 014, 015 |

**Regla de construcción:** no se agregan guardas adicionales a estas operaciones
sin actualizar el grafo, los casos y el informe. Las guardas de servicio (por
ejemplo, cliente no validado) viven fuera de la operación medida.

## 6. Datos y determinismo

| Dato | Valor | Uso |
|---|---|---|
| Fecha base | `2026-01-15T10:00:00Z` | Reloj fijo de toda la suite |
| Documento | `1000000001` | Cliente principal |
| Ingreso | `$1.000.000` | RF07/RF08 |
| Tope | `$2.000.000` | RF07/RF08 |
| Monto válido | `$1.500.000` | Camino feliz |
| Tasa mensual | `2,00 %` `[VALIDAR]` | Simulación/amortización |
| Puntaje mínimo | `600` `[VALIDAR]` | Evaluación |
| Mora | `3` y `7` días | RF06 |
| IDs | `SOL-0001`, `CRE-0001`, `PAG-0001` | `GeneradorIdSecuencial` |
| OTP | `123456`, luego `654321` | `ServicioOTPEnMemoria` |

No se usa `datetime.now()`, `random`, red ni base de datos en la suite. Cada
prueba crea su propio sistema en memoria; no hay estado global compartido.

## 7. Contrato de construcción

Las pruebas fijan las siguientes interfaces. La Fase 3 debe implementarlas sin
modificar `tests/`. Los nombres son en español sin tildes, como el diseño.

### 7.1 Paquetes

```text
src/domain/        enums, errores, cliente, solicitud, evaluacion, credito,
                   cuota, pago, politicas, calculadora, scoring, evaluador,
                   simulador, configuracion, auditoria, eventos
src/application/   puertos, dto, servicio_registro, servicio_solicitud,
                   servicio_panel, servicio_evaluacion, servicio_pago,
                   servicio_conciliacion, servicio_recordatorios,
                   servicio_desembolso, controladores
src/infrastructure/reloj, repositorios, adaptadores, composicion
```

### 7.2 Dominio

| Clase | Contrato usado por las pruebas |
|---|---|
| `Cliente` | Constructor con `numero_documento`, `nombre_completo`, `celular`, `correo`, `ingreso_mensual`, `zona`, `estado`, `historial_positivo`, `celular_verificado`. `autorizar_tratamiento(fecha, version)`, `registrar_intento_kyc(exitoso)`, `esta_validado()`, `crear_solicitud(monto, plazo, autorizacion, politica, numero=None)`, `calcular_monto_maximo(politica)`. |
| `Solicitud` | Constructor con `numero`, `cliente`, `monto`, `plazo_meses`, `politica`, `autorizacion_centrales`, `asesor_id`, `estado`. `respeta_limite()`, `monto_maximo_autorizado()`, `marcar_enviada(fecha)`, `marcar_en_evaluacion()`, `marcar_revision_manual(analista)`, `registrar_evaluacion(...)`, `otorgar_credito(...)`, `esta_pendiente()`. |
| `Evaluacion` | `puntaje`, `decision`, `motivo_rechazo`, `fecha_decision`, `origen`; valida [0,1000] y motivo obligatorio en rechazo. |
| `Credito` | `numero`, `documento_cliente`, `monto_aprobado`, `tasa_mensual`, `fecha_desembolso`, `cuotas`, `estado`; `saldo_pendiente`, `porcentaje_pagado()`, `esta_activo()`, `cuotas_pendientes()`, `siguiente_cuota()`. |
| `Cuota` | `numero`, `valor`, `fecha_vencimiento`, `estado`; `valor_pendiente()`, `dias_atraso(fecha)`, `marcar_en_verificacion()`, `marcar_pagada()`, `marcar_pago_rechazado()`, `revertir_a_atrasada()`. |
| `Pago` | `id_transaccion`, `credito_numero`, `documento_cliente`, `monto_pagado`, `fecha_pago`, `canal`, `cuotas`, `estado`; `total_cuotas()`, `confirmar()`, `rechazar(motivo)`, `revertir_cuotas(codigo)`, `distribucion_pendiente`, `escalado`, `codigo_soporte`. |
| `CupoEstandar` / `CupoHistorialPositivo` | `multiplicador()`, `tope_absoluto()`, `limite_por_ingreso(ingreso)`. |
| `CalculadoraAmortizacion` | `calcular_cuota(monto, tasa, plazo)`, `generar_cuotas(...)`. |
| `MotorScoring` | `calcular(cliente, solicitud, reporte) -> int`; fórmula determinista, documentada y marcada `[VALIDAR]`. |
| `EvaluadorRiesgo` | `decidir(solicitud, listas, reporte, central_disponible) -> ResultadoDecision`; acepta `motor` y `config`. |
| `SimuladorCredito` | `simular(monto, plazo, cliente, politica) -> SimulacionCredito`; campos `monto`, `cuota_mensual`, `total_a_pagar`, `explicacion_tasa`, `ajustado`, `mensaje_ajuste`. |
| `Configuracion` | `tope_monto`, `puntaje_minimo`, `tasa_mensual`, `umbral_pagado`, `horas_borrador`, `max_intentos_kyc`, `dias_conciliacion`, `timeout_central_seg`, `analista_default`. |

### 7.3 Aplicación e infraestructura

| Elemento | Contrato usado por las pruebas |
|---|---|
| `DatosRegistroCliente` | Campos del formulario de CU01. |
| `ImagenesKYC` | `frente`, `reverso`, `selfie` en bytes. |
| `ClienteCuotasDTO` | `documento`, `nombre`, `creditos`; cada crédito expone `numero`, `cuotas_pendientes`. |
| `ResultadoEvaluacion` | `estado`, `decision`, `puntaje`, `motivo`, `revision_manual`, `notificado`, `fecha_decision`, `fecha_notificacion`. |
| Servicios | `ServicioRegistroCliente`, `ServicioSolicitudCredito`, `ServicioPanelAsesor`, `ServicioEvaluacionSolicitud`, `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, `ServicioDesembolso` `[SOPORTE]`. |
| Controladores | Un controlador delgado por CU, con las operaciones públicas del DSS. |
| Puertos | `Reloj`, `ServicioOTP`, `ProveedorKYC`, `CompresorImagenes`, `Cifrador`, `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo`, `Notificador`, `GeneradorComprobante`, `GeneradorId`, `PublicadorEventos`, `BitacoraAuditoria` y repositorios. |
| Adaptadores en memoria | `RelojFijo`, `RelojSistema`, `ServicioOTPEnMemoria`, `ProveedorKYCStub`, `CompresorImagenesStub`, `CifradorSimulado`, `ConsultorListasStub`, `ConsultorCentralStub`, `NotificadorEnMemoria`, `GeneradorComprobanteFake`, `GeneradorIdSecuencial`, `BusEventosEnMemoria`, `BitacoraEnMemoria`, repositorios `*Memoria`. |
| Composición | `crear_sistema(**overrides) -> Sistema`; `Sistema` expone repositorios, puertos, servicios y los cuatro controladores. |
| Excepciones | `AutorizacionRequerida`, `DocumentoDuplicado`, `ImagenExcedida`, `KYCRechazado` (con `intentos_restantes`), `KYCEnRevisionManual`, `OtpInvalido`, `ClienteNoValidado`, `DatosInvalidos`, `CreditoActivoBloquea`, `MontoExcedeCupo`, `EstadoSolicitudInvalido`, `MotivoRechazoRequerido`, `SinCreditoActivo`, `PagoNoEnConciliacion`, `FondosInsuficientes`, `ReversionNoAutorizada`. |

`Cliente.crear_solicitud(..., numero=None)` y el número explícito en las
entidades son una extensión `[DISEÑO]` para inyectar IDs deterministas; no
cambian la responsabilidad de Creator.

## 8. Congelamiento

1. Se crea el repositorio Git y se hace un commit **solo con `tests/`**.
2. `tests/FROZEN.sha256` contiene el SHA-256 de cada archivo de prueba, de
   `conftest.py`, `support.py`, la matriz CSV y los criterios de aceptación.
3. La primera iteración de construcción mantuvo `tests/` intacto. En
   `183c9ba` se corrigió la preparación redundante de CP-CU04-044/045 y se
   regeneró el manifiesto; las aserciones se mantuvieron.
4. `tools/verificar_congelamiento.py` comprueba modificados, eliminados y
   agregados respecto al manifiesto vigente.
5. `tools/verificar_suite_historica.py` compara con el manifiesto original de
   `03c4fd4`, reconoce los cambios que coinciden con `183c9ba` y separa cambios
   posteriores nuevos.
6. `tools/congelar_pruebas.py` no escribe por defecto. La opción
   `--update-current` reemplaza explícitamente solo el manifiesto vigente; el
   original se recupera directamente desde Git.

**Estado real al cierre de Fase 2:** commit `03c4fd4`, 27 archivos en el
manifiesto, verificación sin diferencias en ese estado, y `python -m pytest -q`
→ error de colección `ModuleNotFoundError: No module named 'src'`, porque
`src/` aún no existe. Es el rojo esperado.

Comandos previstos:

```powershell
python -m pytest -q
python tools/verificar_congelamiento.py
python tools/verificar_suite_historica.py
python -m unittest discover -s tools/tests -v
```

## 9. Criterios de entrada y salida

**Entrada a Fase 3:** 125 IDs únicos, 0 IDs duplicados, manifiesto generado,
commit de congelamiento, suite roja por imports (no por sintaxis).

**Salida de Fase 4:** 125 casos ejecutados; 0 fallos; suite coincidente con el
manifiesto vigente posterior a la corrección documentada en `183c9ba`;
verificación histórica sin cambios nuevos respecto a ese commit; reporte con
duración y percentiles; hallazgos externos documentados.

## 10. Cobertura de requerimientos

| RF/RNF | Casos principales |
|---|---|
| RF01 | CP-CU01-002 a 005, 011 a 013 |
| RF02 | CP-CU03-001 a 007, 010 a 012, 018, 021, 022 |
| RF03 | CP-CU03-021, 023, 027 |
| RF04 | CP-CU03-008, 019, 025 |
| RF05 | CP-CU02-030, 031 |
| RF06 | CP-CU04-003 a 005, 026, 027 |
| RF07 | CP-CU02-001 a 006, 010, 018, 020, 032, 033 |
| RF08 | CP-CU02-007 a 010 |
| RF09 | CP-CU02-022 a 024, 034; CP-CU04-007 a 009 |
| RF10 | CP-CU03-009, 017, 020, 029 |
| RF11 | CP-CU03-013 a 016, 019, 022, 024 |
| RF12 | CP-CU02-017, 018, 033, 035 |
| RF13 | CP-CU02-019, 035 |
| RF14 | CP-CU01-001, 006, 007, 015 |
| RF15 | CP-CU02-028, 029 |
| RF16 | CP-CU02-025 a 027 |
| RF17 | CP-CU04-011, 025, 044 |
| RF18 | CP-CU04-001, 002, 006, 010, 011, 013 a 016, 023, 028, 029, 033, 037, 044 |
| RF19 | CP-CU04-022, 033, 043 |
| RF20 | CP-CU04-019, 033, 043 |
| RF21 | CP-CU04-012, 024, 036 |
| RF22 | CP-CU04-023, 044 |
| RF23 | CP-CU04-010, 020, 034 |
| RF24 | CP-CU04-021, 035 |
| RF25 | CP-CU04-017, 018, 029 a 031, 038, 045 |
| RF26 | CP-CU04-032, 039, 045 |
| RNF01 | CP-CU03-027, 030 |
| RNF02 | CP-CU01-014 + inspección del adaptador |
| RNF03 | CP-CU03-030 |
| RNF04 | Verificación manual en Android 9+ |
| RNF05 | CP-CU03-024 |
| RNF06 | Verificación documental/CI |
| RNF07 | CP-CU04-040, 041 |
| RNF08 | CP-CU01-010, 014 |
| RNF09 | CP-CU02-028, 029 (parcial) |
| RNF10 | CP-CU04-023, 042, 044 |
| RNF11 | CP-CU03-024; CP-CU04-032 |

## 11. Riesgos y limitaciones

| Riesgo | Mitigación |
|---|---|
| Las pruebas congeladas fijan APIs que pueden necesitar ajustes menores. | El contrato se documenta aquí; cualquier ajuste se marca `[VALIDAR]` y no se hace pasar la prueba cambiándola. |
| RNF02/RNF04/RNF06 no son demostrables solo con pytest. | Inspección, sesión en dispositivo y verificación de CI en Fase 4. |
| RNF07 y RNF09 están marcados `[VALIDAR]` en el consolidado. | Se reportan como supuestos y se miden en el entorno académico. |
| Las pruebas de rendimiento en memoria no representan producción. | Se declara el entorno y se reportan p95, no promedios. |
| El umbral 600 y la fórmula de scoring no son normativos. | Fórmula determinista documentada; pruebas de rango/monotonía, no de verdad legal. |
| El reloj de calendario no modela festivos. | Solo sábados/domingos; se marca `[VALIDAR]` con tesorería. |

## 12. Correspondencia con la rúbrica

- **Pruebas antes de construir (30 %):** 125 casos escritos y congelados antes
  de `src/`, con commit y hashes.
- **Especificación (15 %):** cada caso cita CU, RF/RNF y criterio; la matriz
  consolida la trazabilidad.
- **Rendimiento/usuario/camino (15 %):** `tests/performance/`, criterios de
  aceptación y análisis V(G) con caminos básicos.
- **Construcción con agente (15 %):** el contrato de interfaces y la suite
  congelada son la entrada de la Fase 3.
- **Validación (15 %):** criterios de entrada/salida y manifiesto verificable.
- **Recomendaciones (10 %):** riesgos, supuestos y límites declarados.
