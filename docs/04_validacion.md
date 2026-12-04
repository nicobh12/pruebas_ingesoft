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

## 3. Rendimiento medido

El arnés `tools/medir_rendimiento.py` repite los escenarios de
`tests/performance/test_rendimiento.py`. Los tiempos son de una ejecución
académica en memoria y no sustituyen una prueba de producción.

| Escenario | p50 | p95 | Máximo | Umbral | Resultado |
|---|---:|---:|---:|---:|---|
| 500 evaluaciones (RNF03/RNF01) | 0,02 ms | 0,03 ms | 0,10 ms | 30 s | OK |
| 200 consultas por cédula (RNF07) | 0,78 ms | 1,12 ms | 1,76 ms | 3 s | OK |
| 200 registros de pago (RNF07) | 0,01 ms | 0,01 ms | 0,05 ms | 3 s | OK |
| 200 comprobantes (RNF10) | 0,01 ms | 0,01 ms | 0,12 ms | 30 s | OK |

Lectura:

- No hay pérdida de evaluaciones: las 500 solicitudes terminan en `APROBADA` o
  `RECHAZADA`.
- Las 200 consultas devuelven créditos y las 200 operaciones de pago generan su
  comprobante.
- Los umbrales se cumplen con varios órdenes de magnitud de margen en memoria.
  El resultado no demuestra el comportamiento bajo latencia de red, base de
  datos o dispositivos reales.

## 4. Recalculo de complejidad ciclomática

Convención: se cuentan las decisiones de negocio declaradas en la Fase 2. Los
recorridos simples de colecciones se modelan como un nodo de acción compuesta,
sin ramas internas; esta convención se fijó antes de construir y aplica a
`Pago.confirmar`.

| Operación | Nodos | Aristas | V(G) = E−N+2 | Regiones | Predicados+1 | Caminos básicos |
|---|---:|---:|---:|---:|---:|---|
| `Cliente.registrar_intento_kyc` | 8 | 9 | 3 | 3 | 3 | fallo no terminal; tercer fallo; éxito |
| `Solicitud.respeta_limite` | 7 | 8 | 3 | 3 | 3 | rechazo por ingreso; rechazo por tope; aceptación |
| `EvaluadorRiesgo.decidir` | 10 | 12 | 4 | 4 | 4 | listas; central no disponible; puntaje bajo; aprobación |
| `Cuota.valor_pendiente` | 5 | 5 | 2 | 2 | 2 | pendiente; pagada |
| `Pago.confirmar` | 8 | 9 | 3 | 3 | 3 | confirma; estado inválido; monto insuficiente |

Los tres métodos coinciden por aristas−nodos+2, regiones y predicados+1. El
código mantiene exactamente las guardas previstas; no se añadieron validaciones
que cambien los caminos.

## 5. Cobertura de requerimientos

| Tipo | Cobertura | Evidencia |
|---|---|---|
| RF | 26/26 con casos automatizados | Matriz `tests/trazabilidad/matriz_cp.csv` y suite completa. |
| RNF | 11/11 cubiertos por diseño; 4 con verificación externa o parcial | Ver detalle abajo. |

| RNF | Estado en esta fase |
|---|---|
| RNF01 | Automatizado: `CP-CU03-027`, `CP-CU03-030`. |
| RNF02 | Simulado: puerto `Cifrador` y `CP-CU01-014`; el cifrado real requiere inspección del adaptador de producción. |
| RNF03 | Automatizado en memoria: `CP-CU03-030`. |
| RNF04 | Pendiente externo: dispositivo Android 9+ con 2 GB. |
| RNF05 | Parcial: bitácora con fecha, usuario y resultado; la retención de 5 años es política operativa. |
| RNF06 | Pendiente documental/CI: el pipeline que impide desplegar scoring sin pruebas. |
| RNF07 | Automatizado con umbral `[VALIDAR]`: `CP-CU04-040`, `CP-CU04-041`. |
| RNF08 | Automatizado: `CP-CU01-010`, `CP-CU01-014`. |
| RNF09 | Parcial: borrador y vigencia en backend; persistencia local del dispositivo fuera de alcance. |
| RNF10 | Automatizado: `CP-CU04-023`, `CP-CU04-042`, `CP-CU04-044`. |
| RNF11 | Automatizado: `CP-CU03-024`, `CP-CU04-032`. |

**Conclusión de cobertura:** el backend queda validado por pruebas. RNF02,
RNF04, RNF06 y parte de RNF09 requieren evidencia externa; RNF07 sigue marcado
`[VALIDAR]` en el consolidado y se reporta con el umbral medido.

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
