# Bitácora de trabajo con el agente — Fases 0 a 5

> Resumen reconstruido a partir de `docs/01_diseno_grasp.md`,
> `docs/02_diseno_pruebas.md`, `docs/03_reporte_fase3.md`,
> `docs/04_validacion.md`, `tests/FROZEN.sha256` y los commits del repositorio.
> No sustituye una transcripción literal de la conversación; documenta las
> consignas aplicadas y los puntos en los que hubo aprobación explícita.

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
| Fase 0 | CU01–CU04 y cadena originación→cobro. | Cobertura 26/26 RF y 11/11 RNF. |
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
