# Bitácora de trabajo con el agente — Fases 0 a 5

> Resumen retrospectivo construido a partir de `docs/01_diseno_grasp.md`,
> `docs/02_diseno_pruebas.md`, `docs/03_reporte_fase3.md`,
> `docs/04_validacion.md`, `tests/FROZEN.sha256` y los commits del repositorio.
> No sustituye una transcripción literal de la conversación; documenta las
> consignas aplicadas y los puntos en los que hubo aprobación explícita. Los
> prompts de la construcción original no están disponibles literalmente en el
> historial accesible; la sección 2 es un resumen, no una cita.

## 1. Reglas de trabajo acordadas

1. **Plan antes de Build.** En modo Plan el agente no escribe archivos: lee el
   consolidado, propone la tabla de casos y espera aprobación.
2. **Las pruebas no se tocan.** En modo Build el agente implementa solo `src/`;
   `tests/` está congelado con `tests/FROZEN.sha256`.
3. **Sin oráculo copiado.** Los resultados esperados salen del consolidado, del
   catálogo y de la guía, no de leer la implementación.
4. **Sin requisitos inventados.** Todo se traza a RF/RNF; lo ambiguo se marca
   `[VALIDAR]` y lo decidido por el equipo se marca `[DISEÑO]`.
5. **Una falla no se “arregla” relajando la aserción.** Si la prueba está mal, se
   justifica, se pide aprobación y se regenera el manifiesto.
6. **Solo biblioteca estándar** en producción; `pytest` solo en `tests/`.

## 2. Consigna base aplicada (resumen, no cita literal)

| Modo | Consigna | Resultado esperado |
|---|---|---|
| Plan | “Lee los adjuntos, extrae CU/RF/RNF, propone 4 CU y su diseño GRASP; no escribas archivos hasta que apruebe.” | Tablas, diagramas y supuestos `[VALIDAR]`/`[DISEÑO]`. |
| Plan | “Diseña los casos de prueba por nivel, con ID `CP-CUxx-nnn`, particiones, límites, V(G) y criterios de aceptación; no escribas código.” | `docs/02_diseno_pruebas.md` y `tests/` congelados. |
| Build | “Implementa `src/` para hacer pasar las 125 pruebas; no modifiques `tests/`; usa solo stdlib; comenta GRASP.” | Suite en verde y manifiesto intacto. |
| Build | “Si algo falla, diagnostica y reporta; no cambies la prueba para que pase.” | Hallazgo documentado y decisión del usuario. |
| Validación | “Ejecuta la suite, verifica el congelamiento, mide percentiles y V(G); no cambies pruebas.” | `docs/04_validacion.md`. |
| Informe | “Consolida especificación, pruebas, construcción, validación y recomendaciones en 11 secciones.” | `TRABAJO_FINAL.md`. |

## 3. Puntos de aprobación

| Hito | Qué se aprobó | Evidencia |
|---|---|---|
| Fase 0 | CU01–CU04 y cadena originación→cobro. | Los 26 RF y 11 RNF se trazaron; el trazado no prueba su cumplimiento. |
| Fase 1 | Especificación, DSS, clases, GRASP y 14 diagramas. | `docs/01_diseno_grasp.md`. |
| Fase 2 | 125 casos, matriz y criterios congelados antes del código. | Commit `03c4fd4` (solo `tests/`) y `tests/FROZEN.sha256`. |
| Fase 3 | Corrección de dos pruebas de aceptación contradictorias. | Commit `183c9ba` y `docs/03_reporte_fase3.md`. |
| Fase 4 | Validación con 125/125 y rendimiento medido. | Commit `6fb93a0` y `docs/04_validacion.md`. |

## 4. Construcción: resultado y corrección

- Primera ejecución de la Fase 3: **123/125 en verde**; fallaron
  `CP-CU04-044` y `CP-CU04-045`.
- Diagnóstico: ambas registraban dos veces el documento `1000000001` porque
  `preparar_credito` ya llama a `registrar_cliente`. Eso contradecía
  `CP-CU01-013`, que exige `DocumentoDuplicado`.
- No era un defecto de `src/`: hacer idempotente el alta habría roto
  `CP-CU01-013`.
- Corrección aprobada: eliminar la llamada redundante en las dos pruebas y
  regenerar el manifiesto; no se relajó ninguna aserción.
- Resultado final: **125/125**, `Congelamiento intacto.`

## 5. Evidencia reproducible

| Evidencia | Ruta o commit |
|---|---|
| Pruebas congeladas antes del código | `03c4fd4`, `tests/FROZEN.sha256` (27 archivos) |
| Diseño de pruebas aprobado | `docs/02_diseno_pruebas.md` |
| Implementación | `a12ac4e`, `src/` |
| Corrección de aceptación | `183c9ba`, `docs/03_reporte_fase3.md` |
| Validación | `6fb93a0`, `docs/04_validacion.md` |
| Informe final | `TRABAJO_FINAL.md` |

## 6. Balance

**Qué hizo bien el agente.** Tradujo 125 casos congelados a dominio, aplicación e
infraestructura sin dependencias externas; respetó la V(G) declarada; mantuvo el
dominio puro y los puertos/adaptadores; y dejó comentarios GRASP en el código.

**En qué se equivocó.** En la Fase 2 escribió dos pruebas de aceptación con una
preparación redundante que no consideró el contrato de `preparar_credito`; el
error solo apareció al ejecutar. También dejó un import sin uso tras la
corrección.

**Qué se corrigió.** La preparación de esas dos pruebas, con aprobación y
manifiesto regenerado. No se cambió el comportamiento de producción ni se
relajaron aserciones.

**Qué haríamos distinto.** Ejecutar un “dry run” de las pruebas de aceptación
contra dobles mínimos antes de congelar; añadir una comprobación automática de
fixtures duplicados; y separar en la revisión las pruebas que preparan datos de
las que verifican el flujo.

## 7. Cierre de la fase A — correcciones posteriores

Estas correcciones se realizaron después de la construcción y validación
originales. Las aprobaciones indicadas son aprobaciones humanas recibidas en la
conversación; esta bitácora sigue siendo un resumen, no una transcripción.

| Corrección | Instrucción y aprobación humana | Resultado |
|---|---|---|
| **01 — Preservación de estados** | El usuario pidió preservar `03c4fd4`, `a12ac4e`, `183c9ba` y `3b45f08` mediante referencias Git locales y un registro recuperable. El plan fue aprobado. | Se crearon cuatro etiquetas locales `audit/estados/...` y el registro `docs/registro_estados_historicos.md`. No se reescribieron ni publicaron commits. |
| **02 — Congelamiento** | El usuario pidió separar la comprobación vigente de la comparación histórica, detectar modificaciones/eliminaciones/agregados, reconocer `183c9ba`, evitar sobrescritura silenciosa y añadir pruebas independientes fuera de `tests/`. El plan fue aprobado. | Se actualizaron las herramientas, la documentación y `tools/tests/`. Siete verificaciones independientes pasan; el chequeo actual informa 27 coincidencias y el histórico reconoce la modificación de aceptación y la regeneración histórica del manifiesto, sin cambios nuevos. No se modificó `tests/` ni se regeneró su manifiesto. |
| **03 — Reproducción histórica** | El usuario pidió reproducir `a12ac4e` en un worktree independiente, conservar trazas y JUnit, y no alterar rama ni historial. El plan fue aprobado. Tras detectar rutas locales y valores ficticios de fixtures, el usuario autorizó por separado copiar la evidencia íntegra. | En el worktree detached, pytest obtuvo 123 aprobadas y 2 fallidas; ambas fallaron con `DocumentoDuplicado` durante la preparación. Se conservaron salidas, trazas individuales y JUnit, identificados como reproducciones posteriores, en `docs/evidencia/reproduccion_a12ac4e/`. |

La suite corregida y el estado auditado posterior reportan 125 pruebas
aprobadas; estos resultados no se atribuyen a la reproducción de `a12ac4e`.
La evidencia y el resumen están enlazados desde `docs/04_validacion.md`,
sección 8. El worktree histórico se mantiene separado y no se elimina.

## 8. Cierre de la fase B — correcciones 04–06

Estas actuaciones son posteriores a la construcción original. La aclaración
de RF09 procede de una confirmación humana del usuario, no de una aprobación
normativa del profesor. La fuente normativa original no está disponible en el
repositorio.

| Corrección | Instrucción / decisión humana | Resultado |
|---|---|---|
| **04 — Coherencia documental** | Se pidió corregir las referencias inequívocas y no inferir decisiones de negocio. | La referencia de RF16 quedó en CU02, no CU06. El usuario aclaró que RF09 se calcula sobre capital amortizado; esto no acredita aprobación del profesor. RF11, RF26 y el momento de validar el monto de pago quedaron pendientes por falta de fuente o decisión autorizada. |
| **05 — RF09** | El usuario autorizó tomar su aclaración de RF09 como oráculo: menos de 80 % del capital original amortizado bloquea CU02; 80 % o más permite. | Se añadieron siete escenarios en `tests/post_build/` y se ejecutaron antes de cambiar producción: 7 fallidas (RED). Después del desglose de capital por cuota y el cálculo de capital amortizado, las siete pasaron (GREEN); la regresión quedó en 132 aprobadas: 125 históricas corregidas más 7 post-construcción. Las pruebas históricas y `tests/FROZEN.sha256` no se modificaron. |
| **06 — Funcionalidades revisadas** | Se solicitó corregir solo comportamientos exigidos y clasificar como opcionales los no exigidos. | `monto_conciliado` no se usa, pero no se autorizó una regla para montos conciliados distintos. El plazo RF26 y el alcance de inmutabilidad RF11 siguen pendientes. El desembolso permanece como componente `[SOPORTE]`; el envío automático de recordatorios no es un requisito explícito en las fuentes disponibles. No se cambiaron esas reglas ni se ampliaron pruebas con oráculos supuestos. |

Para separar la integridad histórica de las ampliaciones post-construcción se
conservó el modo estricto y se añadió
`python tools/verificar_suite_historica.py --allow-post-build`. Este modo
verifica el estado corregido de `183c9ba`, exige su manifiesto exacto, permite
solo archivos nuevos bajo `tests/post_build/` y rechaza cambios históricos o
agregados fuera de ese directorio. La suite original de `03c4fd4` y la
corrección histórica de `183c9ba` siguen recuperables desde Git.

La matriz complementaria de las siete ejecuciones de RF09 está en
`docs/trazabilidad_ampliaciones_post_build.csv`; no se editó la matriz
congelada `tests/trazabilidad/matriz_cp.csv`.

El cierre verificó 132 pruebas de proyecto y 13 pruebas independientes de las
herramientas. Los verificadores estrictos reportan el agregado post-build y
retornan 1; `python tools/verificar_suite_historica.py --allow-post-build`
retorna 0 con los históricos intactos, el manifiesto histórico sin cambios y
solo la ampliación autorizada reportada. La comparación Git contra `3b45f08`
confirma que ningún archivo histórico de `tests/` cambió; el único agregado
bajo ese directorio está en `tests/post_build/`.

## 9. Cierre de la fase C — correcciones 07–10

Estas cuatro correcciones se realizaron después de la construcción original y
de los cierres de las fases A y B. Cada plan se presentó y recibió aprobación
humana antes de modificar los artefactos. Las ampliaciones de pruebas son
post-construcción: no se atribuyen al diseño histórico anterior a `src/`.

| Corrección | Instrucción y plan aprobado | Intervención, resultado y limitaciones |
|---|---|---|
| **07 — Particiones y valores límite** | Completar solo particiones respaldadas por reglas claras en CU01–CU04; reutilizar los límites históricos existentes y no modificar producción si una prueba revelaba un defecto. | Se añadieron 12 escenarios en `tests/post_build/test_equivalence_boundary_gaps.py`: límites de imagen 307199/307200 bytes, OTP a 179/181 s, montos negativos/cero/positivo, puntaje cero y mora a 2/4/6/8 días. Los bordes de 180 s y de la central a 10 s quedaron sin oráculo/interfaz suficiente; los límites históricos 307201 bytes y mora 3/7 se reutilizaron. Se actualizaron `docs/02_diseno_pruebas.md` y la matriz complementaria. Los casos nuevos aprobaron; la suite llegó a 144 pruebas. |
| **08 — Pruebas de sistema** | Añadir escenarios integrados representativos por CU con controladores y composición real en memoria, evitando duplicar históricos; conservar defectos descubiertos y no modificar producción sin autorización. | Se añadieron 10 escenarios en cuatro archivos `tests/post_build/test_system_cu*_post_build.py` para OTP/KYC, solicitud asistida/borradores, listas/notificación y pago multicuota/conciliación. Se actualizaron diseño y matriz complementaria. Los casos nuevos aprobaron; la regresión obtuvo 154 pruebas. No se crearon servicios externos ni infraestructura productiva. |
| **09 — Trazabilidad consolidada** | Consolidar RF/RNF y pruebas sin editar `tests/trazabilidad/matriz_cp.csv`, sin inventar asociaciones ni atribuir técnicas históricas retrospectivamente; el plan fue aprobado. | Se creó `docs/trazabilidad_consolidada.csv` con 154 escenarios: 125 históricos y 29 post-construcción. Se mantuvieron sin asociación RF/RNF directa los casos sustentados solo por CU. La asociación de CP-CU04-045 se corrigió a RF25 en la matriz consolidada, no en la histórica; RF26 quedó vinculado a CP-CU04-032/039 con cobertura parcial y días hábiles pendientes. Se documentaron evidencias RNF parciales/simuladas/externas y se enlazaron las matrices desde `README.md` y los documentos vigentes. Se validaron IDs y referencias; no se modificaron pruebas. |
| **10 — RNF y aceptación** | Precisar evidencia y limitaciones para los 11 RNF y evaluar criterios de aceptación por CU; conservar los archivos históricos de aceptación y no añadir pruebas por simetría. | Se aclaró que el reloj fijo no mide rendimiento; que las mediciones de `time.perf_counter` son locales/en memoria; que throughput horario y disponibilidad 99,5 %, cifrado real, Android, retención, CI, persistencia offline y legibilidad externa no están demostrados; y que el umbral RNF07 sigue `[VALIDAR]`. Se diferenciaron criterios documentados, contratos automatizados y sesiones/aprobaciones no acreditadas. No se añadieron pruebas, infraestructura ni cambios de producción. Se actualizaron `docs/01_diseno_grasp.md`, `docs/02_diseno_pruebas.md`, `docs/04_validacion.md`, `TRABAJO_FINAL.md` y la matriz consolidada. |

### 9.1 Conteos y verificación del cierre

La suite del proyecto queda compuesta por **125 pruebas históricas corregidas**,
**7 pruebas post-build de RF09**, **12 pruebas post-build de particiones y
límites** y **10 pruebas post-build de sistema**: **154 pruebas en total**.
La matriz consolidada contiene **154 escenarios**. El estado histórico
corregido en `3b45f08` se preserva durante las ampliaciones 07–10; esto no
significa que la suite original de `03c4fd4` permaneciera inmutable durante
toda la historia. En `183c9ba` se modificó la preparación de dos pruebas de
aceptación y se regeneró el manifiesto; sus aserciones se mantuvieron.

Comandos ejecutados para el cierre:

| Comando | Resultado |
|---|---|
| `python -m pytest -q` | 154 passed in 3.57s. |
| `python -m unittest discover -s tools/tests -v` | 13 pruebas independientes aprobadas en 1,186 s. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0; suite histórica intacta y seis archivos post-build reportados como autorizados. |
| `git diff --check` | Sin errores. |
| Comparación Git con `3b45f08` | Sin diferencias en pruebas históricas, `tests/FROZEN.sha256`, matriz histórica ni archivos históricos de aceptación. |

El verificador histórico reconoció por separado los cambios que pertenecen a
la corrección histórica `183c9ba`; no hubo modificaciones nuevas a los
históricos ni al manifiesto. La revisión de estado limitó los cambios de esta
consolidación a los artefactos documentales, matrices y pruebas nuevas
post-build de las correcciones 07–10. No se publicó ningún cambio remoto.

## 10. Corrección 11 — plan de carga y evidencia de rendimiento

El plan fue presentado y aprobado antes de intervenir. Se conservaron
intactas las cuatro pruebas históricas de rendimiento. La corrección amplió
`tools/medir_rendimiento.py`, creó tres pruebas del arnés bajo
`tests/post_build/test_performance_measurement.py` y registró siete filas
post-build en ambas matrices de trazabilidad. No se modificó producción ni se
implementó concurrencia o infraestructura externa.

El medidor ahora reporta por escenario el volumen iniciado/completado/fallido,
duración total, tasa observada, media, P95 de rango más próximo
(`ceil(0.95*n)`), máxima, concurrencia y entorno. Los errores se contabilizan y
se imprimen explícitamente. Se midió por separado la generación directa del
`GeneradorComprobanteFake`; esa evidencia no incluye envío, renderizado PDF ni
legibilidad visual. Las mediciones usan reloj de ejecución monotónico; el
`RelojFijo` solo gobierna tiempo de dominio.

En la única ejecución registrada, los cuatro lotes secuenciales completaron
500 evaluaciones, 200 consultas, 200 registros de pago y 200 generaciones
directas, sin fallos. Sus duraciones totales fueron 0,0260 s, 0,4330 s,
0,0032 s y 0,0011 s, respectivamente; el detalle y las latencias están en
`docs/04_validacion.md`. Son observaciones de una ejecución en memoria sobre un
entorno compartido, no garantías de producción. El lote acelerado no demuestra
500 evaluaciones por hora. El escenario sostenido de una hora (500 llegadas
uniformes, una cada 7,2 s) quedó especificado, pero no se ejecutó; tampoco se
midió disponibilidad del 99,5 %. El umbral RNF07 de 3 s permanece pendiente de
aprobación.

La suite automatizada aumenta de 154 a 157 pruebas: 125 históricas y 32
post-build. La matriz consolidada aumenta de 154 a 161 escenarios, incluyendo
cuatro ejecuciones de medición referenciadas al script. Las clasificaciones y
mediciones de esta corrección son post-construcción y no se atribuyen al diseño
de pruebas previo a la implementación original.

Verificación de la corrección:

| Comando / comprobación | Resultado |
|---|---|
| `python -m pytest -q` | 157 passed in 1.86s. |
| `python -m unittest discover -s tools/tests -v` | 13 pruebas aprobadas. |
| `python tools/verificar_suite_historica.py --allow-post-build` | Código 0; siete archivos post-build autorizados y suite histórica intacta. |
| `git diff --check` | Sin errores. |
| Comparación contra `3b45f08` | Sin diferencias en pruebas históricas, manifiesto ni matriz histórica. |
| Matrices | 161 escenarios consolidados y 36 complementarios; identificadores únicos y referencias verificadas. |

## 13. Corrección 13 — procedencia y consolidación de evidencia

Este registro separa evidencia versionada, mensajes literales accesibles y
reconstrucciones retrospectivas. El historial local de esta conversación
conserva los mensajes de instrucciones de las correcciones posteriores (sesión
`53d3cbe8-5461-4638-a671-d7123b87e853`, turnos 6–25). No se exportaron al
repositorio las transcripciones completas ni los intercambios originales de
diseño y construcción; por ello, las síntesis de las secciones 2–6 no son citas.

### 13.1 Etapas e intervenciones

| Intervención | Objetivo, prompt y restricciones | Plan y aprobación | Cambios, resultados, fallos y commit | Límite |
|---|---|---|---|---|
| Diseño y construcción original | Diseñar CU01–CU04, preparar pruebas antes de implementar y construir contra esa suite. El prompt original no está disponible literalmente; las consignas de la sección 2 son un resumen. | No se conservó una transcripción de los planes ni de sus aprobaciones. | `03c4fd4` congeló las pruebas; `a12ac4e` contiene la primera implementación. `docs/03_reporte_fase3.md` registra 125/125 después de la corrección histórica. | No se encontró log original de terminal/JUnit para la primera ejecución. |
| Corrección histórica de aceptación | Corregir la preparación redundante de CP-CU04-044/045 sin relajar aserciones ni hacer idempotente el registro de documento. Instrucción resumida en `docs/03_reporte_fase3.md` y esta bitácora. | La aprobación de la excepción se afirma en los reportes; no se dispone de una transcripción literal independiente. | `183c9ba` retiró la llamada redundante en dos pruebas, quitó un import y regeneró el manifiesto; resultado posterior documentado: 125/125. | Dos archivos de pruebas cambiaron y el manifiesto se regeneró. Fue una excepción efectiva al congelamiento original, aunque las aserciones no cambiaran. |
| Fase A — correcciones 01–03 | Preservar estados Git, distinguir integridad vigente e histórica y reproducir `a12ac4e` sin alterar `main`. Instrucciones accesibles en turnos 6–8; cierre en turno 9. | El cierre confirma la realización. Los planes/aprobaciones individuales se resumen en la sección 7; no se reproducen como citas literales. | Referencias y registro histórico, verificadores y reproducción en [`evidencia/reproduccion_a12ac4e/`](evidencia/reproduccion_a12ac4e/). Commits asociados: `96d7716`, `ba73fa5`. | La reproducción es posterior, no ejecución original; ambas pruebas de aceptación se detuvieron antes de sus aserciones. |
| Fase B — correcciones 04–06 | Corregir referencias inequívocas y no inferir reglas de negocio. Instrucciones accesibles en turnos 10–12; el mensaje de RF09 incluye “Aprueba todo sin preguntar”. | La aclaración de RF09 se tomó como decisión humana para el oráculo, no como aprobación normativa del profesor. El resto se resume en la sección 8. | Siete escenarios RF09 RED antes del cambio y GREEN después; cambio de producción y pruebas post-build en `7e15ffb`; separación de verificación histórica en `ba73fa5`. | Los resultados RED/GREEN están en `docs/04_validacion.md`; no se encontraron logs originales de esa secuencia. RF11, RF26, `monto_conciliado` y montos ambiguos siguen pendientes. |
| Fase C — correcciones 07–10 | Completar particiones/límites, sistema y trazabilidad; aclarar RNF/aceptación sin tocar la suite histórica ni inventar oráculos. Instrucciones accesibles en turnos 13 y 16–19. | El cierre del turno 20 confirma revisión y aprobación técnica de las cuatro correcciones; no es aprobación normativa. | 12 pruebas de límites, 10 de sistema y matriz inicial de 154 escenarios; commit `c6e7b90`. Detalle en la sección 9. | Ampliaciones post-construcción, no parte del diseño anterior a la implementación. |
| Intervención posterior a C — corrección 11 | Medir lotes, registrar errores/percentiles y definir carga sostenida sin presentarla como resultado de producción. Prompt accesible en turno 21. | La aprobación del plan consta como resumen retrospectivo en la sección 10; no se halló una transcripción literal independiente. | Script, tres pruebas del arnés y cuatro escenarios de medición; commit `bb1691f`. | Mediciones locales, secuenciales y en memoria; plan de 3600 s no ejecutado. Los documentos previos no formalizan la denominación “Fase D”. |
| Corrección 12 | Recalcular cinco CFG desde el código, contar ciclos, mapear caminos factibles y corregir documentos sin alterar pruebas históricas. Prompt/plan accesibles en turno 22 y respuesta asociada. | Aprobación literal conjunta de correcciones 12–14, reproducida abajo. | Cinco grafos y renderizados, V(G) de Pago corregida a 4 y numeración documental de CU01 normalizada; no se añadieron pruebas. 157 passed en 2.52 s; verificador histórico código 0; commit `adb8d56`. | Cero iteraciones de Pago es estructural, pero viola la invariante en un objeto construido normalmente; no se fuerza por mutación. |
| Corrección 13 | Consolidar evidencia del agente sin reconstruir conversaciones, diferenciando construcción, excepción histórica y ampliaciones. Prompt/plan accesibles en turno 24 y respuesta asociada. | Aprobación literal conjunta de correcciones 12–14. | Esta sección registra procedencia, aprobaciones, limitaciones y referencias sin duplicar la evidencia completa. | Los prompts originales de diseño/construcción no están disponibles literalmente; se mantienen como resúmenes retrospectivos. |

### 13.2 Aprobación humana conjunta de las correcciones 12–14

La instrucción de autorización del usuario, recibida el 4 de diciembre de
2026, dice literalmente:

> “Apruebo expresamente los planes presentados para las correcciones 12, 13 y
> 14. Autorizo su ejecución consecutiva, en ese orden, sin solicitar una nueva
> aprobación entre correcciones, siempre que se respete el alcance de los
> planes aprobados.”

La misma aprobación prohíbe modificar pruebas históricas, auxiliares,
manifiesto y matriz histórica; implementar reglas pendientes; inventar
evidencia; o ampliar el alcance. Autoriza los commits de cada corrección y,
solo tras completar satisfactoriamente las tres, un push normal a `main` y la
publicación individual de las etiquetas históricas después de verificar sus
destinos.

### 13.3 CP-CU04-044/045: ejecución original frente a reproducción

La evidencia disponible de la primera ejecución de Fase 3 es el reporte
textual: 123/125 aprobadas y dos fallidas. No se conservó su traza original.
Los archivos de [`evidencia/reproduccion_a12ac4e/`](evidencia/reproduccion_a12ac4e/)
son reproducciones posteriores independientes:

| Caso | Esperado tras preparar datos | Fallo observado y punto de interrupción | Causa raíz y corrección | Resultado posterior / impacto |
|---|---|---|---|---|
| CP-CU04-044 | Pago `EN_CONCILIACION`, comprobante emitido y recordatorios bloqueados. | `DocumentoDuplicado` durante preparación; secuencia reproducida: prueba `:45` → `tests/support.py:236` → helper `:115` → `src/application/servicio_registro.py:90`. Las aserciones no se ejecutaron. | Preparación duplicada en la prueba, no defecto del pago. Producción debe rechazar duplicados según CP-CU01-013. `183c9ba` retiró la llamada redundante. | `docs/03_reporte_fase3.md` registra 125/125 después. La reproducción de `a12ac4e` volvió a fallar antes de las aserciones. |
| CP-CU04-045 | Pago rechazado persistido, con código de soporte y cuota atrasada. | `DocumentoDuplicado` durante preparación; secuencia reproducida: prueba `:68` → `tests/support.py:236` → helper `:115` → `src/application/servicio_registro.py:90`. No se creó ni rechazó pago y las aserciones no se ejecutaron. | Mismo error de fixture atribuible al diseño de preparación del agente; no se cambió la regla de unicidad en producción. `183c9ba` retiró la llamada redundante. | Mismo resultado posterior documentado. Dos archivos de aceptación y el manifiesto cambiaron; las aserciones permanecieron iguales. |

Las trazas completas, tiempos individuales y explicación están en
[`reporte_reproduccion.txt`](evidencia/reproduccion_a12ac4e/reporte_reproduccion.txt),
los XML y las salidas CP-CU04-044/045 de esa carpeta. La modificación fue una
excepción autorizada al congelamiento original; no se afirma que las pruebas
originales permanecieran intactas durante toda la historia.

### 13.4 Estados documentales y límites

- `docs/03_reporte_fase3.md` describe la construcción y la corrección histórica,
  no la cantidad actual. Su V(G)=3 previsto para `Pago.confirmar` se conserva
  como registro de etapa; la corrección 12 documenta V(G)=4 vigente.
- `docs/04_validacion.md` conserva la validación original y añade resultados
  identificados de ampliaciones posteriores; no todos corresponden a una misma
  ejecución o fecha.
- `TRABAJO_FINAL.md` es el informe consolidado vigente; sus cifras no se
  retroproyectan al diseño o construcción original.
- El RED/GREEN de RF09 está descrito en `docs/04_validacion.md` y la sección 8;
  no se encontraron logs de terminal/JUnit de esa secuencia.
- No se implementaron reglas para RF11, días hábiles de RF26,
  `monto_conciliado` ni validaciones de monto sin respaldo confirmado. La
  aprobación de esta conversación autoriza documentación y validación, no
  decisiones de negocio pendientes.
