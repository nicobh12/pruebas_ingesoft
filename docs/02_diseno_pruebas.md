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
- criterios de aceptación documentados antes de construir; no se encontró
  evidencia independiente de aprobación o acuerdo formal.

Quedan fuera de pytest: RNF02 (AES-256/TLS real), RNF04 (dispositivo Android
9+), RNF06 (gobierno de CI) y la parte de RNF09 dependiente de almacenamiento
local del dispositivo. Se documentan como verificación externa o parcial.
La existencia de criterios en el archivo histórico de aceptación no demuestra
que se hayan realizado sesiones con usuarios ni que exista un acta de aprobación.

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

La matriz histórica completa, generada desde los docstrings, está en
[`tests/trazabilidad/matriz_cp.csv`](../tests/trazabilidad/matriz_cp.csv). Cada
fila contiene ID, CU, nivel, archivo, prueba, RF/RNF, técnica, camino V(G),
criterio y estado de congelamiento. La matriz complementaria de ampliaciones
está en
[`trazabilidad_ampliaciones_post_build.csv`](trazabilidad_ampliaciones_post_build.csv).
La vista consolidada y revisada está en
[`trazabilidad_consolidada.csv`](trazabilidad_consolidada.csv); mantiene intacta
la matriz histórica y distingue el origen y alcance de cada evidencia.

### Cobertura histórica de sistema

La suite histórica conserva 12 pruebas de sistema (incluidas en las 125
pruebas originales). Los comportamientos de componente no se cuentan como
cobertura histórica de sistema.

| CU | Escenario principal histórico | Alternativas históricas de sistema |
|---|---|---|
| CU01 | CP-CU01-015: alta validada por controlador. | No hay alternativa histórica en `tests/system/`. |
| CU02 | CP-CU02-033: simulación y solicitud `ENVIADA`. | CP-CU02-034: bloqueo por crédito activo. |
| CU03 | CP-CU03-028: aprobación y notificación. | CP-CU03-029: timeout y revisión manual. |
| CU04 | CP-CU04-033: registro de pago por controlador. | CP-CU04-034 a 039: sin crédito, varios créditos, registro multicuota, confirmación de una cuota, reversión y escalación. |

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
| Tiempo | Decisión y notificación reciben marcas iguales del reloj fijo; no es una medición de duración. | CP-CU03-027 |
| Carga | 500 evaluaciones secuenciales en una ejecución; p95 local <30 s. | CP-CU03-030 |

`CP-CU03-030` mide tiempo de ejecución con `time.perf_counter` en memoria.
No demuestra throughput sostenido de 500 evaluaciones/hora ni disponibilidad
del 99,5 %; ver el alcance RNF en [`04_validacion.md`](04_validacion.md).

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

### Ampliaciones post-construcción — corrección 07

Estos escenarios complementan la suite histórica de 125 pruebas; se diseñan
después de la implementación y viven en
`tests/post_build/test_equivalence_boundary_gaps.py`. Sus resultados no se
atribuyen a la prueba antes de construir. La matriz complementaria registra
los oráculos definidos antes de la ejecución en
`docs/trazabilidad_ampliaciones_post_build.csv`.

| ID post-build | Requisito / regla | Técnica e entrada | Resultado esperado |
|---|---|---|---|
| CP-POST-008/009 | RNF08, compresión ≤300 KB | Valores límite con 1024 bytes por KB: 307199 y 307200 bytes comprimidos. | El registro termina en `VALIDADA` y KYC recibe las imágenes. El caso superior de 307201 bytes se reutiliza de CP-CU01-010. |
| CP-POST-010/011 | CU01, OTP de registro de 3 minutos | Límite temporal con reloj inyectado: 179 y 181 segundos. | A 179 s el OTP es válido; a 181 s está expirado. |
| CP-POST-012/013 | CU02, regla de dominio `monto > 0` | Partición inválida: `-0.01` y `0`. | `DatosInvalidos`; no se crea solicitud. |
| CP-POST-014 | CU02, regla de dominio `monto > 0` | Valor positivo de un centavo (`0.01`), unidad monetaria usada en otros límites documentados. No implica una regla de monto mínimo distinta de `> 0`. | La solicitud se construye y el monto respeta el cupo. |
| CP-POST-015 | RF02 | Valor límite inferior válido del puntaje: `0`, con umbral de fixture explícito `600`. | La evaluación se persiste con puntaje 0 y decisión `RECHAZADA`. |
| CP-POST-016–019 | RF06 | Particiones a 2, 4, 6 y 8 días de mora; los límites 3 y 7 se reutilizan de CP-CU04-026/027. | 2 días: sin aviso; 4/6: `RECORDATORIO`; 8: `COBRANZA`. |

**Límites no probados por falta de un oráculo/interfaz suficiente:**

- La documentación dice que el OTP expira en 3 minutos, pero no define si el
  instante exacto de 180 segundos pertenece a la ventana válida. CP-CU01-009
  comprueba expiración a los 4 minutos; no se añade una aserción para 180 s.
- La central documenta respuesta en ≤10 s y timeout sobre ese plazo, pero el
  puerto solo devuelve un reporte o lanza `TimeoutConsulta`; no expone duración
  ni recibe reloj. CP-CU03-020 prueba la ruta simulada de excepción, no el
  tiempo real. No se añaden casos 9/10/11 s ni esperas artificiales.

La regla `monto > 0` se toma de la validación del dominio para CU02; los
documentos no la identifican como un RF independiente. Estas pruebas no
establecen una cantidad mínima comercial: `0.01` es un valor positivo de
referencia.

## 5. Análisis de caminos y V(G)

La suite histórica se diseñó con los caminos esperados de los requisitos, no
con el código. Los valores siguientes son una verificación retrospectiva
post-construcción sobre el código vigente. El análisis es intraprocedimental:
cada `if`/`elif` y la condición de continuación de cada ciclo cuentan como
decisión; las llamadas a otros métodos se representan como acciones, sin
expandir su implementación. En particular, el `for` de `Pago.confirmar` sí se
incluye; el generador interno de `Pago.total_cuotas` no forma parte de este
método.

Los cinco grafos tienen una entrada, una salida y un componente conexo
(`P = 1`). Se contrasta `V(G) = E − N + 2P` con decisiones + 1. Los grafos
editables y sus renderizados están en [`docs/diagramas/`](diagramas/).

| Operación | N | E | P | E−N+2P | Decisiones | Decisiones+1 | Caminos base |
|---|---:|---:|---:|---:|---:|---:|---|
| `Cliente.registrar_intento_kyc` | 8 | 9 | 1 | 3 | 2 | 3 | Éxito; fallo no terminal; tercer fallo |
| `Solicitud.respeta_limite` | 7 | 8 | 1 | 3 | 2 | 3 | Rechazo por ingreso; rechazo por tope; aceptación |
| `EvaluadorRiesgo.decidir` | 10 | 12 | 1 | 4 | 3 | 4 | Listas; central no disponible; puntaje bajo; aprobación |
| `Cuota.valor_pendiente` | 5 | 5 | 1 | 2 | 1 | 2 | Cuota pagada; cuota pendiente |
| `Pago.confirmar` | 9 | 11 | 1 | 4 | 3 | 4 | Estado inválido; fondos insuficientes; cero iteraciones; una o más iteraciones |

### Grafos de flujo de control

#### CU01 — `Cliente.registrar_intento_kyc`

```mermaid
flowchart TD
    I([Inicio]) --> A[Incrementar intentos]
    A --> B{exitoso?}
    B -- Si --> C[Estado VALIDADA]
    B -- No --> D{intentos >= 3?}
    D -- Si --> E[Estado EN_REVISION_MANUAL]
    D -- No --> F[Estado PENDIENTE]
    C --> Z([Fin])
    E --> Z
    F --> Z
```

#### CU02 — `Solicitud.respeta_limite`

```mermaid
flowchart TD
    I([Inicio]) --> A{monto > limite por ingreso?}
    A -- Si --> B[Retornar False]
    A -- No --> C{monto > tope absoluto?}
    C -- Si --> D[Retornar False]
    C -- No --> E[Retornar True]
    B --> Z([Fin])
    D --> Z
    E --> Z
```

#### CU03 — `EvaluadorRiesgo.decidir`

```mermaid
flowchart TD
    I([Inicio]) --> A{Coincidencia en listas?}
    A -- Si --> B[Rechazar por listas]
    A -- No --> C{Central disponible?}
    C -- No --> D[Revision manual]
    C -- Si --> E[Calcular puntaje]
    E --> F{Puntaje < minimo?}
    F -- Si --> G[Rechazar por puntaje]
    F -- No --> H[Aprobar]
    B --> Z([Fin])
    D --> Z
    G --> Z
    H --> Z
```

#### CU04 — `Cuota.valor_pendiente`

```mermaid
flowchart TD
    I([Inicio]) --> A{estado == PAGADA?}
    A -- Si --> B[Retornar 0]
    A -- No --> C[Retornar valor]
    B --> Z([Fin])
    C --> Z
```

#### CU04 — `Pago.confirmar`

```mermaid
flowchart TD
    I([Inicio]) --> A{estado != EN_CONCILIACION?}
    A -- Si --> B[Lanzar PagoNoEnConciliacion]
    A -- No --> C{monto < total cuotas?}
    C -- Si --> D[Lanzar FondosInsuficientes]
    C -- No --> E[Estado CONFIRMADO]
    E --> F{Hay otra cuota?}
    F -- Si --> G[Marcar cuota PAGADA]
    G --> F
    F -- No --> Z([Fin])
    B --> Z
    D --> Z
```

| Operación | Fuente editable | Renderizado |
|---|---|---|
| CU01 `Cliente.registrar_intento_kyc` | [15-cfg-cu01-registrar-intento-kyc.mmd](diagramas/15-cfg-cu01-registrar-intento-kyc.mmd) | [15-cfg-cu01-registrar-intento-kyc.svg](diagramas/15-cfg-cu01-registrar-intento-kyc.svg) |
| CU02 `Solicitud.respeta_limite` | [16-cfg-cu02-respeta-limite.mmd](diagramas/16-cfg-cu02-respeta-limite.mmd) | [16-cfg-cu02-respeta-limite.svg](diagramas/16-cfg-cu02-respeta-limite.svg) |
| CU03 `EvaluadorRiesgo.decidir` | [17-cfg-cu03-evaluador-decidir.mmd](diagramas/17-cfg-cu03-evaluador-decidir.mmd) | [17-cfg-cu03-evaluador-decidir.svg](diagramas/17-cfg-cu03-evaluador-decidir.svg) |
| CU04 `Cuota.valor_pendiente` | [18-cfg-cu04-valor-pendiente.mmd](diagramas/18-cfg-cu04-valor-pendiente.mmd) | [18-cfg-cu04-valor-pendiente.svg](diagramas/18-cfg-cu04-valor-pendiente.svg) |
| CU04 `Pago.confirmar` | [19-cfg-cu04-pago-confirmar.mmd](diagramas/19-cfg-cu04-pago-confirmar.mmd) | [19-cfg-cu04-pago-confirmar.svg](diagramas/19-cfg-cu04-pago-confirmar.svg) |

### Caminos independientes, factibilidad y pruebas

| Operación | Camino base | Prueba(s) que recorre(n) | Factibilidad / alcance |
|---|---|---|---|
| Cliente | P1: éxito → `VALIDADA` | CP-CU01-005 | Factible. |
| Cliente | P2: fallo y contador < 3 → `PENDIENTE` | CP-CU01-002, CP-CU01-003 | Factible. Ambas pruebas recorren el mismo camino estructural con valores distintos del contador. |
| Cliente | P3: fallo y contador ≥ 3 → `EN_REVISION_MANUAL` | CP-CU01-004 | Factible. |
| Solicitud | P1: excede límite por ingreso | CP-CU02-003 | Factible. |
| Solicitud | P2: no excede límite por ingreso, excede tope absoluto | CP-CU02-005 | Factible. |
| Solicitud | P3: no excede ninguno de los límites | CP-CU02-006; los límites inclusivos también aparecen en CP-CU02-002/004 | Factible. |
| Evaluador | P1: coincidencia en listas → rechazo | CP-CU03-008 | Factible; termina antes de consultar central o calcular puntaje. |
| Evaluador | P2: sin coincidencia, central no disponible → revisión manual | CP-CU03-009 | Factible. |
| Evaluador | P3: central disponible, puntaje bajo → rechazo | CP-CU03-010 | Factible. |
| Evaluador | P4: central disponible, puntaje suficiente → aprobación | CP-CU03-011 | Factible. |
| Cuota | P1: estado `PAGADA` → valor cero | CP-CU04-002 | Factible. |
| Cuota | P2: estado distinto de `PAGADA` → valor de cuota | CP-CU04-001 | Factible. |
| Pago | P1: estado inválido | CP-CU04-014 | Factible. |
| Pago | P2: estado válido, fondos insuficientes | CP-CU04-015 | Factible. |
| Pago | P3: válido, fondos suficientes, ciclo con cero iteraciones | Ninguna | Ruta estructural del CFG, pero no es un estado de dominio válido: `Pago.__post_init__` exige al menos una cuota. `cuotas` es mutable, de modo que el objeto podría vaciarse después; no se usa esa mutación inválida para forzar cobertura. |
| Pago | P4: válido, fondos suficientes, ciclo con una o más iteraciones | CP-CU04-013 (una cuota); CP-POST-029 (dos cuotas, integración de sistema) | Factible. CP-POST-029 verifica efectos multicuota; repetir el ciclo no añade por sí solo un camino independiente. |

En CU01 se normaliza aquí la numeración documental sin editar pruebas
históricas: la base asigna P1 al éxito (CP-CU01-005), P2 al fallo no terminal
(CP-CU01-002/003) y P3 al tercer fallo (CP-CU01-004). Los docstrings históricos
de CP-CU01-002 y CP-CU01-003 llaman a esos dos valores “camino 1” y “camino 2”,
aunque siguen la misma rama del grafo. Esa numeración histórica no se interpreta
como dos caminos independientes.

La ruta P3 de `Pago.confirmar` y la ruta P4 son estructuralmente distintas por
la salida o entrada al ciclo. La invariante de al menos una cuota excluye P3
para una instancia válida construida normalmente. No se debilita la invariante
ni se agrega una prueba artificial; los dos caminos de error y el camino
factible con iteración están cubiertos.

### Pruebas de sistema post-construcción — corrección 08

Los siguientes casos amplían el nivel de sistema después de la construcción.
Ejercitan los controladores y la composición real `crear_sistema` con
repositorios y adaptadores de prueba en memoria. No alteran ni sustituyen las
12 pruebas históricas de sistema ni las 125 pruebas históricas.

| ID | CU / requisito | Escenario integrado | Efectos observables esperados |
|---|---|---|---|
| CP-POST-020/021 | CU01, extensión OTP | OTP incorrecto y OTP expirado por separado. | No se persiste cliente ni se llama a KYC. |
| CP-POST-022 | CU01 / RF01 | Tres respuestas negativas KYC por el controlador. | Cliente persistido `EN_REVISION_MANUAL`, 3 intentos y 3 eventos de fallo; sin evento de validación. |
| CP-POST-023/024 | CU02 / RF16 | Solicitud asistida sin OTP y con OTP inválido. | `OtpInvalido`; no hay solicitud persistida ni evento `SolicitudEnviada`. |
| CP-POST-025/026 | CU02 / RF15 | Recuperación a 71 h y expiración observada a 73 h. | Se recupera el mismo borrador antes del límite; después no es recuperable. No se afirma que la expiración lo elimine del repositorio. |
| CP-POST-027 | CU03 / RF04/RF11 | Coincidencia en SARLAFT durante la evaluación. | Rechazo persistido, auditoría con coincidencia, aviso genérico sin detalle y sin consultar central. |
| CP-POST-028 | CU03 / RF03 | Falla simulada del canal principal de notificación. | Decisión persistida; se observan intentos `PRINCIPAL` y `ALTERNO`, con resultado notificado. |
| CP-POST-029 | CU04 / RF18/RF19/RF21 | Registro y conciliación exitosa de un pago que cubre dos cuotas. | Pago persistido; cuotas elegidas pasan de `EN_VERIFICACION` a `PAGADA`; la tercera queda intacta; saldo baja y se observan aviso y evento de conciliación. |

El CP-POST-029 envía a conciliación el mismo monto registrado y prueba solo
los efectos de éxito descritos; no añade oráculos para `monto_conciliado` ni
para RF26. La suite histórica, las siete ampliaciones RF09 y las ampliaciones
post-build de las correcciones 07 y 08 se mantienen diferenciadas.

### Ampliación post-construcción — corrección 11: plan de carga

Las mediciones nuevas se ejecutan con `tools/medir_rendimiento.py`; no alteran
las cuatro pruebas históricas `CP-CU03-030` y `CP-CU04-040` a `042`. Cada lote
acelerado termina al completar su volumen, sin duración fija ni pausas
programadas. Se mide y reporta la duración real. Las latencias incluyen cada
intento; se reportan operaciones iniciadas, completadas y fallidas, tiempo total,
tasa de completadas por segundo, media, P95 de rango más próximo y máximo.

| Operación / requisito | Volumen y duración prevista | Frecuencia y concurrencia | Umbral y percentil | Éxito y errores | Entorno y limitaciones |
|---|---|---|---|---|---|
| Evaluar solicitud y notificar (RNF01/RNF03; CP-POST-PERF-004) | 500 evaluaciones; hasta completar el lote y registrar duración real. | Secuencial, sin espera; siguiente al terminar la anterior; concurrencia 1. | P95 de latencia por evaluación completa <30 s. | 500 iniciadas y completadas; 0 fallidas; decisión terminal y notificación simulada por operación. | Reloj monotónico `time.perf_counter`; dominio con reloj fijo; adaptadores/repositorios en memoria, sin red ni BD. Lote acelerado: no demuestra 500/h sostenidas ni disponibilidad. |
| Consultar créditos (RNF07; CP-POST-PERF-005) | 200 consultas; hasta completar el lote y registrar duración real. | Secuencial, sin espera; concurrencia 1. | P95 <3 s, umbral `[VALIDAR]`, no aprobado normativamente. | 200 iniciadas y completadas; 0 fallidas; cada respuesta contiene créditos. | En memoria, sin red ni BD; no extrapolar a producción. |
| Registrar pagos (RNF07; CP-POST-PERF-006) | 200 registros; hasta completar el lote y registrar duración real. | Secuencial, sin espera; concurrencia 1. | P95 <3 s, umbral `[VALIDAR]`, no aprobado normativamente. | 200 iniciados y completados; 0 fallidos; identificador de pago válido y comprobante simulado por registro. | Incluye el flujo del servicio y sus adaptadores en memoria; no simula pasarela ni persistencia real. |
| Generar comprobante (RNF10; CP-POST-PERF-007) | 200 llamadas directas al generador; hasta completar el lote y registrar duración real. | Secuencial, sin espera; concurrencia 1. | P95 de generación <30 s. | 200 iniciadas y completadas; 0 fallidas; cada salida referencia el pago y tiene contenido no vacío. | Mide el `GeneradorComprobanteFake` directamente; no incluye envío ni acredita renderizado PDF, legibilidad visual o entrega externa. |

El arnés no implementa concurrencia: los repositorios y adaptadores son en
memoria, no representan contención de la infraestructura real y el requisito
solicitado no fija concurrencia para estos lotes. La concurrencia declarada es
1; no se atribuye al lote un perfil simultáneo. No hay calentamiento previo.
Tasa observada = completadas / tiempo total. La media, P95 y máxima incluyen
los intentos fallidos si los hubiera. Un fallo se cuenta y se imprime con su
operación y excepción; no se descarta ni se presenta como éxito.

#### Escenario reproducible sostenido para RNF03 (plan, no ejecutado)

Se planifica una ventana de 3600 s con 500 evaluaciones y notificación, una
cada 7,2 s (llegadas uniformes; 500 inicios programados en el intervalo),
concurrencia 1 y reloj monotónico. El escenario debe registrar por operación el
instante programado y real, la latencia, y cualquier retraso de llegada. Criterio
de evaluación: 500 iniciadas y completadas dentro de la ventana, 0 fallidas o
perdidas, P95 <30 s y ninguna operación pendiente al cierre. El volumen objetivo
es 500 en una hora; la tasa observada se calcula con operaciones completadas y
duración real. Al ejecutar, se debe declarar el entorno objetivo/preproducción,
la configuración y sus dependencias; ese entorno no está acreditado en el
repositorio. Una ejecución solo en memoria sería evidencia del arnés, no de la
capacidad de producción. Esta es una especificación reproducible del plan, no
una medición ejecutada ni una demostración de disponibilidad ≥99,5 %. No se
exige ejecutar la hora en esta corrección.

El P95 post-build usa rango más próximo: se ordenan las n latencias y se toma la
posición basada en uno `ceil(0.95*n)`. La prueba `CP-POST-PERF-001` discrimina
el redondeo hacia arriba para n=30: `ceil(28,5)=29`, mientras que el `round`
histórico con empate al par produciría posición 28. Las cuatro pruebas históricas permanecen
intactas; con sus volúmenes de 200 y 500, sus índices históricos por `round`
coinciden con el rango más próximo, aunque no se les atribuye retrospectivamente
el nuevo helper.

La corrección 11 agrega tres pruebas automatizadas post-build del arnés y cuatro
escenarios ejecutables de medición. La recolección vigente contiene 157 pruebas
pytest: 125 históricos y 32 post-build. De los 32, 29 comprueban
comportamiento FinTech (7 RF09, 12 particiones/límites y 10 sistema) y 3
prueban el arnés de medición; esos tres no se presentan como pruebas
funcionales del sistema. Las 13 pruebas de `tools/tests/` son otra suite
independiente y tampoco se cuentan en pytest funcional.

| Grupo ejecutado | Unidad | Componente | Sistema | Rendimiento | Aceptación | Total |
|---|---:|---:|---:|---:|---:|---:|
| Históricas corregidas | 62 | 43 | 12 | 4 | 4 | 125 |
| Post-build de comportamiento FinTech | 7 | 8 | 14 | 0 | 0 | 29 |
| Post-build del arnés de medición | 3 | 0 | 0 | 0 | 0 | 3 |
| **Pruebas pytest actuales** | **72** | **51** | **26** | **4** | **4** | **157** |

La matriz consolidada contiene 161 filas de escenarios: las 157 pruebas
recolectadas más cuatro escenarios de medición del script, que no son nodos
pytest. La matriz complementaria contiene 36 filas post-build (32 pruebas y
cuatro ejecuciones/escenarios de medición).

**Ejecución de la corrección 08:** los 10 escenarios nuevos aprobaron; la
regresión completa obtuvo 154 pruebas aprobadas. El verificador
`python tools/verificar_suite_historica.py --allow-post-build` confirmó intacta
la suite histórica y reconoció las seis ampliaciones existentes bajo
`tests/post_build/`.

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

## 10. Trazabilidad de requerimientos

La tabla relaciona requisitos y casos; no afirma que todos los requisitos estén
validados ni que las verificaciones externas se hayan ejecutado.

| RF/RNF | Casos o evidencia asociada |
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
| RF26 | CP-CU04-032, 039 |
| RNF01 | CP-CU03-027, 030; CP-POST-PERF-004 (medición local con notificación simulada) |
| RNF02 | CP-CU01-014 (cifrador simulado); inspección de cifrado real pendiente |
| RNF03 | CP-CU03-030; CP-POST-PERF-004 (lotes acelerados; no miden hora sostenida/99,5 %) |
| RNF04 | Prueba manual Android 9+/2 GB prevista; no ejecutada |
| RNF05 | CP-CU03-024 (atributos e inmutabilidad del evento; retención no probada) |
| RNF06 | Barrera de CI requerida; no se encontró workflow ni ejecución |
| RNF07 | CP-CU04-040, 041; CP-POST-PERF-005/006 (umbral de 3 s `[VALIDAR]`) |
| RNF08 | CP-CU01-010, 014; CP-POST-008/009 (límites con compresor simulado) |
| RNF09 | CP-CU02-028/029; CP-POST-025/026 (borrador backend, no offline 24 h) |
| RNF10 | CP-CU04-023, 042, 044; CP-POST-PERF-007 (generación directa simulada; envío y legibilidad externa no probados) |
| RNF11 | CP-CU03-024; CP-CU04-032 (evento en memoria; durabilidad no probada) |

Este resumen conserva la trazabilidad histórica; la matriz consolidada
corrige la asociación de CP-CU04-045 a RF25 únicamente y añade las ampliaciones
post-construcción. RF26 solo se relaciona con CP-CU04-032 y CP-CU04-039, que
prueban el avance de un día calendario, no la interpretación de día hábil o
festivos.

Esta tabla expresa relaciones de trazabilidad, no cobertura validada. Para los
RNF, la matriz consolidada distingue mediciones locales, dobles simulados,
comprobación parcial y evidencia externa pendiente. En particular, CP-CU03-027
usa un reloj fijo; CP-CU03-030 mide duraciones de evaluaciones en memoria, pero
no acredita 500 solicitudes por hora ni disponibilidad del 99,5 %. CP-CU02-028/029
y CP-POST-025/026 verifican borradores del backend, no persistencia offline por
24 horas.

## 11. Riesgos y limitaciones

| Riesgo | Mitigación |
|---|---|
| Las pruebas congeladas fijan APIs que pueden necesitar ajustes menores. | El contrato se documenta aquí; cualquier ajuste se marca `[VALIDAR]` y no se hace pasar la prueba cambiándola. |
| RNF02/RNF04/RNF06 no son demostrables solo con pytest. | Inspección, sesión en dispositivo y verificación de CI en Fase 4. |
| El umbral de 3 s de RNF07 está pendiente de aprobación; RNF09 exige persistencia offline por 24 h. | RNF07 se midió en memoria; las pruebas relacionadas con RNF09 solo cubren vigencia y recuperación del borrador backend, no almacenamiento offline. |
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
