# Reporte de la Fase 4 — Validación

Fecha: 2026-12-03
Commit de construcción: `a12ac4e`
Commit de la corrección de aceptación: `183c9ba`

## 1. Entorno y comandos

| Elemento | Valor |
|---|---|
| Sistema | Windows, PowerShell |
| Python | 3.13.7 |
| pytest | 9.2.0 |
| Persistencia | Repositorios en memoria |
| Red / base de datos / azar | No usados |
| Reloj | `RelojFijo` (2026-01-15T10:00:00Z) |

Comandos ejecutados:

```powershell
python -m pytest -q
python tools/verificar_congelamiento.py
python tools/medir_rendimiento.py
```

## 2. Resultado funcional

```text
125 tests collected
125 passed
```

- 0 fallos.
- 0 errores de colección.
- 125 IDs `CP-CUxx-nnn` únicos; 0 duplicados.
- `tests/` coincide con el manifiesto regenerado después de la corrección
  aprobada de `CP-CU04-044` y `CP-CU04-045`.
- `python tools/verificar_congelamiento.py` → `Congelamiento intacto.`

### 2.1 Distribución por nivel

| Nivel | Casos | Evidencia |
|---|---:|---|
| Unidad | 62 | Reglas de negocio aisladas: KYC, cupo, scoring, cuota, pago. |
| Componente | 43 | Servicio + adaptadores en memoria: registro, solicitud, evaluación, pago. |
| Sistema | 12 | Controlador + sistema completo en memoria. |
| Rendimiento | 4 | RNF01, RNF03, RNF07 y RNF10. |
| Aceptación | 4 | Contrato observable de CU02 y CU04. |
| **Total** | **125** | |

## 3. Rendimiento histórico medido

El arnés `tools/medir_rendimiento.py` repite los escenarios de
`tests/performance/test_rendimiento.py`. Los tiempos son de una ejecución
académica en memoria y no sustituyen una prueba de producción.

| Escenario | p50 | p95 | Máximo | Umbral | Resultado |
|---|---:|---:|---:|---:|---|
| 500 evaluaciones en un lote (RNF01; comportamiento funcional RNF03) | 0,02 ms | 0,03 ms | 0,10 ms | 30 s por evaluación | OK en memoria |
| 200 consultas por cédula (RNF07) | 0,78 ms | 1,12 ms | 1,76 ms | 3 s | OK |
| 200 registros de pago (RNF07) | 0,01 ms | 0,01 ms | 0,05 ms | 3 s | OK |
| 200 comprobantes (RNF10) | 0,01 ms | 0,01 ms | 0,12 ms | 30 s | OK |

Lectura:

- En esa ejecución, las 500 evaluaciones terminan en `APROBADA` o `RECHAZADA`.
  Esto no mide una tasa sostenida de 500 por hora ni disponibilidad.
- Las 200 consultas devuelven créditos y las 200 operaciones de pago generan su
  comprobante.
- Los umbrales se cumplen con varios órdenes de magnitud de margen en memoria.
  El resultado no demuestra el comportamiento bajo latencia de red, base de
  datos o dispositivos reales.

## 3.1 Medición post-construcción — corrección 11

`tools/medir_rendimiento.py` amplía el registro sin modificar
`tests/performance/test_rendimiento.py` ni sus cuatro casos históricos. Las
latencias se tomaron con `time.perf_counter`; el reloj fijo solo controla el
tiempo del dominio. La ejecución fue secuencial (concurrencia 1), sin espera ni
calentamiento, con adaptadores y repositorios en memoria, en Windows 11
(10.0.26200) / Python 3.13.2, CPU reportada Intel64 Family 6 Model 126
Stepping 5, sobre un equipo compartido. No hubo red ni base de datos. Las
latencias incluyen la validación del resultado; el tiempo total incluye el
arnés de ejecución y validación. Tasa = completadas / tiempo total.
El P95 usa rango más próximo `ceil(0.95*n)`. Las métricas se observaron una vez
y no son garantías de producción.

| Escenario / referencia | Muestras | Iniciadas | Completadas | Fallidas | Tiempo total | Tasa (ops/s) | Media | P95 | Máxima | Concurrencia | Evidencia y resultado |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Evaluar + notificar (simulado), CP-POST-PERF-004 | 500 | 500 | 500 | 0 | 0,0260 s | 19208,83 | 0,052 ms | 0,068 ms | 6,136 ms | 1 | Tiempo real local por llamada; lote acelerado, no mide 500/h sostenidas ni disponibilidad. P95 local <30 s. |
| Consultar créditos, CP-POST-PERF-005 | 200 | 200 | 200 | 0 | 0,4330 s | 461,91 | 2,163 ms | 5,444 ms | 12,604 ms | 1 | P95 <3 s en memoria; umbral RNF07 sigue `[VALIDAR]`. |
| Registrar pagos, CP-POST-PERF-006 | 200 | 200 | 200 | 0 | 0,0032 s | 62617,41 | 0,016 ms | 0,022 ms | 0,238 ms | 1 | Registros y comprobantes simulados completados; P95 <3 s bajo el supuesto pendiente. |
| Generar comprobante directamente, CP-POST-PERF-007 | 200 | 200 | 200 | 0 | 0,0011 s | 174443,96 | 0,005 ms | 0,016 ms | 0,109 ms | 1 | Mide el `GeneradorComprobanteFake`, no el envío, renderizado PDF ni legibilidad visual; P95 <30 s en el doble. |

Las 500 evaluaciones terminan en estado terminal y el controlador informa
notificación simulada; la duración acelerada no debe convertirse en una tasa
horaria ni extrapolarse. El escenario sostenido de una hora, con 500 llegadas
uniformes cada 7,2 s y concurrencia 1, queda especificado en
[`02_diseno_pruebas.md`](02_diseno_pruebas.md), pero no se ejecutó. No se midió
disponibilidad de 99,5 %. Para RNF10 se separa esta llamada directa al generador
del tiempo histórico de registro de pago que incluía generar un comprobante.

Las tres pruebas de instrumentación `CP-POST-PERF-001` a `003` aprobaron:
P95 con rango más próximo, conteo visible de fallo y rechazo explícito de un
lote sin muestras. Son pruebas post-construcción del arnés, no validación
externa de los RNF.

## 4. Recalculo de complejidad ciclomática — corrección 12

Este análisis retrospectivo usa el código vigente y grafos intraprocedimentales.
Cada `if`/`elif` y la condición del ciclo `for` se cuenta como decisión; las
llamadas a otros métodos son acciones y no se expanden. En particular, el ciclo
de `Pago.confirmar` sí se incluye. Los cinco grafos tienen una entrada, una
salida y `P=1`; en cada fila coinciden `E−N+2P` y decisiones+1.

| Operación | Nodos | Aristas | Componentes P | E−N+2P | Decisiones | Decisiones+1 | Caminos básicos |
|---|---:|---:|---:|---:|---:|---:|---|
| `Cliente.registrar_intento_kyc` | 8 | 9 | 1 | 3 | 2 | 3 | Éxito; fallo no terminal; tercer fallo |
| `Solicitud.respeta_limite` | 7 | 8 | 1 | 3 | 2 | 3 | Rechazo por ingreso; rechazo por tope; aceptación |
| `EvaluadorRiesgo.decidir` | 10 | 12 | 1 | 4 | 3 | 4 | Listas; central no disponible; puntaje bajo; aprobación |
| `Cuota.valor_pendiente` | 5 | 5 | 1 | 2 | 1 | 2 | Cuota pagada; cuota pendiente |
| `Pago.confirmar` | 9 | 11 | 1 | 4 | 3 | 4 | Estado inválido; fondos insuficientes; cero iteraciones; una o más iteraciones |

Los grafos editables y renderizados, junto con el conjunto base y las pruebas
que recorren cada camino, están en
[`docs/02_diseno_pruebas.md`](02_diseno_pruebas.md#5-analisis-de-caminos-y-vg)
y [`docs/diagramas/`](diagramas/).

En CU01 la numeración documental queda normalizada como P1 éxito
(CP-CU01-005), P2 fallo no terminal (CP-CU01-002/003) y P3 tercer fallo
(CP-CU01-004). Las etiquetas de camino 1 y 2 en los docstrings históricos
CP-CU01-002/003 son descripciones anteriores, no representan rutas
independientes diferentes; las pruebas no se modificaron.

En `Pago.confirmar`, CP-CU04-014 cubre el estado inválido, CP-CU04-015 los
fondos insuficientes y CP-CU04-013 la confirmación con una cuota. CP-POST-029
comprueba a nivel de sistema la confirmación integrada de dos cuotas. Las dos
iteraciones de este último recorren la misma arista de ciclo y no incrementan
el conjunto de caminos independientes. La ruta estructural de cero iteraciones
no es válida para un `Pago` construido normalmente porque `__post_init__`
exige al menos una cuota; la lista es mutable, pero no se altera una instancia
para probar un estado inválido. Los caminos factibles tienen cobertura y no se
añadieron pruebas duplicadas.

## 5. Cobertura de requerimientos

| Tipo | Cobertura | Evidencia |
|---|---|---|
| RF | 26/26 con asociaciones de casos de prueba | La asociación es trazabilidad, no prueba de satisfacción; la evidencia y sus limitaciones se revisan requisito por requisito. |
| RNF | 11 especificados y trazados; validación heterogénea y parcial | Ver alcance por requisito abajo. La trazabilidad no equivale a cumplimiento. |

Las descripciones siguientes transcriben el alcance documentado en
[`01_diseno_grasp.md`](01_diseno_grasp.md); la fuente normativa original no está
disponible en el repositorio. “Directa” significa una medición/observación en
el entorno automatizado del proyecto, no evidencia de producción.

| RNF | Descripción y criterio verificable | Pruebas asociadas | Evidencia realmente obtenida | Alcance y limitaciones | Estado de validación |
|---|---|---|---|---|---|
| RNF01 | Al menos 95 % de decisiones y notificaciones en menos de 30 s; criterio medible mediante p95 <30 s. | `CP-CU03-027`, `CP-CU03-030`, `CP-POST-PERF-004` | `CP-CU03-027` compara marcas del `RelojFijo`, no mide duración. `CP-CU03-030` registró históricamente p95 0,03 ms; la ampliación usa reloj monotónico y obtuvo p95 0,068 ms con notificación simulada. | Medición local secuencial, sin latencia de proveedor ni producción; el reloj fijo controla solo el dominio. | Parcial: medición real de ejecución local; evidencia de entrega externa pendiente. |
| RNF02 | AES-256 en reposo y TLS 1.3 en tránsito; verificar algoritmo, configuración y protección efectiva de datos. | `CP-CU01-014` | El caso comprueba compresión → llamada al `CifradorSimulado` → KYC, y el límite de tamaño. | No ejecuta AES-256, TLS ni inspección de tráfico/disco; el doble solo prueba el contrato del puerto. | Simulada; cifrado real pendiente de auditoría en adaptadores y entorno de producción. |
| RNF03 | 500 solicitudes por hora y disponibilidad ≥99,5 %; verificar throughput, errores/pérdidas y uptime. | `CP-CU03-030`, `CP-POST-PERF-004` | Lote acelerado nuevo: 500 iniciadas, 500 completadas, 0 fallidas en 0,0260 s; tasa observada 19208,83 ops/s, p95 0,068 ms. | El tiempo del lote no es una hora de carga sostenida. El plan de 3600 s/500 llegadas está documentado pero no ejecutado; la ventana de disponibilidad tampoco está definida ni medida. | Parcial para un lote acelerado en memoria; throughput horario y disponibilidad pendientes. |
| RNF04 | Uso de la aplicación en Android 9+ con 2 GB; verificar finalización del flujo y ausencia de cierre inesperado en dispositivo. | Ninguna prueba automatizada ni evidencia de sesión en dispositivo encontrada. | El requisito y la sesión manual están descritos como plan. | El repositorio es un backend; no acredita app, dispositivo ni ejecución Android. | Pendiente de evidencia externa. |
| RNF05 | Retención durante cinco años de listas y registros de auditoría; verificar recuperación durante el periodo y política de retención. | `CP-CU03-024` | Comprueba fecha, usuario y resultado del evento, y que el objeto no admita asignación a su campo congelado. | Evento y bitácora en memoria; no hay almacenamiento durable, política ejecutada ni prueba de retención de cinco años. | Parcial para atributos/inmutabilidad del objeto; retención efectiva pendiente. |
| RNF06 | La suite de scoring debe aprobar antes de desplegar cambios; verificar una barrera CI/CD que bloquee el despliegue si falla. | No se encontró prueba de CI asociada. | El requisito está descrito, pero no se encontró workflow en `.github/workflows/` ni evidencia de ejecución/gating. | La congelación histórica y la ejecución local de pytest no prueban una barrera de despliegue. | Pendiente de evidencia externa/configuración CI. |
| RNF07 | Al menos 95 % de consultas y registros de pago en menos de 3 s; verificar p95 por operación. | `CP-CU04-040/041`, `CP-POST-PERF-005/006` | Históricas: p95 1,12 ms en consultas y 0,01 ms en pagos. Ampliación: p95 5,444 ms en consultas y 0,022 ms en pagos, 200 operaciones completadas por escenario y 0 fallos. | Medición secuencial en memoria, sin red ni base de datos. Umbral de 3 s sigue `[VALIDAR]`; no consta aprobación. | Parcial en entorno académico; umbral de negocio y rendimiento de producción pendientes. |
| RNF08 | Imágenes después de compresión ≤300 KB; verificar el tamaño entregado a KYC, incluido el límite. | `CP-CU01-010`, `CP-CU01-014`, `CP-POST-008/009` | Rechazo de imagen mayor al límite; el flujo acepta 307199 y 307200 bytes usando compresor stub. | Verifica control de tamaño con dobles; no prueba ratio/calidad/tiempo de compresión real en dispositivo. | Comprobado en el contrato simulado; compresión real no validada. |
| RNF09 | Persistencia local de borrador durante 24 h sin conexión; verificar lectura tras desconexión y reinicio durante ese plazo. | `CP-CU02-028/029`, `CP-POST-025/026` (evidencia relacionada, parcial) | Se comprueba recuperación a las 71 h y falta de recuperación a las 73 h en repositorios en memoria. | La expiración/recuperación de un borrador de 72 h no prueba persistencia local offline durante 24 h. No se simula almacenamiento del dispositivo, reinicio ni pérdida de red. | Pendiente de validación del RNF; solo comportamiento relacionado del borrador backend comprobado. |
| RNF10 | Comprobante legible generado y enviado en menos de 30 s; medir generación/envío y verificar contenido legible en el canal/dispositivo. No se define una rúbrica de “legible”. | `CP-CU04-023/042/044`, `CP-POST-PERF-007` | El histórico `CP-CU04-042` mide el registro completo y reportó p95 0,12 ms; la ampliación mide directamente 200 llamadas al generador fake, p95 0,016 ms, con contenido no vacío. | El generador es simulado; la medición directa no incluye envío, PDF real, legibilidad visual ni entrega externa. | Parcial: generación local medida; envío real y criterio verificable de legibilidad pendientes. |
| RNF11 | Bitácora append-only; verificar que eventos no puedan modificarse/eliminarse y permanezcan almacenados. | `CP-CU03-024`, `CP-CU04-032` | Se comprueba evento de auditoría y que un objeto `EventoAuditoria` congelado no admita modificación. | Bitácora en memoria; no prueba borrado del almacenamiento, durabilidad ni retención. | Parcial: inmutabilidad de objeto/evento en memoria; append-only durable pendiente. |

No se declara ningún RNF plenamente validado en un entorno de producción. Los
umbrales y sesiones indicados como plan o criterio no se presentan como
aprobaciones, resultados de usuario ni ejecuciones de CI.

### Criterios de aceptación por caso de uso

El archivo histórico [`../tests/acceptance/criterios_aceptacion.md`](../tests/acceptance/criterios_aceptacion.md)
define criterios y participantes previstos. Se conserva intacto. Sus
descripciones de “acordar”, “ejecutar” o “firmar” son pasos del proceso y no
acreditan por sí mismos que ocurrieron.

| CU | Criterios definidos y participantes/métricas | Pruebas automatizadas realmente disponibles | Sesión alfa/beta/aceptación y aprobación |
|---|---|---|---|
| CU01 | Alta validada con OTP/KYC/consentimiento; tercer fallo va a revisión manual; imagen ≤300 KB; cifrado; Android 9+/2 GB. Alfa: 3 asesores, 5 altas simuladas y ≥4/5 sin ayuda. El criterio no precisa si las 5 altas son en total o por asesor. | No hay prueba etiquetada como aceptación. `CP-CU01-015`, `CP-CU01-011`, `CP-CU01-010/014` verifican contratos de sistema/componente; RNF02 usa doble y RNF04 no tiene prueba de dispositivo. | No se encontró ejecución, lista de participantes, acta ni aprobación de negocio. Alfa y dispositivo pendientes. |
| CU02 | Límites de cupo e historial, bloqueo RF09 al <80 %, transparencia de cuota/total/tasa, borrador y OTP asistido. Aceptación: 9/10 clientes sin ayuda en <10 min y 9/10 identifican cuota y total; el umbral lleva `[VALIDAR]`. | `CP-CU02-002/010`, `CP-CU02-017/019`, `CP-CU02-022/023`, `CP-CU02-028/029` verifican reglas; `CP-CU02-035` comprueba campos de simulación. Ninguna mide comprensión o tiempo de uso humano. | No se encontró sesión con clientes, medición, acta ni aprobación del umbral. |
| CU03 | Riesgo debe aceptar umbral/fórmula como parámetros `[VALIDAR]`; rechazo por listas no debe revelar detalle. No se especifican cantidad de participantes ni formato de acta. | No hay prueba etiquetada como aceptación; `CP-CU03-008/019/025` y `CP-CU03-028/029` verifican listas y flujos automatizados en otros niveles. `CP-CU03-030` es medición local, no sesión de Riesgo. | No se encontró aprobación de Riesgo/profesor ni sesión con usuarios. La regla de negocio continúa pendiente. |
| CU04 | Consulta/registro, confirmación provisional, bloqueo de recordatorios, pago multicuota, conciliación/reversión, mora y escalación. Beta: 20 tiendas durante un mes; ningún pago perdido, registro de cajera <2 min y conciliación T+1. Aceptación: 9/10 cajeras sin ayuda. | `CP-CU04-023/040-044` comprueban contratos, rendimiento local y aviso; `CP-CU04-043` mide el controlador (<120 s), no tarea humana; `CP-CU04-045` verifica rechazo trazable, no escalación RF26. | No se encontró beta, sesión de cajeras/tesorería, reporte de pagos perdidos ni acta de aprobación. Conciliación T+1 sigue sin validación con usuarios/operación real. |

**Balance:** los criterios están documentados; los contratos automatizados cubren
solo aspectos observables del backend. No se encontraron actas, aprobación del
profesor/negocio, sesiones alfa/beta ni resultados de CI. La aclaración del
usuario sobre RF09 se registra como interpretación funcional, no como
aprobación normativa del profesor. No se añadieron pruebas de aceptación para
CU01 o CU03 por simetría de cantidades.

## 6. Hallazgos y acciones

| Hallazgo | Acción | Estado |
|---|---|---|
| `CP-CU04-044` y `CP-CU04-045` registraban dos veces el mismo documento y contradecían `CP-CU01-013`. | Se eliminó la llamada redundante a `registrar_cliente`, con aprobación del usuario; se regeneró el manifiesto. | Corregido en `183c9ba`. |
| Los umbrales de RNF07 son un supuesto `[VALIDAR]`. | Se midió p95 y se declara el entorno académico. | Documentado. |
| Las pruebas de rendimiento no modelan red ni base de datos. | Se reporta la limitación y no se extrapola a producción. | Documentado. |
| RNF02, RNF04, RNF06 y RNF09 no son demostrables solo con pytest. | Se listan como verificación externa o parcial para el informe final. | Pendiente externo. |

## 7. Criterio de salida de la Fase 4

- 125/125 casos ejecutados y en verde.
- 0 modificaciones no justificadas a `tests/`.
- Manifiesto verificado.
- Percentiles de rendimiento medidos y reportados.
- Hallazgos externos documentados.
- Insumos listos para la Fase 5 (`TRABAJO_FINAL.md`).

## 8. Reproducción histórica posterior de `a12ac4e`

El 3 de diciembre de 2026 se volvió a ejecutar el estado de primera
implementación en un worktree detached de `a12ac4e`, fuera de la rama
principal. Estos archivos son **reproducciones posteriores**, no registros
originales de la construcción.

Entorno de la reproducción: Windows, Python 3.13.2 y pytest 9.2.0. La suite
completa obtuvo **123 aprobadas y 2 fallidas en 2.75 s**. Los dos fallos fueron
CP-CU04-044 y CP-CU04-045; ambas reproducciones individuales volvieron a
producir `DocumentoDuplicado` durante la preparación, antes de alcanzar las
aserciones de pago.

La evidencia íntegra está preservada en
[`evidencia/reproduccion_a12ac4e/`](evidencia/reproduccion_a12ac4e/):

- [Reporte de reproducción](evidencia/reproduccion_a12ac4e/reporte_reproduccion.txt)
- [Salida de suite completa](evidencia/reproduccion_a12ac4e/suite-completa.txt)
  y [JUnit de suite completa](evidencia/reproduccion_a12ac4e/suite-completa.xml)
- [Traza completa CP-CU04-044](evidencia/reproduccion_a12ac4e/cp-cu04-044.txt)
  y [JUnit individual](evidencia/reproduccion_a12ac4e/cp-cu04-044.xml)
- [Traza completa CP-CU04-045](evidencia/reproduccion_a12ac4e/cp-cu04-045.txt)
  y [JUnit individual](evidencia/reproduccion_a12ac4e/cp-cu04-045.xml)
- [Entorno](evidencia/reproduccion_a12ac4e/entorno.txt),
  [comandos](evidencia/reproduccion_a12ac4e/comandos.txt) y
  [estado final](evidencia/reproduccion_a12ac4e/estado-final.txt)

La corrección posterior de `183c9ba` retiró la preparación redundante de ambas
pruebas y mantuvo sus aserciones; el reporte de Fase 3 registra después
125/125. Esa suite corregida es distinta de la suite reproducida aquí en
`a12ac4e`.

## 9. Regresión posterior de RF09: capital amortizado

El usuario confirmó el 2026-12-03 que RF09 mide el porcentaje del capital
original amortizado: menos del 80 % bloquea CU02; 80 % exacto o más permite
solicitar. El porcentaje de cuotas pagadas no es sustituto de esa medida.

Antes de cambiar producción se ejecutaron las pruebas nuevas de
`tests/post_build/test_rf09_capital_threshold.py`: **7 fallidas**, porque
`Cuota` no representaba el abono a capital. Tras el cambio, la regresión
completa obtuvo **132 passed**: los 125 casos históricos más 7 pruebas nuevas.
Las ejecuciones post-construcción `CP-CU04-046` (tres límites),
`CP-CU02-036` (tres decisiones de elegibilidad) y `CP-CU04-047` (generación
del plan) distinguen 79,99 %, 80 % y 80,01 %, usan abonos a capital desiguales
y comprueban que la amortización francesa conserva el principal.

Los casos históricos CP-CU04-007/008/009, CP-CU02-022/023 y sus aserciones no
se modificaron. Sus constructores crean cuotas iguales sin desglose de
intereses; esos escenarios continúan pasando, pero por sí solos no distinguen
capital amortizado de proporción de cuotas. Las regresiones nuevas están
separadas como ampliación posterior; no se regeneró `tests/FROZEN.sha256`.
La ampliación permanece fuera de la matriz congelada original; los verificadores
históricos deben reportarla como archivo agregado, no como una modificación
reconocida de las pruebas pre-construcción.

## 10. Cierre técnico y documental de la fase B

### 10.1 Correcciones 04–06

| Corrección | Resultado documentado |
|---|---|
| 04 — Coherencia | La referencia documental de RF16 se corrigió de CU06 a CU02. La interpretación de RF09 como capital amortizado fue aclarada por el usuario el 2026-12-03; no es una aprobación normativa del profesor. La fuente normativa original no está disponible en el repositorio. |
| 05 — RF09 | Se diseñaron y ejecutaron siete pruebas post-construcción antes de cambiar producción: siete fallidas (RED) por no representar el abono a capital; tras añadir el desglose de capital y corregir el cálculo, siete pasaron (GREEN). La regresión final obtuvo 132 aprobadas: 125 pruebas históricas corregidas y siete ampliaciones. |
| 06 — Funcionalidades revisadas | RF11, RF26, el momento de validar el monto de un pago y el significado de `monto_conciliado` permanecen pendientes de confirmación. No se implementaron reglas inferidas. `ServicioDesembolso` continúa documentado como soporte, no como un quinto caso de uso; el envío automático de recordatorios no está exigido explícitamente por las fuentes disponibles. |

La matriz de los siete escenarios RF09 está en
[`trazabilidad_ampliaciones_post_build.csv`](trazabilidad_ampliaciones_post_build.csv).
No se modificaron las pruebas históricas ni
`tests/trazabilidad/matriz_cp.csv`, y no se regeneró ningún manifiesto.

### 10.2 Modos de verificación

La suite original corresponde a `03c4fd4`; la suite histórica corregida,
incluidas las dos preparaciones corregidas de aceptación, corresponde a
`183c9ba`. Las pruebas nuevas de RF09 son ampliaciones posteriores autorizadas
en `tests/post_build/`.

```powershell
# Estricto: compara con el manifiesto vigente; informa las ampliaciones como agregados.
python tools/verificar_congelamiento.py

# Estricto: verifica el estado histórico corregido y rechaza cualquier cambio posterior.
python tools/verificar_suite_historica.py

# Permite solo archivos nuevos bajo tests/post_build/; verifica intactos
# los archivos históricos y el manifiesto corregido.
python tools/verificar_suite_historica.py --allow-post-build
```

Los dos comandos estrictos retornan código 1 mientras exista la ampliación
post-build, porque no forma parte del manifiesto histórico. El modo
`--allow-post-build` retorna 0 si no hay modificaciones ni eliminaciones
históricas, el manifiesto coincide exactamente con el preservado en `183c9ba`
y no hay archivos agregados fuera de `tests/post_build/`. Informa las
ampliaciones autorizadas por separado.

### 10.3 Resultados de cierre

| Comando / comparación | Resultado |
|---|---|
| `python -m pytest -q` | 132 passed. |
| `python -m unittest discover -s tools/tests -v` | 13 pruebas independientes passed. |
| `python tools/verificar_congelamiento.py` | Código 1: cero modificados, cero eliminados y un agregado post-build; es el comportamiento estricto esperado. |
| `python tools/verificar_suite_historica.py` | Código 1: reconoce la corrección histórica de `183c9ba` y rechaza el agregado posterior en modo estricto. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0: estado histórico intacto; informa por separado el archivo autorizado `tests/post_build/test_rf09_capital_threshold.py`. |
| `git diff --check` | Sin errores. |
| Git: `3b45f08` frente al estado de cierre | Único cambio bajo `tests/`: el nuevo archivo autorizado de `tests/post_build/`; los archivos históricos y el manifiesto no cambiaron. |

El modo estricto sigue disponible para detectar cualquier diferencia respecto
al manifiesto y a la suite corregida. El modo permisivo no agrega los archivos
post-build al manifiesto ni valida cambios históricos contra la suite vigente:
compara los archivos históricos directamente con Git y solo tolera nuevas
rutas bajo `tests/post_build/`.

## 11. Corrección 10 — alcance RNF y aceptación

Se precisaron las diferencias entre requisitos trazados, evidencia local en
memoria, pruebas con dobles y validaciones externas pendientes. También se
documentaron los criterios de aceptación por CU sin cambiar
`tests/acceptance/criterios_aceptacion.md` ni las pruebas históricas de
aceptación. No se añadieron pruebas automatizadas ni infraestructura.

Verificación realizada después de los cambios documentales:

| Comando / comprobación | Resultado |
|---|---|
| `python -m pytest -q` | 154 passed in 3.46s. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0; suite histórica intacta y seis archivos post-build reportados como ampliaciones autorizadas. |
| `git diff --check` | Sin errores. |
| `git diff --exit-code 3b45f08 -- tests ':!tests/post_build/**'` | Sin diferencias en archivos históricos. |
| Comparación de `tests/acceptance/`, `tests/FROZEN.sha256` y `tests/trazabilidad/matriz_cp.csv` con `3b45f08` | Sin diferencias. |
| `docs/trazabilidad_consolidada.csv` | 154 filas e identificadores únicos; las 154 referencias coinciden con nodos recolectados por pytest. |

## 12. Corrección 11 — verificación del plan de carga

Las mediciones de una ejecución se detallan en la sección 3.1. La suite
histórica de rendimiento y sus aserciones no se modificaron. Verificaciones
posteriores a la corrección:

| Comando / comprobación | Resultado |
|---|---|
| `python -m pytest -q` | 157 passed in 1.86s. |
| `python -m unittest discover -s tools/tests -v` | 13 pruebas, OK. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0; suite histórica intacta y siete archivos post-build autorizados. |
| `git diff --check` | Sin errores. |
| Comparación contra `3b45f08` | Sin cambios en pruebas históricas, `tests/FROZEN.sha256` ni `tests/trazabilidad/matriz_cp.csv`. |
| Matriz consolidada y complementaria | 161 filas consolidadas y 36 complementarias; IDs únicos; 157 referencias pytest y cuatro funciones de medición resuelven. |

Las cuatro mediciones aceleradas completaron sus volúmenes sin fallos; no se
ejecutó el plan sostenido de una hora ni una prueba de disponibilidad. Los
umbrales de RNF07 siguen pendientes de aprobación, y las mediciones locales
simuladas no se presentan como evidencia de producción.

## 13. Validación final de consolidación — corrección 14

Ejecución final el 4 de diciembre de 2026 en Windows / PowerShell, Python
3.13.2 y pytest 9.2.0. La suite usa repositorios/adaptadores en memoria; no se
usaron red, base de datos ni datos personales de usuarios.

| Comando / comprobación | Resultado |
|---|---|
| `python -m pytest -v --junitxml=docs/evidencia/validacion_final.xml` | 157 aprobadas, 0 fallidas y 0 errores; duración reportada por pytest: 5,66 s. El atributo `time` del XML registra 2,893 s de tiempo de casos. |
| `python -m unittest discover -s tools/tests -v` | 13 pruebas independientes, OK; 0,485 s. No se contabilizan como pruebas funcionales FinTech. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0; suite histórica intacta respecto al estado corregido `183c9ba`, sin cambios históricos nuevos y siete archivos post-build reconocidos. |
| `git diff --exit-code 3b45f08 -- tests ':!tests/post_build/**'` | Código 0; no hay diferencias en las pruebas históricas, manifiesto ni matriz histórica respecto a `3b45f08`. |
| `git diff --check` | Sin errores tras retirar el espacio final de la fecha en `TRABAJO_FINAL.md`. |
| Informe JUnit | XML parseado correctamente: 157 casos, 0 fallos/errores. El nombre del equipo se sustituyó por `local`; el escaneo no encontró secretos ni rutas/nombres personales innecesarios. |

El tiempo agregado de pytest y el tiempo de casos registrado en JUnit corresponden
a mediciones distintas del mismo comando; se informan ambos sin tratarlos como
una sola métrica. La evidencia está en
[`evidencia/validacion_final.xml`](evidencia/validacion_final.xml). Esta
validación automatizada no cambia el alcance: no demuestra la carga sostenida
de RNF03, disponibilidad, desempeño de producción ni integraciones externas.
