# TRABAJO FINAL — Plataforma FinTech de microcréditos

**Curso:** IS714 — Ingeniería del Software I  
**Trabajo:** Diseño, construcción y validación de cuatro casos de uso de una plataforma FinTech de microcréditos  
**Integrantes:**
- Nicolle Bustamante Hernández
- Juan Fernando Cano Duque

**Docente:** Alejandro Ospina Mejía  
**Fecha:** 3 de diciembre de 2026    

---

## 1. Portada

| Elemento | Contenido |
|---|---|
| Título | Plataforma FinTech de microcréditos: especificación, diseño GRASP, pruebas y construcción de CU01–CU04 |
| Casos de uso | CU01 Registrar cliente, CU02 Solicitar crédito, CU03 Evaluar solicitud, CU04 Pagar cuota |
| Enfoque | Arquitectura en capas con puertos y adaptadores, dominio puro y pruebas automatizadas con pytest |
| Código | `src/domain`, `src/application`, `src/infrastructure`; solo biblioteca estándar de Python |
| Pruebas | 125 históricas congeladas antes de construir; 32 pruebas automatizadas post-construcción; 4 escenarios de medición en herramienta |
| Resultado | 157/157 pruebas actuales; matriz consolidada con 161 escenarios; V(G) verificada |
| Repositorio | Commits `03c4fd4` (congelamiento), `a12ac4e` (construcción), `183c9ba` (corrección de aceptación), `6fb93a0` (validación) |

**Resumen.** El trabajo implementa la cadena de originación y cobro de un microcrédito: registrar y validar al cliente, solicitar el crédito con reglas de cupo, evaluar el riesgo con listas restrictivas y centrales, y registrar, conciliar y reversar pagos. La construcción se guió por pruebas escritas antes del código —30 % de la rúbrica— y por una aplicación explícita de GRASP. El resultado es un backend determinista, sin dependencias externas. La matriz consolidada diferencia requisitos especificados y trazados, evidencia comprobada total o parcialmente y puntos pendientes de validación; una asociación en una matriz no se considera por sí sola prueba de cumplimiento.

---

## 2. Introducción

### 2.1 Contexto

La FinTech del caso de estudio atiende microcréditos a personas naturales. El consolidado del Ciclo 2 describe el negocio, los actores, los requisitos funcionales (RF) y los requisitos no funcionales (RNF). La guía del trabajo pide seleccionar cuatro casos de uso, especificarlos, diseñarlos con GRASP, escribirlos como pruebas antes de construir y validar la implementación.

### 2.2 Objetivo

Demostrar, con artefactos verificables, que los cuatro casos de uso seleccionados:

1. Están trazados a RF y RNF del consolidado.
2. Tienen un diseño GRASP justificado y consistente con el código.
3. Fueron probados antes de ser construidos.
4. Se implementaron sin dependencias externas contra la suite escrita antes de construir; la corrección posterior autorizada de `183c9ba` se registra por separado y no cambia las aserciones.
5. Se validaron con resultados reproducibles y limitaciones declaradas.

### 2.3 Alcance

**Dentro del alcance:** CU01 Registrar cliente, CU02 Solicitar crédito, CU03 Evaluar solicitud y CU04 Pagar cuota. Incluye el componente interno `ServicioDesembolso` `[SOPORTE]`, necesario para crear el crédito y las cuotas que CU04 requiere, pero no se presenta como un quinto caso de uso ni como un RF nuevo.

**Fuera del alcance:** interfaz gráfica real, aplicación Android, base de datos, pasarelas reales de SMS/WhatsApp/PSE, proveedor KYC real, centrales de riesgo reales, SARLAFT real y despliegue en producción.

### 2.4 Método de trabajo

| Fase | Entregable | Criterio de cierre |
|---|---|---|
| 0. Selección | CU01–CU04 justificados | Cadena originación→cobro trazada a RF/RNF; la cobertura comprobada se evalúa por separado |
| 1. Especificación y diseño | `docs/01_diseno_grasp.md` | DSS, clases, GRASP y trazabilidad; diagramas renderizados |
| 2. Pruebas antes de construir | `docs/02_diseno_pruebas.md`, `tests/`, `tests/FROZEN.sha256` | 125 IDs únicos, suite roja por imports, manifiesto y commit solo de `tests/` |
| 3. Construcción | `src/` | Código solo stdlib; pruebas sin modificar salvo corrección aprobada y justificada |
| 4. Validación | `docs/04_validacion.md` | 125/125, V(G), percentiles y salvedades externas |
| 5. Informe | `TRABAJO_FINAL.md` | Este documento |

### 2.5 Convenciones

- `[VALIDAR]`: decisión pendiente de confirmación con el interesado o con negocio.
- `[DISEÑO]`: decisión propia del diseño, justificada y reversible.
- `[SOPORTE]`: componente necesario para probar, que no cuenta como caso de uso.
- Los identificadores de código van en español sin tildes; los textos sí llevan tildes.
- El dinero usa `Decimal` y redondeo `ROUND_HALF_UP`; nunca `float`.
- Las fechas son conscientes de zona (`timezone.utc`) y el reloj se inyecta.

---

## 3. Casos de uso justificados

### 3.1 Criterio de selección

Se eligieron los cuatro casos que forman la cadena completa de negocio:

```mermaid
flowchart LR
    CU01[CU01 Registrar cliente] --> CU02[CU02 Solicitar credito]
    CU02 --> CU03[CU03 Evaluar solicitud]
    CU03 --> SOP[Desembolso SOPORTE]
    SOP --> CU04[CU04 Pagar cuota]
```

La cadena organiza la evidencia de:

- Un punto de entrada con KYC, OTP y consentimiento (CU01).
- La originación con reglas de cupo, simulación y borradores (CU02).
- La decisión de riesgo con listas, centrales, scoring y notificación (CU03).
- El cobro con conciliación, comprobante, reversión, mora y escalamiento (CU04).

La matriz documenta asociaciones para los 26 RF y 11 RNF; esto no significa que todos estén comprobados. RNF02, RNF04, RNF06 y RNF09 incluyen evidencia parcial, simulada o externa que no se demuestra únicamente con pytest. La matriz consolidada [`docs/trazabilidad_consolidada.csv`](docs/trazabilidad_consolidada.csv) distingue esos estados y conserva referencias a la matriz histórica y a la complementaria post-construcción.

### 3.2 Resumen de los casos de uso

| CU | Actor principal | RF | RNF | Por qué se selecciona |
|---|---|---|---|---|
| CU01 | Cliente solicitante | RF01, RF14 | RNF02, RNF04, RNF08 | Es la puerta de entrada; sin cliente validado no existe solicitud. Aporta KYC, OTP, consentimiento y compresión de imágenes. |
| CU02 | Cliente o asesor | RF05, RF07, RF08, RF09, RF12, RF13, RF15, RF16 | RNF09 | Convierte al cliente en solicitante; concentra cupo, simulación, borradores y control de crédito activo. |
| CU03 | Sistema transaccional | RF02, RF03, RF04, RF10, RF11 | RNF01, RNF03, RNF05, RNF06 | Es el núcleo de riesgo; combina listas, centrales, scoring, decisión y notificación. |
| CU04 | Cliente y cajera | RF06, RF17–RF26 | RNF04, RNF07, RNF10, RNF11 | Cierra el ciclo; aporta pago, conciliación, comprobante, reversión, mora y escalamiento. |

### 3.3 CU01 — Registrar cliente

| Elemento | Contenido |
|---|---|
| Precondiciones | App instalada en Android 9.0+ (RNF04) y conexión. |
| Postcondición de éxito | `Cliente` persistido en `VALIDADA`, celular verificado, autorización Ley 1581 registrada y evidencia KYC validada. |
| Postcondición de fallo | `PENDIENTE` con intentos acumulados, o `EN_REVISION_MANUAL` tras el tercer fallo biométrico. |
| Flujo principal | Solicitar OTP → validar código → capturar cédula y selfie → comprimir a ≤300 KB → cifrar → validar KYC → persistir `VALIDADA`. |
| Extensiones | OTP inválido o expirado; imagen >300 KB; fallo biométrico con reintentos; documento duplicado. |
| Decisión `[VALIDAR]` | “Hasta 2 reintentos” se interpreta como 3 intentos totales. |

### 3.4 CU02 — Solicitar crédito

| Elemento | Contenido |
|---|---|
| Precondiciones | Cliente registrado y validado por CU01. |
| Postcondición de éxito | `Solicitud` en `ENVIADA`, monto dentro del cupo, consentimiento de centrales y OTP válido si es asistida. |
| Postcondición de fallo | No se crea la solicitud, o queda en `BORRADOR`/`PENDIENTE_DOCUMENTOS` con vigencia de 72 h. |
| Flujo principal | Simular → validar cupo → mostrar cuota, total y tasa → confirmar datos → enviar → publicar evento para CU03. |
| Extensiones | Crédito activo con menos de 80 % del capital original amortizado; monto sobre cupo; modo asistido sin OTP; abandono con borrador; panel del asesor. |
| Decisiones `[VALIDAR]` | RF07 inclusivo: `≤3× ingreso` y `≤$2.000.000`; RF08 mantiene el tope de $2M. RF09 confirmado: se mide capital amortizado y 80 % exacto permite solicitar. |

### 3.5 CU03 — Evaluar solicitud

| Elemento | Contenido |
|---|---|
| Precondiciones | `Solicitud` en `ENVIADA`. |
| Postcondición de éxito | `Evaluacion` persistida; solicitud `APROBADA` o `RECHAZADA`; motivo en bitácora; notificación enviada. |
| Postcondición alternativa | `EN_REVISION_MANUAL`, asignada a un analista, sin decisión automática. |
| Flujo principal | Consultar listas → consultar central → scoring → decidir → persistir → notificar → auditar. |
| Extensiones | Coincidencia en listas; timeout de central; puntaje bajo; falla del canal principal con reintento alterno. |
| Decisiones `[VALIDAR]` | Puntaje mínimo 600 parametrizable; fórmula de scoring determinista y explicable; orden listas → central → scoring. |

### 3.6 CU04 — Pagar cuota

| Elemento | Contenido |
|---|---|
| Precondiciones | Cliente con crédito activo y saldo pendiente; conoce su próxima cuota. |
| Garantías de éxito | Pago en efectivo en `EN_CONCILIACION`; comprobante y confirmación provisional; tras T+1, `CONFIRMADO` y saldo actualizado. |
| Flujo principal | Identificar cliente → elegir crédito → registrar pago → comprobante → conciliar → confirmar → notificar. |
| Extensiones | Sin crédito activo; varios créditos; pago de dos cuotas; falla PSE; pago en conciliación bloquea recordatorios; T+1 sin conciliar; fondos incompletos; reversión. |
| Decisiones `[VALIDAR]` | Un `Pago` para N cuotas con `distribucion_pendiente=True`; umbral de pago del 80 % sobre capital; escalamiento a 1 día. |

### 3.7 Estados principales

```mermaid
stateDiagram-v2
    [*] --> BORRADOR
    BORRADOR --> ENVIADA: marcar_enviada
    ENVIADA --> EN_EVALUACION: evaluar
    EN_EVALUACION --> APROBADA: scoring y central OK
    EN_EVALUACION --> RECHAZADA: listas o puntaje
    EN_EVALUACION --> EN_REVISION_MANUAL: timeout
    APROBADA --> DESEMBOLSADA: desembolsar SOPORTE
```

```mermaid
stateDiagram-v2
    [*] --> EN_CONCILIACION
    EN_CONCILIACION --> CONFIRMADO: confirmar con fondos
    EN_CONCILIACION --> RECHAZADO: rechazar
    EN_CONCILIACION --> EN_CONCILIACION: escalar T+1
    RECHAZADO --> RECHAZADO: revertir cuotas
```

---

## 4. Diseño GRASP

### 4.1 Arquitectura

Se usa una arquitectura en capas con puertos y adaptadores. La regla de dependencia es `infrastructure → application → domain`; el dominio no conoce application ni infrastructure.

```mermaid
flowchart TB
    subgraph Presentacion[Controladores y pruebas de sistema]
        CTL[ControladorRegistrarCliente / SolicitarCredito / EvaluarSolicitud / PagarCuota]
    end
    subgraph Aplicacion[Servicios de aplicacion]
        SRV[Servicios de caso de uso]
        P[Puertos]
    end
    subgraph Dominio[Dominio puro]
        ENT[Entidades, value objects, politicas]
    end
    subgraph Infraestructura[Adaptadores]
        ADP[Reloj, repositorios, OTP, KYC, listas, centrales, notificador, comprobante, eventos, bitacora]
        COMP[composicion.crear_sistema]
    end
    CTL --> SRV
    SRV --> ENT
    SRV --> P
    ADP -. implementa .-> P
    COMP --> CTL
    COMP --> SRV
    COMP --> ADP
```

**Puertos principales:** `Reloj`, `ServicioOTP`, `ProveedorKYC`, `CompresorImagenes`, `Cifrador`, `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo`, `Notificador`, `GeneradorComprobante`, `GeneradorId`, `PublicadorEventos`, `BitacoraAuditoria` y los cuatro repositorios.

**Adaptadores de prueba:** `RelojFijo`, `ServicioOTPEnMemoria`, `ProveedorKYCStub`, `CompresorImagenesStub`, `CifradorSimulado`, `ConsultorListasStub`, `ConsultorCentralStub`, `NotificadorEnMemoria`, `GeneradorComprobanteFake`, `GeneradorIdSecuencial`, `BusEventosEnMemoria`, `BitacoraEnMemoria` y repositorios `*Memoria`.

### 4.2 Modelo de dominio

```mermaid
classDiagram
    class Cliente {
        +numero_documento
        +ingreso_mensual
        +estado
        +intentos_kyc
        +registrar_intento_kyc(exitoso)
        +crear_solicitud(monto, plazo, autorizacion, politica)
        +calcular_monto_maximo(politica)
    }
    class Solicitud {
        +numero
        +monto
        +plazo_meses
        +estado
        +respeta_limite()
        +marcar_enviada(fecha)
        +registrar_evaluacion(...)
        +otorgar_credito(tasa, fecha, numero)
    }
    class Credito {
        +numero
        +monto_aprobado
        +saldo_pendiente
        +capital_amortizado
        +porcentaje_pagado()
        +alcanza_porcentaje_pagado(umbral)
        +esta_activo()
        +cuotas_pendientes()
    }
    class Cuota {
        +numero
        +valor
        +abono_capital
        +fecha_vencimiento
        +estado
        +valor_pendiente()
        +dias_atraso(fecha)
    }
    class Pago {
        +id_transaccion
        +monto_pagado
        +estado
        +distribucion_pendiente
        +confirmar()
        +rechazar(motivo)
        +revertir_cuotas(codigo)
    }
    Cliente "1" --> "0..*" Solicitud
    Solicitud "1" --> "0..1" Credito
    Credito "1" --> "1..*" Cuota
    Pago "1" --> "1..*" Cuota
```

El diagrama completo, con servicios, puertos y dependencias, está en `docs/01_diseno_grasp.md`; sus 14 diagramas Mermaid fueron renderizados sin errores.

### 4.3 Aplicación de GRASP por caso de uso

| Patrón | Dónde se aplica | Decisión y justificación |
|---|---|---|
| **Controller** | `ControladorRegistrarCliente`, `ControladorSolicitarCredito`, `ControladorEvaluarSolicitud`, `ControladorPagarCuota` | Un controlador delgado por CU recibe el evento de la interfaz y delega en servicios. Evita que la UI conozca repositorios o cálculos. |
| **Creator** | `ServicioRegistroCliente.registrar` crea `Cliente`; `Cliente.crear_solicitud` crea `Solicitud`; `Solicitud.otorgar_credito` crea `Credito`; `Credito` compone `Cuota`; `ServicioPagoCuota.registrar_pago` crea `Pago`. | Crea quien tiene los datos y la responsabilidad del ciclo de vida. |
| **Information Expert** | `Cliente.registrar_intento_kyc`, `Solicitud.respeta_limite`, `Evaluacion` (invariantes), `Credito.saldo_pendiente`, `Cuota.valor_pendiente`, `Pago.total_cuotas`. | Cada objeto decide con los datos que conoce; evita duplicar reglas en servicios. |
| **Polymorphism** | `PoliticaCupo` (`CupoEstandar`, `CupoHistorialPositivo`), `ProveedorKYC`, `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo`, `Notificador`, `GeneradorComprobante`. | Las variantes 3×/4× y los proveedores externos se asignan a interfaces; no hay `if proveedor == ...` en el flujo. |
| **Pure Fabrication** | `ServicioRegistroCliente`, `ServicioSolicitudCredito`, `ServicioPanelAsesor`, `EvaluadorRiesgo`, `MotorScoring`, `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, repositorios. | No son entidades del negocio; agrupan cálculos, orquestación y persistencia para lograr bajo acoplamiento y alta cohesión. |
| **Indirection** | Puertos de KYC, OTP, listas, centrales, notificación, comprobante, reloj, eventos y repositorios. | Los servicios dependen de interfaces, no de SDKs ni de SQL; permite dobles deterministas. |
| **Protected Variations** | `PoliticaCupo`, `Configuracion.puntaje_minimo`, `Configuracion.timeout_central_seg`, `Reloj`, canales de notificación, formatos de comprobante. | Los puntos que varían quedan aislados; cambiar un umbral o un proveedor no toca el caso de uso. |
| **Low Coupling** | Controladores → una o dos fachadas; servicios → puertos. | Menos dependencias y pruebas de sistema simples. |
| **High Cohesion** | Separación `ServicioPagoCuota` / `ServicioConciliacionPagos` / `ServicioRecordatorios`; separación `MotorScoring` / `EvaluadorRiesgo` / `ServicioEvaluacionSolicitud`. | Cada clase tiene una razón para cambiar: registro, conciliación, mora, fórmula, decisión o flujo. |

### 4.4 Decisiones de testabilidad

1. **Tiempo inyectado:** `RelojFijo` permite probar OTP de 3 minutos, borrador de 72 h, mora de 3/7 días y T+1 sin esperar.
2. **IDs deterministas:** `GeneradorIdSecuencial` produce `SOL-0001`, `CRE-0001`, `PAG-0001`.
3. **Externos simulables:** KYC, OTP, listas, centrales, SMS, comprobantes y cifrado están detrás de puertos.
4. **Repositorios en memoria:** aíslan persistencia y hacen la suite rápida y repetible.
5. **Bitácora append-only:** `EventoAuditoria` es `frozen=True`; `listar()` devuelve una tupla.
6. **Sin estado global:** cada prueba crea su propio `Sistema` mediante `crear_sistema`.
7. **Controladores delgados:** la lógica vive en dominio y aplicación.

### 4.5 Supuestos y decisiones propias

| Tipo | Decisión |
|---|---|
| `[VALIDAR]` | RF07 inclusivo: `≤3× ingreso` y `≤$2.000.000`. |
| `[VALIDAR]` | RF08 mantiene el tope absoluto de $2.000.000. |
| `[CONFIRMADO]` | RF09: el crédito activo bloquea mientras el capital original amortizado sea <80 %; al 80 % permite solicitar. Confirmación del usuario, 2026-12-03. |
| `[VALIDAR]` | Puntaje mínimo 600, parametrizable; fórmula de scoring determinista. |
| `[VALIDAR]` | RF21: un `Pago` para N cuotas con `distribucion_pendiente=True`. |
| `[VALIDAR]` | CU01: “2 reintentos” = 3 intentos totales. |
| `[VALIDAR]` | Tasa mensual 2,00 % usada en fixtures y simulación. |
| `[VALIDAR]` | RNF07: umbral de 3 s marcado como supuesto en el consolidado. |
| `[DISEÑO]` | `PENDIENTE_DOCUMENTOS`, `zona` del cliente y defensa de cupo en backend. |
| `[DISEÑO]` | `ServicioDesembolso` como componente `[SOPORTE]`, no como quinto CU. |
| `[DISEÑO]` | Puertos, adaptadores en memoria, reloj e IDs inyectables. |

---

## 5. Implementación

### 5.1 Estructura

```text
src/
  domain/
    enums.py, errores.py, configuracion.py, cliente.py, solicitud.py,
    evaluacion.py, credito.py, cuota.py, pago.py, politicas.py,
    calculadora.py, scoring.py, evaluador.py, simulador.py,
    auditoria.py, eventos.py
  application/
    dto.py, puertos.py, servicio_registro.py, servicio_solicitud.py,
    servicio_panel.py, servicio_evaluacion.py, servicio_pago.py,
    servicio_conciliacion.py, servicio_recordatorios.py,
    servicio_desembolso.py, controladores.py
  infrastructure/
    reloj.py, repositorios.py, adaptadores.py, composicion.py
tests/
  unit/, component/, system/, performance/, acceptance/, trazabilidad/
tools/
  congelar_pruebas.py, verificar_congelamiento.py, medir_rendimiento.py
docs/
  01_diseno_grasp.md, 02_diseno_pruebas.md,
  03_reporte_fase3.md, 04_validacion.md
```

### 5.2 Decisiones de código

- **Solo biblioteca estándar:** `dataclasses`, `decimal`, `datetime`, `enum`, `abc`, `itertools`, `calendar`. `pytest` se usa solo en `tests/`.
- **Dominio puro:** no importa infraestructura ni aplicación; las reglas se prueban sin dobles.
- **Puertos con `ABC`:** la aplicación declara contratos; la infraestructura los implementa.
- **Composición explícita:** `crear_sistema(**overrides)` es el único punto que conoce adaptadores concretos y permite sustituirlos.
- **Errores de negocio:** `ErrorDominio` y subclases con nombre de negocio; no se usa `Exception` genérica para reglas.
- **Estados con `Enum`:** evita cadenas mágicas.
- **Bitácora inmutable:** `EventoAuditoria` es `frozen=True`; la bitácora en memoria solo agrega y lista.
- **GRASP en comentarios:** las operaciones medidas y los servicios indican el patrón aplicado.

### 5.3 Operaciones con V(G) controlada

```python
def registrar_intento_kyc(self, exitoso: bool) -> None:
    self.intentos_kyc += 1
    if exitoso:
        self.estado = EstadoCliente.VALIDADA
    elif self.intentos_kyc >= 3:
        self.estado = EstadoCliente.EN_REVISION_MANUAL
    else:
        self.estado = EstadoCliente.PENDIENTE
```

```python
def respeta_limite(self) -> bool:
    if self.monto > self.politica.limite_por_ingreso(self.cliente.ingreso_mensual):
        return False
    if self.monto > self.politica.tope_absoluto():
        return False
    return True
```

```python
def decidir(self, solicitud, listas, reporte, central_disponible):
    if listas.coincidencia:
        return ResultadoDecision(RECHAZADA, 0, "Coincidencia en listas restrictivas")
    if not central_disponible:
        return ResultadoDecision(REVISION_MANUAL, 0, "Central de riesgo no disponible", True)
    puntaje = self.motor.calcular(solicitud.cliente, solicitud, reporte)
    if puntaje < self.config.puntaje_minimo:
        return ResultadoDecision(RECHAZADA, puntaje, "Puntaje insuficiente")
    return ResultadoDecision(APROBADA, puntaje)
```

```python
def valor_pendiente(self) -> Decimal:
    if self.estado == EstadoCuota.PAGADA:
        return Decimal("0")
    return self.valor
```

```python
def confirmar(self) -> None:
    if self.estado != EstadoConciliacion.EN_CONCILIACION:
        raise PagoNoEnConciliacion("El pago no está en conciliación")
    if self.monto_pagado < self.total_cuotas():
        raise FondosInsuficientes("El monto pagado no cubre las cuotas")
    self.estado = EstadoConciliacion.CONFIRMADO
    for cuota in self.cuotas:
        cuota.marcar_pagada()
```

Los fragmentos anteriores son extractos; el código completo está en `src/`.
El análisis actualizado incluye las decisiones observadas en el código vigente,
incluida la condición de continuación del `for` de `Pago.confirmar`.

### 5.4 Servicios y controladores

| CU | Servicio | Controlador | Responsabilidad |
|---|---|---|---|
| CU01 | `ServicioRegistroCliente` | `ControladorRegistrarCliente` | OTP, compresión, cifrado, KYC, autorización y persistencia. |
| CU02 | `ServicioSolicitudCredito`, `ServicioPanelAsesor` | `ControladorSolicitarCredito` | Simulación, cupo, bloqueo por crédito activo, borradores y panel. |
| CU03 | `ServicioEvaluacionSolicitud` | `ControladorEvaluarSolicitud` | Listas, central, scoring, decisión, notificación y auditoría. |
| CU04 | `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios` | `ControladorPagarCuota` | Consulta, registro, comprobante, conciliación, reversión, mora y escalamiento. |
| Apoyo | `ServicioDesembolso` `[SOPORTE]` | — | Crea el crédito y las cuotas después de la aprobación. |

### 5.5 Ejecución

```powershell
python -m pytest -q
python tools/verificar_congelamiento.py
python tools/verificar_suite_historica.py
python -m unittest discover -s tools/tests -v
python tools/medir_rendimiento.py
```

### 5.6 Evidencia del trabajo con el agente

OpenCode se usó con separación explícita entre planear y construir. En modo
Plan no escribió archivos: propuso casos, tablas y supuestos, y esperó
aprobación. En modo Build recibió el diseño y las pruebas congeladas, y solo
escribió `src/`. La consigna base fue: *no inventar RF/RNF, no leer el código
para decidir lo esperado, no modificar `tests/`, usar solo la biblioteca estándar
y comentar el patrón GRASP aplicado*.

| Hito | Consigna aplicada | Evidencia |
|---|---|---|
| Fase 1 | Derivar CU, RF/RNF, DSS y GRASP del consolidado; marcar `[VALIDAR]` y `[DISEÑO]`. | `docs/01_diseno_grasp.md`; 14 diagramas renderizados. |
| Fase 2 | Diseñar 125 casos por nivel con IDs, particiones, límites, V(G) y criterios antes del código. | `docs/02_diseno_pruebas.md`; commit `03c4fd4`; `tests/FROZEN.sha256`. |
| Fase 3 | Implementar `src/` para pasar las pruebas sin tocarlas. | Commit `a12ac4e`; 123/125 en la primera ejecución. |
| Corrección | Reportar la falla, no relajar aserciones y pedir aprobación. | Commit `183c9ba`; `docs/03_reporte_fase3.md`. |
| Fase 4 | Ejecutar, verificar congelamiento, medir percentiles y V(G). | Commit `6fb93a0`; `docs/04_validacion.md`. |
| Fase 5 | Consolidar el informe sin alterar pruebas ni código. | Este documento. |

La bitácora completa, con las reglas, los puntos de aprobación y el balance del
agente, está en [`docs/05_bitacora_agente.md`](docs/05_bitacora_agente.md).

---

## 6. Estrategia de pruebas

### 6.1 Pruebas antes de construir

La rúbrica asigna 30 % a “pruebas antes de construir”. Por eso el orden fue:

1. Especificación y diseño (Fase 1).
2. Pruebas escritas y congeladas (Fase 2).
3. Código para hacerlas pasar (Fase 3).
4. Validación (Fase 4).
5. Informe (Fase 5).

El congelamiento se materializó con:

- Commit `03c4fd4` que contiene solo `tests/`.
- `tests/FROZEN.sha256` con 27 archivos.
- `tests/.gitattributes` con `* -text` para evitar cambios por CRLF.
- `tools/verificar_congelamiento.py` compara modificados, eliminados y
  agregados con el manifiesto vigente.
- `tools/verificar_suite_historica.py` compara con el congelamiento original
  de `03c4fd4`, separa la corrección documentada en `183c9ba` de cambios nuevos
  y recupera las referencias directamente desde Git.
- `tools/congelar_pruebas.py` requiere `--update-current` para reemplazar el
  manifiesto vigente; no sobrescribe la referencia original.
- Las verificaciones independientes están en `tools/tests/`, fuera de la
  suite histórica.

La suite se ejecutó en rojo antes de existir `src/`, con `ModuleNotFoundError: No module named 'src'`; ese fue el estado esperado de la Fase 2.

### 6.2 Niveles y cantidades

| Nivel | Casos | Propósito |
|---|---:|---|
| Unidad | 62 | Reglas de dominio aisladas: KYC, cupo, scoring, cuota y pago. |
| Componente | 43 | Servicio + repositorios en memoria + dobles de puertos. |
| Sistema | 12 | Controlador + sistema completo en memoria. |
| Rendimiento | 4 | RNF01, RNF03, RNF07 y RNF10. |
| Aceptación | 4 | Contrato observable de CU02 y CU04. |
| **Total** | **125** | 125 IDs únicos, 0 duplicados. |

### 6.3 Técnicas aplicadas

| Técnica | Uso |
|---|---|
| Partición de equivalencia | Montos válidos/inválidos, plazos, puntajes, estados. |
| Análisis de valores límite | 3× ingreso, $2.000.000, 1 y 36 meses, 599/600, 3/7 días, 71/73 h, 300 KB. |
| Tabla de decisión | Cupo por ingreso, tope absoluto, historial positivo, listas, central y puntaje. |
| Transición de estados | Solicitud, crédito, cuota y pago. |
| Grafo de flujo de control | V(G) de las cinco operaciones críticas y caminos básicos. |
| Dobles de prueba | Reloj, OTP, KYC, compresor, cifrador, listas, central, notificador, comprobante, IDs, eventos y bitácora. |
| Pruebas de rendimiento | Percentil 95 con 500 evaluaciones y 200 operaciones de pago/consulta. |
| Pruebas de aceptación | Contrato observable antes de la sesión humana. |

### 6.4 Datos y determinismo

| Dato | Valor |
|---|---|
| Fecha base | `2026-01-15T10:00:00Z` |
| Documento | `1000000001` |
| Ingreso | `$1.000.000` |
| Tope | `$2.000.000` |
| Monto válido | `$1.500.000` |
| Tasa mensual | `2,00 %` `[VALIDAR]` |
| Puntaje mínimo | `600` `[VALIDAR]` |
| OTP | `123456`, luego `654321` |
| IDs | `SOL-0001`, `CRE-0001`, `PAG-0001` |

No se usa `datetime.now()`, `random`, red ni base de datos en la suite. Cada prueba crea su propio sistema.

### 6.5 Matriz completa

La matriz completa de 125 filas está en `tests/trazabilidad/matriz_cp.csv`, con columnas CP, CU, nivel, RF/RNF y prueba. La sección 8 resume la trazabilidad por requerimiento.

### 6.6 Plan de rendimiento y esfuerzo

El consolidado fija umbrales por operación, no una mezcla porcentual de carga. La
guía propone como referencia 55 % consultas, 25 % pagos, 15 % solicitudes y 5 %
otras operaciones `[VALIDAR]`. Para no inventar una carga, la suite prueba por
separado cada operación con umbral y con un volumen de 200 a 500 muestras por
escenario:

| Operación | Requerimiento | Escenario | Muestras | Umbral | CP |
|---|---|---|---:|---:|---|
| Evaluar solicitud | RNF03, RNF01 | Lote acelerado de 500; sin resultado perdido y p95 local < 30 s | 500 | Duración real registrada; sin duración fija | CP-CU03-030 |
| Consultar “Mi crédito” | RNF07 | Consultas por cédula, p95 < 3 s | 200 | Duración real registrada; sin duración fija | CP-CU04-040 |
| Registrar pago | RNF07 | Registros de pago, p95 < 3 s | 200 | Duración real registrada; sin duración fija | CP-CU04-041 |
| Registrar y generar comprobante | RNF10 | El caso histórico mide registro completo y verifica comprobantes | 200 | Duración real registrada; sin duración fija | CP-CU04-042 |

Las cuatro pruebas históricas de rendimiento permanecen intactas. En ellas se
conserva el cálculo histórico con `round(0,95 × n) − 1`; para los volúmenes 200
y 500, coincide con la posición de rango más próximo. El medidor
post-construcción usa `ceil(0,95 × n)` como posición basada en uno y registra
muestras, operaciones iniciadas/completadas/fallidas, tiempo total, tasa,
media, P95, máximo, concurrencia y entorno. Sus cuatro escenarios detallados,
incluidas duración, llegada, umbrales y límites, están en
[`docs/02_diseno_pruebas.md`](docs/02_diseno_pruebas.md).

El escenario reproducible de RNF03 se define como una hora y 500 llegadas
uniformes (una cada 7,2 s), concurrencia 1, con criterio de 500 completadas y
ninguna fallida o perdida. Es un plan, no una ejecución de una hora. El lote
acelerado no demuestra 500/h sostenidas ni disponibilidad del 99,5 %. No se
implementó concurrencia porque los repositorios y adaptadores en memoria no
permiten interpretar contención de infraestructura real. La mezcla 55/25/15/5
permanece como perfil `[VALIDAR]`, no ejecutado.

### 6.7 Plan de pruebas de usuario

Los criterios quedaron documentados antes de construir y están congelados en
`tests/acceptance/criterios_aceptacion.md`; no se encontró evidencia
independiente de acuerdo formal o aprobación. Las sesiones con personas no se
ejecutaron en esta entrega; solo algunos contratos observables del backend se
automatizaron.

| Etapa | Participantes | Criterio medible | Evidencia o estado |
|---|---|---|---|
| Alfa CU01 | 3 asesores; 5 altas simuladas (el criterio congelado no precisa si en total o por asesor) | ≥ 4 de 5 altas sin ayuda y explican la autorización de datos | Planificado; no ejecutado |
| Aceptación CU02 | 10 clientes | 9/10 terminan sin ayuda en < 10 min y 9/10 identifican cuota y total `[VALIDAR]` | Contrato automatizado en CP-CU02-035; sesión pendiente |
| Negocio CU03 | Riesgo | Acepta 600 y la fórmula como parámetros `[VALIDAR]`; el rechazo por listas no revela el detalle | Revisión documental; no ejecutada |
| Beta/aceptación CU04 | 20 tiendas aliadas durante un mes; 10 cajeras en sesión | Ningún pago se pierde; cajera < 2 min; conciliación en T+1; 9/10 cajeras sin ayuda | Contrato automatizado en CP-CU04-043 a 045; sesión pendiente |

Las condiciones de rechazo de la aceptación son: un pago que desaparece o no se
puede rastrear, un rechazo sin motivo, una solicitud sobre cupo aceptada por el
backend, un pago en conciliación que no bloquea recordatorios, o una suite
congelada que no se reproduce con el commit declarado.

---

## 7. Diseño de pruebas por caso de uso

### 7.1 CU01 — Registrar cliente

**Objetivo:** validar autorización, OTP, compresión, cifrado, KYC, reintentos y duplicados.

| Nivel | Casos | Escenarios clave |
|---|---|---|
| Unidad | CP-CU01-001 a 006 | Autorización con fecha/versión; fallo 1 y 2; tercer fallo; éxito; revisión manual. |
| Componente | CP-CU01-007 a 014 | Sin autorización no hay OTP; OTP inválido; expiración y reenvío; imagen >300 KB; tres fallos; éxito tras dos fallos; duplicado; orden comprimir→cifrar→KYC. |
| Sistema | CP-CU01-015 | Alta completa, cliente validado, persistido y auditado. |

**V(G):** `Cliente.registrar_intento_kyc` = 3.  
**Criterio de aceptación:** el cliente solo queda `VALIDADA` con OTP y KYC correctos; los fallos acumulan intentos y el tercero pasa a revisión manual.

### 7.2 CU02 — Solicitar crédito

**Objetivo:** validar cupo, simulador, bloqueo por crédito activo, borradores, OTP asistido y panel.

| Nivel | Casos | Escenarios clave |
|---|---|---|
| Unidad | CP-CU02-001 a 020 | 3× ingreso; límites inclusivos; tope $2M; 4× con historial; plazos 1/36; monto máximo; simulación y explicación de tasa. |
| Componente | CP-CU02-021 a 032 | Alta `ENVIADA` + evento; bloqueo 75 %; permite 80 %; sin crédito; OTP asistido; borrador 71/73 h; panel por zona/asesor; defensa de cupo. |
| Sistema | CP-CU02-033 a 034 | Flujo completo por controlador; bloqueo de crédito activo. |
| Aceptación | CP-CU02-035 | Cuota, total y explicación visibles antes de enviar. |

**V(G):** `Solicitud.respeta_limite` = 3.  
**Criterio de aceptación:** ninguna solicitud sobre cupo se persiste; el simulador nunca muestra un monto por encima del máximo.

### 7.3 CU03 — Evaluar solicitud

**Objetivo:** validar scoring, listas, timeout, umbral, motivo, notificación y auditoría.

| Nivel | Casos | Escenarios clave |
|---|---|---|
| Unidad | CP-CU03-001 a 018 | Rango y monotonía del scoring; cotas 0/1000; listas; timeout; 599/600/1000; invariantes de `Evaluacion`; motivo obligatorio. |
| Componente | CP-CU03-019 a 027 | Rechazo por listas sin central; timeout a revisión manual; aprobación persistida y notificada; motivo en bitácora; reintento de notificación; evento inmutable; orden listas→central; precondición `ENVIADA`; <30 s. |
| Sistema | CP-CU03-028 a 029 | Aprobación completa; timeout sin evaluación automática. |
| Rendimiento | CP-CU03-030 | 500 evaluaciones secuenciales en una ejecución; resultados y p95 local <30 s. No demuestra una hora sostenida. |

**V(G):** `EvaluadorRiesgo.decidir` = 4.  
**Criterio de aceptación:** toda decisión queda persistida antes de notificar; un rechazo siempre tiene motivo; una coincidencia en listas no consulta centrales.

### 7.4 CU04 — Pagar cuota

**Objetivo:** validar consulta por cédula, registro síncrono, comprobante, conciliación, reversión, mora, bloqueo de recordatorios y escalamiento.

| Nivel | Casos | Escenarios clave |
|---|---|---|
| Unidad | CP-CU04-001 a 018 | Valor pendiente; días de atraso; saldo; porcentaje pagado; crédito inactivo; pago de N cuotas; confirmar/rechazar/revertir. |
| Componente | CP-CU04-019 a 032 | Consulta con 0/1/varios créditos; pago persistido; comprobante; pago de dos cuotas; bloqueo de recordatorios; 3/7 días; conciliación OK/fallida; reversión autorizada/no autorizada; escalamiento T+1. |
| Sistema | CP-CU04-033 a 039 | Flujo completo; sin crédito; varios créditos; pago de dos cuotas; confirmación; reversión; escalamiento por controlador. |
| Rendimiento | CP-CU04-040 a 042 | 200 consultas, 200 pagos y 200 comprobantes con p95 bajo umbral. |
| Aceptación | CP-CU04-043 a 045 | Cajera <2 min; comprobante y bloqueo de recordatorios; rechazo trazable. |

**V(G):** `Cuota.valor_pendiente` = 2; `Pago.confirmar` = 3.  
**Criterio de aceptación:** el pago queda persistido al retornar; un pago en conciliación suspende recordatorios; una reversión no borra el pago.

---

## 8. Matriz de trazabilidad

### 8.1 Requerimientos funcionales

| RF | Casos principales |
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

Esta tabla reproduce la trazabilidad de la suite histórica para consulta. La
matriz consolidada [`docs/trazabilidad_consolidada.csv`](docs/trazabilidad_consolidada.csv)
incluye también las ampliaciones post-construcción y corrige la asociación de
CP-CU04-045: esa prueba verifica rechazo y trazabilidad (RF25), no escalación
por conciliación tardía (RF26). CP-CU04-032 y CP-CU04-039 son las pruebas
asociadas a RF26; comprueban un avance de un día calendario y no resuelven si
el plazo debe computarse en días hábiles ni cómo tratar festivos.

La matriz histórica congelada
[`tests/trazabilidad/matriz_cp.csv`](tests/trazabilidad/matriz_cp.csv) y la
matriz complementaria
[`docs/trazabilidad_ampliaciones_post_build.csv`](docs/trazabilidad_ampliaciones_post_build.csv)
se conservan sin cambios. La consolidada las presenta conjuntamente, sin
atribuir a las pruebas históricas una intención retrospectiva no documentada.

### 8.2 Requerimientos no funcionales

| RNF | Casos o evidencia |
|---|---|
| RNF01 | CP-CU03-027, 030; CP-POST-PERF-004 |
| RNF02 | CP-CU01-014 + inspección del adaptador de cifrado |
| RNF03 | CP-CU03-030; CP-POST-PERF-004 (lote acelerado, no mide hora sostenida) |
| RNF04 | Verificación manual en Android 9+ |
| RNF05 | CP-CU03-024 |
| RNF06 | Verificación documental/CI |
| RNF07 | CP-CU04-040, 041; CP-POST-PERF-005/006 (umbral de 3 s `[VALIDAR]`) |
| RNF08 | CP-CU01-010, 014; CP-POST-008/009 (parcial, post-construcción) |
| RNF09 | CP-CU02-028/029; CP-POST-025/026 (solo borrador backend; no acredita offline 24 h) |
| RNF10 | CP-CU04-023, 042, 044; CP-POST-PERF-007 (generación directa simulada, sin envío) |
| RNF11 | CP-CU03-024; CP-CU04-032 |

### 8.3 Trazabilidad CU → clases → pruebas

| CU | Clases principales | Pruebas |
|---|---|---|
| CU01 | `ControladorRegistrarCliente`, `ServicioRegistroCliente`, `Cliente`, `ProveedorKYC`, `ServicioOTP`, `CompresorImagenes`, `Cifrador` | CP-CU01-001 a 015 |
| CU02 | `ControladorSolicitarCredito`, `ServicioSolicitudCredito`, `ServicioPanelAsesor`, `Cliente`, `Solicitud`, `PoliticaCupo`, `SimuladorCredito` | CP-CU02-001 a 035 |
| CU03 | `ControladorEvaluarSolicitud`, `ServicioEvaluacionSolicitud`, `EvaluadorRiesgo`, `MotorScoring`, `Evaluacion`, `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo` | CP-CU03-001 a 030 |
| CU04 | `ControladorPagarCuota`, `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, `Credito`, `Cuota`, `Pago` | CP-CU04-001 a 045 |
| Apoyo | `ServicioDesembolso` | Se usa en `preparar_credito`; no tiene CP propio |

La matriz completa, con una fila por caso, está en `tests/trazabilidad/matriz_cp.csv`.

---

## 9. Resultados

### 9.1 Ejecución

```text
125 tests collected
125 passed
0 failed
0 errors
```

| Indicador | Resultado |
|---|---|
| Casos ejecutados | 125/125 |
| IDs únicos | 125/125 |
| Duplicados | 0 |
| Congelamiento | `Congelamiento intacto.` |
| Archivos del manifiesto | 27 |
| Duración de la suite | ~0,5 s en el entorno académico |

### 9.2 Rendimiento histórico

| Escenario | p50 | p95 | Máximo | Umbral | Resultado |
|---|---:|---:|---:|---:|---|
| 500 evaluaciones (RNF03/RNF01) | 0,02 ms | 0,03 ms | 0,10 ms | 30 s | OK |
| 200 consultas por cédula (RNF07) | 0,78 ms | 1,12 ms | 1,76 ms | 3 s | OK |
| 200 registros de pago (RNF07) | 0,01 ms | 0,01 ms | 0,05 ms | 3 s | OK |
| 200 comprobantes (RNF10) | 0,01 ms | 0,01 ms | 0,12 ms | 30 s | OK |

Los tiempos son de una ejecución en memoria; no representan latencia de red, base de datos ni dispositivos reales.

#### Medición post-construcción de la corrección 11

Las mediciones nuevas usan `time.perf_counter`, concurrencia 1 y adaptadores en
memoria, en Windows 11 / Python 3.13.2 sobre un equipo compartido. Se ejecutó
una vez por escenario, sin calentamiento ni pausas. El percentil usa rango más
próximo `ceil(0.95*n)`. La tasa es completadas/tiempo total.

| Escenario | Muestras | Completadas/fallidas | Tiempo total | Tasa (ops/s) | Media | P95 | Máxima | Concurrencia | Alcance |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| Evaluar + notificar (simulado) | 500 | 500/0 | 0,0260 s | 19208,83 | 0,052 ms | 0,068 ms | 6,136 ms | 1 | Lote acelerado; no prueba 500/h sostenidas ni disponibilidad. |
| Consultar créditos | 200 | 200/0 | 0,4330 s | 461,91 | 2,163 ms | 5,444 ms | 12,604 ms | 1 | Memoria; RNF07 <3 s continúa `[VALIDAR]`. |
| Registrar pagos | 200 | 200/0 | 0,0032 s | 62617,41 | 0,016 ms | 0,022 ms | 0,238 ms | 1 | Flujo y comprobantes simulados; RNF07 <3 s continúa `[VALIDAR]`. |
| Generar comprobante directamente | 200 | 200/0 | 0,0011 s | 174443,96 | 0,005 ms | 0,016 ms | 0,109 ms | 1 | `GeneradorComprobanteFake`; no mide envío, renderizado PDF ni legibilidad. |

El escenario sostenido RNF03 (3600 s, 500 llegadas uniformes cada 7,2 s) está
planificado, no ejecutado. Los resultados son mediciones locales del entorno
académico, no garantías de producción ni evidencia de disponibilidad. El
detalle de criterios, limitaciones y resultados se registra en
[`docs/04_validacion.md`](docs/04_validacion.md).

### 9.3 Complejidad ciclomática

Convención retrospectiva: grafo intraprocedimental, una entrada y una salida,
`P=1`; cada condición `if`/`elif` y la condición del `for` se cuenta como
decisión. Las llamadas a otros métodos son acciones; no se expanden. Los
diagramas editables, los renderizados y la relación de caminos con pruebas
están en [`docs/02_diseno_pruebas.md`](docs/02_diseno_pruebas.md) y
[`docs/diagramas/`](docs/diagramas/).

| Operación | Nodos | Aristas | P | E−N+2P | Decisiones | Decisiones+1 | Caminos independientes |
|---|---:|---:|---:|---:|---:|---:|---|
| `Cliente.registrar_intento_kyc` | 8 | 9 | 1 | 3 | 2 | 3 | éxito; fallo no terminal; tercer fallo |
| `Solicitud.respeta_limite` | 7 | 8 | 1 | 3 | 2 | 3 | rechazo por ingreso; rechazo por tope; aceptación |
| `EvaluadorRiesgo.decidir` | 10 | 12 | 1 | 4 | 3 | 4 | listas; central no disponible; puntaje bajo; aprobación |
| `Cuota.valor_pendiente` | 5 | 5 | 1 | 2 | 1 | 2 | cuota pagada; cuota pendiente |
| `Pago.confirmar` | 9 | 11 | 1 | 4 | 3 | 4 | estado inválido; fondos insuficientes; cero iteraciones; una o más iteraciones |

Para CU01 la numeración documental se normaliza como P1 éxito
(CP-CU01-005), P2 fallo no terminal (CP-CU01-002/003) y P3 tercer fallo
(CP-CU01-004). Los dos primeros docstrings llaman a casos del mismo ramal
“camino 1” y “camino 2”; sus pruebas históricas no se editaron.

En CU04, CP-CU04-014 y 015 cubren los dos caminos de error; CP-CU04-013 cubre
la confirmación con una cuota. CP-POST-029 confirma dos cuotas en el flujo
integrado y verifica saldo y conciliación. La repetición de la arista del
ciclo no se cuenta como un camino independiente adicional. La ruta estructural
de cero iteraciones no corresponde a un objeto válido construido normalmente:
`Pago.__post_init__` exige al menos una cuota. Como `cuotas` es mutable, puede
vaciarse después, pero ese estado viola la invariante y no se fuerza en una
prueba. No se añadieron pruebas porque los caminos factibles ya tienen
cobertura.

| Operación | Caminos básicos y CP representativos |
|---|---|
| `Cliente.registrar_intento_kyc` | Fallo no terminal (CP-CU01-002/003); tercer fallo (CP-CU01-004); éxito (CP-CU01-005). |
| `Solicitud.respeta_limite` | Rechazo por ingreso (CP-CU02-003); rechazo por tope (CP-CU02-005); aceptación (CP-CU02-002/004/006). |
| `EvaluadorRiesgo.decidir` | Listas (CP-CU03-008); central no disponible (CP-CU03-009); puntaje bajo (CP-CU03-010); aprobación (CP-CU03-011). |
| `Cuota.valor_pendiente` | Pendiente (CP-CU04-001); pagada (CP-CU04-002). |
| `Pago.confirmar` | Confirma (CP-CU04-013/016); estado inválido (CP-CU04-014); monto insuficiente (CP-CU04-015). |

Cada camino básico tiene al menos un caso y los bordes se refuerzan con los casos
inmediatamente anteriores y posteriores (por ejemplo, 599/600 y 3× ingreso ± 1
centavo).

### 9.4 Cobertura

- **RF:** 26/26 con casos de prueba trazados; la existencia de casos no implica que toda evidencia sea completa.
- **RNF:** los 11 están trazados a casos y métodos de verificación, pero no todos están validados. La matriz consolidada y [`docs/04_validacion.md`](docs/04_validacion.md) distinguen la evidencia obtenida y sus límites.
- **Pendientes externos o de validación:** RNF02 (cifrado real), RNF04 (Android 9+/2 GB), RNF05 (retención de cinco años), RNF06 (barrera CI/CD), RNF09 (24 h offline) y RNF11 (almacenamiento append-only durable).
- **Mediciones locales parciales:** RNF01, RNF03, RNF07 y RNF10. El umbral de RNF07 continúa `[VALIDAR]`; no se midió disponibilidad del 99,5 %.

### 9.5 Pruebas de usuario

Las sesiones alfa, beta y de aceptación con personas no se ejecutaron en esta
entrega. El plan y los criterios definidos están en la sección 6.7 y en
`tests/acceptance/criterios_aceptacion.md`; no hay actas de sesión ni aprobación
de negocio documentada. Las pruebas automatizadas disponibles verifican
contratos parciales: `CP-CU02-035` comprueba campos de simulación, y
`CP-CU04-043` mide tiempo de ejecución del controlador, no tiempo de tarea de
una cajera. `CP-CU04-044/045` comprueban comportamientos de pago. No hay pruebas
de aceptación automatizadas para CU01 ni CU03; sus flujos tienen pruebas en
otros niveles. La ausencia no se compensa añadiendo pruebas solo para igualar
cantidades.

### 9.6 Hallazgo corregido

En la primera ejecución de la Fase 3 fallaron `CP-CU04-044` y `CP-CU04-045` porque registraban dos veces el mismo documento y contradecían `CP-CU01-013`, que exige `DocumentoDuplicado`. Con aprobación del usuario se eliminó la llamada redundante a `registrar_cliente` en esas dos pruebas, sin relajar aserciones, y se regeneró el manifiesto. El detalle está en `docs/03_reporte_fase3.md`.

### 9.7 Correspondencia con la rúbrica

| Criterio | Peso | Evidencia |
|---|---:|---|
| Especificación | 15 % | `docs/01_diseno_grasp.md`; secciones 3 y 4 de este informe. |
| Pruebas antes de construir | 30 % | `docs/02_diseno_pruebas.md`; commit `03c4fd4`; `tests/FROZEN.sha256`; 125 IDs. |
| Rendimiento, usuario y camino | 15 % | Secciones 6.6, 6.7 y 9.3; `tests/performance/`, `tests/acceptance/`, percentiles y criterios. |
| Construcción con agente | 15 % | Sección 5.6; `docs/05_bitacora_agente.md`; `src/` completo, GRASP comentado, sin dependencias externas. |
| Validación | 15 % | 125/125, V(G), congelamiento, `docs/04_validacion.md`. |
| Recomendaciones | 10 % | Secciones 10.2 y 10.3. |

---

## 10. Conclusiones

### 10.1 Conclusiones

1. **La cadena CU01–CU04 representa el flujo principal del negocio.** La trazabilidad relaciona los casos con 26 RF y 11 RNF; la matriz consolidada informa qué evidencia los comprueba, los comprueba parcialmente o los deja pendientes, sin equiparar asociación con cumplimiento.
2. **El orden pruebas-antes-de-código fue verificable.** El commit de congelamiento, el manifiesto de 27 archivos y la suite inicialmente roja demuestran que el código se construyó después.
3. **GRASP se aplicó con trazabilidad.** Controller, Creator, Information Expert, Polymorphism, Pure Fabrication, Indirection, Protected Variations, Low Coupling y High Cohesion tienen clase, operación y justificación.
4. **El diseño es determinista y testeable.** Reloj, IDs, KYC, OTP, listas, centrales, notificaciones, comprobantes y eventos se inyectan; no hay red, azar ni estado global.
5. **La validación es reproducible.** 125/125, V(G) coincidente por tres métodos y percentiles medidos; las limitaciones externas están declaradas.
6. **La corrección de las dos pruebas de aceptación se hizo con gobierno.** No se relajó ninguna aserción; se eliminó una preparación redundante y se regeneró el manifiesto con aprobación.

### 10.2 Balance del trabajo con el agente

**Pruebas que pasaron a la primera.** En la primera ejecución de la Fase 3
pasaron **123 de 125** casos. Fallaron `CP-CU04-044` y `CP-CU04-045`; tras la
corrección aprobada de la preparación de esas dos pruebas, la suite quedó en
**125/125**. No fue necesario corregir código de producción para esos dos casos.

**Defectos que encontraron las pruebas.** El hallazgo no fue un defecto de
`src/`, sino una contradicción en las pruebas: ambas registraban dos veces el
documento `1000000001` porque `preparar_credito` ya registra al cliente, y eso
chocaba con `CP-CU01-013`, que exige `DocumentoDuplicado`. Las pruebas también
actuaron como red de seguridad para no romper cupo, listas, scoring, mora ni
reversión al construir. En esta ejecución no apareció un defecto de producción
adicional; afirmar lo contrario sería inventar evidencia.

**Qué hizo bien OpenCode.** Implementó los cuatro casos con biblioteca estándar,
respetó las pruebas congeladas, mantuvo la V(G) declarada, conservó el dominio
puro y dejó comentarios GRASP en las operaciones y servicios.

**En qué se equivocó y qué se corrigió.** En la Fase 2 escribió dos pruebas de
aceptación con una preparación redundante que no consideró el contrato de
`preparar_credito`; el error solo se vio al ejecutar. Se eliminó la llamada
redundante, se retiró un import sin uso y se regeneró el manifiesto, con
aprobación y sin relajar aserciones.

**Qué haríamos distinto.** Ejecutar un “dry run” de aceptación contra dobles
mínimos antes de congelar; añadir una comprobación automática de fixtures
duplicados; y revisar por separado las pruebas que preparan datos de las que
verifican el flujo. También conviene escribir en la consigna que ninguna prueba
debe volver a registrar un documento que ya crea un helper.

### 10.3 Recomendaciones

1. **Reemplazar los adaptadores en memoria por adaptadores de producción** para base de datos, KYC, OTP, SMS/WhatsApp, PSE, centrales y SARLAFT, manteniendo los mismos puertos.
2. **Auditar seguridad y cifrado real.** RNF02 exige AES-256 en reposo y TLS 1.3 en tránsito; el entorno académico solo prueba el puerto con un cifrador simulado.
3. **Validar en dispositivos Android 9+ con 2 GB** para RNF04 y ejecutar la sesión de aceptación con usuarios reales.
4. **Definir el proceso de CI de RNF06:** el pipeline debe impedir desplegar cambios de scoring sin la suite de pruebas.
5. **Confirmar con negocio los supuestos `[VALIDAR]`:** puntaje mínimo, fórmula de scoring, umbral de 3 s, inclusividad de RF07/RF08, 80 % de RF09 y distribución de pagos de RF21.
6. **Modelar festivos y días hábiles reales** para el escalamiento T+1; el reloj actual solo avanza días calendario.
7. **Agregar observabilidad y métricas de producción:** latencia real, tasa de rechazo, reintentos de notificación, pagos en conciliación y escalamientos.
8. **Definir la política de retención de 5 años** y el almacenamiento inmutable de la bitácora para RNF05/RNF11.
9. **Mantener `ServicioDesembolso` como componente `[SOPORTE]`** o convertirlo formalmente en caso de uso si el alcance del producto lo requiere.

### 10.4 Limitaciones

- Los umbrales de rendimiento se midieron en memoria y no en infraestructura real.
- El scoring es una fórmula determinista de apoyo, no un modelo validado estadísticamente.
- No se ejecutaron sesiones alfa/beta/aceptación ni se obtuvo aprobación de negocio. Los umbrales de 9/10 clientes y cajera <2 min son criterios definidos, no resultados observados.
- RNF02, RNF04, RNF05, RNF06, RNF09 y RNF11 requieren evidencia externa no obtenida; RNF03 no tiene medición de disponibilidad.

---

## 11. Anexos

### Anexo A — Artefactos

| Artefacto | Ruta |
|---|---|
| Especificación y diseño GRASP | `docs/01_diseno_grasp.md` |
| Diseño de pruebas | `docs/02_diseno_pruebas.md` |
| Reporte de construcción | `docs/03_reporte_fase3.md` |
| Reporte de validación | `docs/04_validacion.md` |
| Bitácora del agente | `docs/05_bitacora_agente.md` |
| Matriz completa | `tests/trazabilidad/matriz_cp.csv` |
| Criterios de aceptación | `tests/acceptance/criterios_aceptacion.md` |
| Manifiesto de congelamiento | `tests/FROZEN.sha256` |
| Diagramas renderizados | `docs/diagramas/*.mmd` y `*.svg` |
| Medición de rendimiento | `tools/medir_rendimiento.py` |

### Anexo B — Comandos

```powershell
# Ejecutar toda la suite
python -m pytest -q

# Verificar el manifiesto vigente
python tools/verificar_congelamiento.py

# Comparar con el congelamiento original y reconocer 183c9ba
python tools/verificar_suite_historica.py

# Probar las herramientas sin modificar la suite histórica
python -m unittest discover -s tools/tests -v

# Solo para aceptar deliberadamente una nueva referencia vigente
python tools/congelar_pruebas.py --update-current

# Medir percentiles
python tools/medir_rendimiento.py

# Regenerar diagramas Mermaid (si se edita el documento)
python tools/extraer_mermaid.py docs/01_diseno_grasp.md docs/diagramas
Get-ChildItem docs/diagramas/*.mmd | ForEach-Object {
    npx -y @mermaid-js/mermaid-cli -i $_.FullName -o ($_.FullName -replace '\.mmd$','.svg')
}
```

### Anexo C — Commits

| Commit | Contenido |
|---|---|
| `03c4fd4` | Congelamiento: solo `tests/`, manifiesto y atributos de línea. |
| `ff4959b` | Documento de diseño de pruebas y utilidades de congelamiento. |
| `bda7482` | Estado rojo esperado de la suite. |
| `a12ac4e` | Implementación de `src/` (dominio, aplicación e infraestructura). |
| `183c9ba` | Corrección de las dos pruebas de aceptación y regeneración del manifiesto. |
| `6fb93a0` | Validación: suite, rendimiento y complejidad ciclomática. |

### Anexo D — Supuestos `[VALIDAR]`

1. RF07 inclusivo: `≤3× ingreso` y `≤$2.000.000`.
2. RF08 mantiene el tope de $2.000.000.
3. Puntaje mínimo 600, parametrizable.
4. Fórmula de scoring determinista y explicable.
5. RF21: un `Pago` para N cuotas con `distribucion_pendiente=True`.
6. CU01: “2 reintentos” = 3 intentos totales.
7. Tasa mensual 2,00 % para fixtures.
8. RNF07: umbral de 3 s.
9. RNF09: alcance parcial en backend.

### Anexo E — Decisiones `[DISEÑO]`

1. Arquitectura en capas con puertos y adaptadores.
2. `PENDIENTE_DOCUMENTOS` y `zona` del cliente.
3. Defensa de cupo en backend además del ajuste en UI.
4. `ServicioDesembolso` como componente `[SOPORTE]`.
5. Repositorios en memoria y composición explícita.
6. Notificación genérica en rechazo por listas.
7. Reintento por canal alterno cuando falla el principal.
8. Comprobante de texto/PDF simple con la biblioteca estándar.
9. Bitácora append-only con `EventoAuditoria` inmutable.
10. Reloj, IDs y externos inyectables.

### Anexo F — Glosario

| Término | Definición |
|---|---|
| CU | Caso de uso. |
| RF / RNF | Requerimiento funcional / no funcional. |
| GRASP | Patrones generales de asignación de responsabilidades. |
| V(G) | Complejidad ciclomática de McCabe. |
| KYC | *Know Your Customer*; validación de identidad. |
| OTP | Código de un solo uso. |
| SARLAFT | Sistema de administración de riesgo de lavado de activos. |
| T+1 | Día hábil siguiente al pago. |
| `[SOPORTE]` | Componente de apoyo que no cuenta como caso de uso. |
| `[VALIDAR]` | Supuesto pendiente de confirmación. |
| `[DISEÑO]` | Decisión propia del diseño. |
