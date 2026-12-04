# Fase 1 — Especificación y diseño GRASP de los cuatro casos de uso

**Curso:** IS714 — Ingeniería del Software I
**Trabajo:** Diseño, construcción y validación de cuatro casos de uso de la plataforma FinTech de microcréditos
**Integrantes:** `[COMPLETAR: nombres y códigos]`
**Docente:** Alejandro Ospina Mejía
**Fecha:** 3 de diciembre de 2026
**Versión:** 1.0 (Fase 1)
**Base normativa:** *Consolidado Caso de Estudio FinTech* (Ciclo 2). Cuando el consolidado y la guía difieren, manda el consolidado, tal como lo declara su introducción.

---

## 0. Control del documento

| Elemento | Contenido |
|---|---|
| Alcance de esta fase | Especificación de los CU01–CU04, DSS principal y alternativo, diagrama de clases, aplicación explícita de GRASP y matriz de trazabilidad. |
| Fuera de alcance | Código de producción, pruebas pytest y resultados de ejecución. Se abordan en las fases 2 a 5. |
| Casos de uso seleccionados | CU01 Registrar cliente, CU02 Solicitar crédito, CU03 Evaluar solicitud, CU04 Pagar cuota. |
| Trazabilidad | Los 26 RF y 11 RNF se relacionan con los CU; la evidencia y validación efectiva se califican por separado en la sección 8. |
| Convenciones | `[VALIDAR]` = decisión pendiente de confirmación con el interesado; `[DISEÑO]` = decisión propia del diseño; `[SOPORTE]` = componente necesario para probar, que no cuenta como caso de uso. |
| Regla de trabajo | Las pruebas se escribirán y congelarán **antes** de construir el código (Fase 2). La fase 3 solo implementará para hacerlas pasar sin modificarlas. |

> **Corrección de orden respecto del plan inicial.** La rúbrica asigna 30 % a “pruebas antes de construir”. Por eso el orden de las fases queda así: Fase 1 diseño; Fase 2 diseño de pruebas y `tests/` congelados; Fase 3 construcción con el agente; Fase 4 validación; Fase 5 informe final. Construir antes de escribir las pruebas invalidaría ese 30 %.

---

## 1. Objetivo y criterio de aceptación de la Fase 1

El objetivo es demostrar que cada caso de uso tiene:

1. Una especificación trazable a RF y RNF del consolidado.
2. Un DSS principal y al menos un DSS alternativo, en Mermaid válido.
3. Un diagrama de clases de participación con dominio, controlador, servicios y puertos.
4. Una tabla que indique, para cada responsabilidad, qué patrón GRASP se aplicó, en qué clase y operación, y por qué.
5. Una matriz de trazabilidad CU → RF/RNF → clase → operación → prueba prevista.
6. Decisiones de diseño que hagan el sistema determinista y comprobable con pytest y dobles de prueba.

**Criterio de aceptación:** los seis puntos anteriores están completos, los diagramas renderizan y no hay requerimientos inventados sin marca `[VALIDAR]` o `[DISEÑO]`.

---

## 2. Decisiones transversales de arquitectura

### 2.1 Estilo arquitectónico

Se usa una arquitectura en capas con puertos y adaptadores (variante de arquitectura hexagonal), adaptada al tamaño del trabajo:

```text
src/
  domain/          Entidades, value objects, políticas y servicios de dominio puros.
  application/     Casos de uso, controladores, DTO y puertos de repositorio/servicios externos.
  infrastructure/  Adaptadores: reloj, repositorios en memoria, KYC, OTP, listas,
                   centrales, notificaciones, comprobantes, bitácora y bus de eventos.
tests/
  unit/            Reglas de dominio aisladas.
  component/       Servicio + repositorios en memoria + dobles de puertos.
  system/          Controlador + sistema completo en memoria.
  performance/     Arnés de carga y percentiles.
  acceptance/      Criterios de aceptación documentados y, cuando sea posible, automatizados.
```

Regla de dependencia: `infrastructure → application → domain`. El dominio no importa application ni infrastructure. La aplicación depende de puertos, nunca de adaptadores concretos. La infraestructura implementa los puertos. Un *composition root* (`infrastructure/composicion.py`) arma el sistema y es el único lugar que conoce las implementaciones concretas.

### 2.2 Puertos y adaptadores

| Puerto | Responsabilidad | Adaptador de producción | Doble de prueba | Requerimientos |
|---|---|---|---|---|
| `Reloj` | Hora actual | `RelojSistema` | `RelojFijo` con `avanzar()` | RF06, RF15, RF25, RF26, RNF01 |
| `ServicioOTP` | Enviar y validar códigos de 6 dígitos | Pasarela SMS | `ServicioOTPEnMemoria` | CU01, RF16 |
| `ProveedorKYC` | Validar documento y selfie | Proveedor KYC | `ProveedorKYCStub` configurable | RF01 |
| `CompresorImagenes` | Comprimir a ≤300 KB | Compresor del dispositivo/servidor | `CompresorImagenesStub` | RNF08 |
| `Cifrador` | Cifrar en tránsito/reposo | AES-256/TLS | `CifradorSimulado` | RNF02 |
| `ConsultorListasRestrictivas` | Consultar SARLAFT | Proveedor SaaS | `ConsultorListasStub` | RF04 |
| `ConsultorCentralRiesgo` | Consultar centrales | Central de riesgo | `ConsultorCentralStub` con timeout | RF10 |
| `Notificador` | SMS, correo, WhatsApp, comprobante | Pasarela multicanal | `NotificadorEnMemoria` | RF03, RF22, RNF10 |
| `GeneradorComprobante` | Generar comprobante PDF | Generador PDF | `GeneradorComprobanteFake` | RF22 |
| `GeneradorId` | IDs únicos de solicitud, crédito y pago | UUID | `GeneradorIdSecuencial` | RF19, RNF11 |
| `PublicadorEventos` | Desacoplar CU02 de CU03 y CU04 de cobranza | Bus | `BusEventosEnMemoria` | CU02, CU04 |
| `BitacoraAuditoria` | Registro append-only | Almacén inmutable | `BitacoraEnMemoria` | RF11, RNF05, RNF11 |
| `RepositorioClientes` | Persistir clientes | Base de datos | `RepositorioClientesMemoria` | CU01, CU02, CU04 |
| `RepositorioSolicitudes` | Persistir solicitudes | Base de datos | `RepositorioSolicitudesMemoria` | CU02, CU03 |
| `RepositorioCreditos` | Persistir créditos y cuotas | Base de datos | `RepositorioCreditosMemoria` | CU02, CU03, CU04 |
| `RepositorioPagos` | Persistir pagos | Base de datos | `RepositorioPagosMemoria` | CU04 |

### 2.3 Decisiones de testabilidad

1. **Tiempo inyectado.** Ninguna regla llama `datetime.now()` directamente. El `Reloj` se inyecta y los tests usan `RelojFijo`. Esto permite probar los 72 h del borrador, los 3 minutos del OTP, los 3 y 7 días de mora, el T+1 y la escalación por demora sin esperar.
2. **IDs deterministas.** `GeneradorIdSecuencial` produce `SOL-0001`, `CRE-0001`, `PAG-0001`. Así las aserciones no dependen de UUID.
3. **Servicios externos simulables.** KYC, OTP, listas, centrales, SMS, comprobantes y cifrado están detrás de puertos. Cada doble permite configurar éxito, fallo, timeout o excepción.
4. **Repositorios en memoria como Pure Fabrication.** No son clases del dominio; existen para aislar la persistencia y permitir pruebas rápidas y repetibles.
5. **Bitácora append-only.** `EventoAuditoria` es inmutable (`frozen=True`); `BitacoraEnMemoria.listar()` devuelve una tupla, no la lista interna. No existe operación de modificación ni borrado.
6. **Eventos observables.** `BusEventosEnMemoria` guarda los eventos publicados; los tests de componente verifican que CU02 publica `SolicitudEnviada` y que CU04 publica `PagoRegistrado`.
7. **Controladores delgados.** El controlador solo recibe la operación del sistema, valida forma básica y delega. La lógica vive en dominio y servicios de aplicación.
8. **Sin estado global.** Todo se construye en `composicion.py` y se inyecta. Dos tests pueden crear sistemas independientes en el mismo proceso.

### 2.4 Nomenclatura y estilo

- Clases y métodos en español sin tildes en los identificadores (`Credito`, `Evaluacion`, `Pago`, `respeta_limite`). Los textos, docstrings y mensajes sí llevan tildes.
- Dinero con `Decimal`, nunca `float`. Redondeo `ROUND_HALF_UP` a dos decimales.
- Fechas con `datetime`/`date` en UTC y conscientes de zona (`timezone.utc`) para evitar ambigüedad.
- Enumeraciones para estados; no cadenas mágicas.
- Excepciones de dominio con nombre de negocio (`MontoExcedeCupo`, `CreditoActivoBloquea`, `PagoNoEnConciliacion`), no `Exception` genérica.

### 2.5 Componente de apoyo: desembolso `[SOPORTE]`

El catálogo del consolidado no incluye un caso de uso “Desembolsar”; la guía lo menciona como uno de los cuatro casos de uso del trabajo. La selección aprobada usa CU01–CU04, así que el desembolso no se cuenta como quinto caso de uso ni como requerimiento nuevo. Sin embargo, CU04 exige un crédito activo con cuotas pendientes. Para que las pruebas de sistema puedan llegar a ese estado, el diseño incluye un componente interno:

- `ServicioDesembolso.desembolsar(numero_solicitud)`: exige `Solicitud.estado == APROBADA`, llama a `Solicitud.otorgar_credito(tasa_mensual, fecha_desembolso)`, persiste el `Credito` y cambia la solicitud a `DESEMBOLSADA`.
- `Solicitud.otorgar_credito` aplica **Creator**: la solicitud origina el crédito.
- `Credito` aplica **Creator**: el crédito compone sus `Cuota` a partir de `CalculadoraAmortizacion`.

Este servicio se prueba como preparación de integración de CU04 y no se presenta como un caso de uso del trabajo. Su existencia se marca `[SOPORTE]` en el código y en el informe.

---

## 3. Modelo de dominio

### 3.1 Diagrama de clases del dominio

```mermaid
classDiagram
    direction LR

    class Cliente {
        +numero_documento : str
        +nombre_completo : str
        +celular : str
        +correo : str
        +ingreso_mensual : Decimal
        +zona : str
        +estado : EstadoCliente
        +intentos_kyc : int
        +celular_verificado : bool
        +fecha_autorizacion : datetime
        +historial_positivo : bool
        +autorizar_tratamiento(fecha, version)
        +registrar_intento_kyc(exitoso)
        +esta_validado() bool
        +crear_solicitud(monto, plazo, autorizacion, politica) Solicitud
        +actualizar_datos_laborales(ingreso, ocupacion)
        +calcular_monto_maximo(politica) Decimal
    }

    class Solicitud {
        +numero : str
        +monto : Decimal
        +plazo_meses : int
        +fecha_envio : datetime
        +estado : EstadoSolicitud
        +autorizacion_centrales : bool
        +asesor_id : str
        +respeta_limite() bool
        +monto_maximo_autorizado() Decimal
        +marcar_enviada(fecha)
        +marcar_en_evaluacion()
        +aprobar(evaluacion, fecha)
        +rechazar(evaluacion, fecha)
        +marcar_revision_manual(analista)
        +registrar_evaluacion(puntaje, decision, motivo, fecha) Evaluacion
        +otorgar_credito(tasa, fecha) Credito
        +esta_pendiente() bool
    }

    class Evaluacion {
        +puntaje : int
        +decision : DecisionEvaluacion
        +motivo_rechazo : str
        +fecha_decision : datetime
        +origen : str
    }

    class Credito {
        +numero : str
        +monto_aprobado : Decimal
        +tasa_mensual : Decimal
        +fecha_desembolso : date
        +estado : EstadoCredito
        +saldo_pendiente : Decimal
        +capital_amortizado : Decimal
        +porcentaje_pagado() Decimal
        +alcanza_porcentaje_pagado(umbral) bool
        +esta_activo() bool
        +cuotas_pendientes() list~Cuota~
        +siguiente_cuota() Cuota
    }

    class Cuota {
        +numero : int
        +valor : Decimal
        +abono_capital : Decimal
        +fecha_vencimiento : date
        +estado : EstadoCuota
        +valor_pendiente() Decimal
        +dias_atraso(fecha) int
        +marcar_en_verificacion()
        +marcar_pagada()
        +marcar_atrasada()
        +marcar_en_cobranza()
        +marcar_pago_rechazado()
        +revertir_a_atrasada()
    }

    class Pago {
        +id_transaccion : str
        +monto_pagado : Decimal
        +fecha_pago : datetime
        +canal : CanalRecaudo
        +estado : EstadoConciliacion
        +distribucion_pendiente : bool
        +escalado : bool
        +total_cuotas() Decimal
        +esta_en_conciliacion() bool
        +confirmar()
        +rechazar(motivo)
        +revertir_cuotas()
    }

    class PoliticaCupo {
        <<interface>>
        +multiplicador() int
        +tope_absoluto() Decimal
        +limite_por_ingreso(ingreso) Decimal
    }
    class CupoEstandar
    class CupoHistorialPositivo

    class CalculadoraAmortizacion {
        +calcular_cuota(monto, tasa, plazo) Decimal
        +generar_cuotas(monto, tasa, plazo, fecha) list~Cuota~
    }
    class MotorScoring {
        +calcular(cliente, solicitud, reporte) int
    }
    class EvaluadorRiesgo {
        +decidir(solicitud, listas, reporte, central_disponible) ResultadoDecision
    }
    class SimuladorCredito {
        +simular(monto, plazo, cliente, politica) SimulacionCredito
    }
    class Configuracion {
        +tope_monto : Decimal
        +puntaje_minimo : int
        +tasa_mensual : Decimal
        +umbral_pagado : Decimal
        +horas_borrador : int
        +max_intentos_kyc : int
        +dias_conciliacion : int
    }

    Cliente "1" --> "0..*" Solicitud : realiza
    Solicitud "1" --> "0..1" Evaluacion : registra
    Solicitud "1" --> "0..1" Credito : origina
    Credito "1" *-- "1..*" Cuota : compone
    Pago "0..*" --> "1..*" Cuota : aplica
    CupoEstandar ..|> PoliticaCupo
    CupoHistorialPositivo ..|> PoliticaCupo
    Solicitud --> PoliticaCupo : usa
    SimuladorCredito --> CalculadoraAmortizacion
    EvaluadorRiesgo --> MotorScoring
    EvaluadorRiesgo --> Configuracion
```

### 3.2 Diccionario de clases del dominio

| Clase | Rol | Atributos y reglas principales | Fuente |
|---|---|---|---|
| `Cliente` | Persona natural que solicita y gestiona microcréditos. | Documento único, nombre, celular verificado, correo, ingreso mensual, zona, autorización Ley 1581, estado KYC, intentos KYC, historial positivo. | Diccionario del consolidado; RF01, RF07, RF08, RF09, RF14, RF16. |
| `Solicitud` | Petición formal de financiamiento. | Número, monto, plazo, fecha de envío, estado, autorización de centrales, asesor, evaluación, crédito. | Diccionario; CU02. |
| `Evaluacion` | Registro de la decisión del motor o del analista. | Puntaje 0–1000, decisión, motivo de rechazo obligatorio si rechaza, fecha, origen. | Diccionario; RF02, RF11. |
| `Credito` | Obligación creada tras la aprobación y el desembolso. | Número, monto aprobado (capital original), tasa mensual, fecha de desembolso, estado, cuotas y capital amortizado. | Diccionario; CU03, CU04, RF09. |
| `Cuota` | Obligación periódica de la tabla de amortización. | Número, valor total, abono a capital, vencimiento, estado; valor pendiente y días de atraso. En cuotas construidas sin desglose, `abono_capital` toma el valor total; `CalculadoraAmortizacion` siempre informa el componente explícitamente. | Diccionario; RF06, RF09, RF18, RF25. |
| `Pago` | Registro del abono monetario en cualquier canal. | ID único, monto, fecha, canal, estado de conciliación, cuotas aplicadas, distribución pendiente, escalado. | Diccionario; RF17–RF26. |
| `PoliticaCupo` | Política variable de cupo (Strategy). | Multiplicador, tope absoluto y límite por ingreso. | RF07, RF08. |
| `CupoEstandar` | Política base. | 3 × ingreso, tope $2.000.000. | RF07. |
| `CupoHistorialPositivo` | Política para buen historial. | 4 × ingreso, mismo tope. | RF08 `[VALIDAR]`. |
| `CalculadoraAmortizacion` | Servicio de dominio puro. | Cuota francesa, total, tabla de cuotas y fechas. | CU02, CU04 `[VALIDAR tasa]`. |
| `MotorScoring` | Servicio de dominio puro. | Puntaje 0–1000 a partir de ingreso, carga, mora e historial. | RF02 `[VALIDAR fórmula]`. |
| `EvaluadorRiesgo` | Servicio de dominio puro. | Decide aprobar, rechazar o enviar a revisión con tres decisiones. | RF02, RF04, RF10. |
| `SimuladorCredito` | Servicio de dominio/aplicación. | Cuota, total y explicación de la tasa. | RF12, RF13. |
| `Configuracion` | Value object de parámetros. | Topes, tasas, umbrales, plazos y tiempos. | RNF y políticas. |

### 3.3 Invariantes del dominio

1. `Cliente.numero_documento` es único en el repositorio.
2. Un cliente solo puede crear solicitudes si su estado es `VALIDADA`; si está `EN_REVISION_MANUAL`, no puede continuar por el flujo automático.
3. `Solicitud.monto > 0`, `plazo_meses` entre 1 y 36 `[VALIDAR]`, y `autorizacion_centrales` obligatoria para enviar.
4. Una solicitud aprobada origina como máximo un crédito; un crédito tiene al menos una cuota.
5. `Evaluacion.puntaje` está en [0, 1000]; si la decisión es `RECHAZADA`, `motivo_rechazo` no puede ser vacío.
6. `Credito.saldo_pendiente` es la suma de `Cuota.valor_pendiente()` de sus cuotas.
7. `Credito.capital_amortizado` es la suma de `Cuota.abono_capital` para cuotas en estado `PAGADA`; `porcentaje_pagado()` = `capital_amortizado / monto_aprobado`. RF09 permite solicitar cuando el capital amortizado alcanza al menos el 80 % del capital original, sin redondear para decidir la elegibilidad.
8. `Pago.monto_pagado > 0` y se aplica al menos a una cuota del mismo crédito.
9. Un pago con dos o más cuotas queda con `distribucion_pendiente = True` hasta que Tesorería defina la regla `[VALIDAR]`.
10. `Pago.confirmar()` solo es válido desde `EN_CONCILIACION` y si `monto_pagado >= total_cuotas()`.
11. `Cuota.valor_pendiente()` devuelve 0 si está `PAGADA`; en `EN_VERIFICACION` sigue devolviendo el valor, porque el saldo solo se actualiza al confirmar la conciliación.
12. La bitácora es append-only: no se actualiza ni se elimina un evento.

### 3.4 Máquinas de estado relevantes

**Solicitud**

| Estado actual | Evento / guarda | Estado siguiente |
|---|---|---|
| `BORRADOR` | `guardar_borrador`; vigencia 72 h | `BORRADOR` o `PENDIENTE_DOCUMENTOS` |
| `BORRADOR` / `PENDIENTE_DOCUMENTOS` | `enviar_solicitud` con cupo, consentimiento y OTP si es asistida | `ENVIADA` |
| `ENVIADA` | `evaluar` | `EN_EVALUACION` |
| `EN_EVALUACION` | listas limpias, central responde, puntaje ≥ mínimo | `APROBADA` |
| `EN_EVALUACION` | listas limpias, central responde, puntaje < mínimo | `RECHAZADA` |
| `EN_EVALUACION` | lista con coincidencia | `RECHAZADA` |
| `EN_EVALUACION` | timeout de central | `EN_REVISION_MANUAL` |
| `APROBADA` | `desembolsar` `[SOPORTE]` | `DESEMBOLSADA` |
| `EN_REVISION_MANUAL` | decisión del analista | `APROBADA` / `RECHAZADA` |

**Cuota**

| Estado actual | Evento / guarda | Estado siguiente |
|---|---|---|
| `VIGENTE` | llega la fecha límite sin pago | `ATRASADA` |
| `VIGENTE` / `ATRASADA` / `EN_COBRANZA` | pago registrado con monto suficiente | `EN_VERIFICACION` |
| `ATRASADA` | 7 días de atraso | `EN_COBRANZA` |
| `EN_VERIFICACION` | conciliación exitosa | `PAGADA` |
| `EN_VERIFICACION` | conciliación fallida | `PAGO_RECHAZADO` |
| `PAGO_RECHAZADO` | reversión autorizada por Cobranzas | `ATRASADA` |

**Pago**

| Estado actual | Evento / guarda | Estado siguiente |
|---|---|---|
| `EN_CONCILIACION` | `confirmar()` con fondos suficientes | `CONFIRMADO` |
| `EN_CONCILIACION` | `rechazar(motivo)` | `RECHAZADO` |
| `EN_CONCILIACION` | pasa un día hábil sin conciliar | `EN_CONCILIACION` con `escalado = True` |
| `RECHAZADO` | `revertir_cuotas()` | `RECHAZADO` (las cuotas vuelven a `ATRASADA`) |

---

## 4. CU01 — Registrar cliente

### 4.1 Especificación

| Elemento | Contenido |
|---|---|
| Caso de uso | CU01 Registrar cliente. |
| Actor principal | Cliente solicitante. |
| Precondiciones | App instalada en Android 9.0+ (RNF04) y con conexión. |
| Postcondición de éxito | `Cliente` persistido en estado `VALIDADA`, celular verificado, autorización Ley 1581 registrada y evidencia KYC validada. |
| Postcondición de fallo | El cliente queda `PENDIENTE` con intentos acumulados, o `EN_REVISION_MANUAL` tras el tercer fallo biométrico. |
| RF | RF01 (KYC), RF14 (autorización de datos). |
| RNF | RNF02 (cifrado), RNF04 (Android), RNF08 (compresión ≤300 KB). |
| Fuentes | CU01 del consolidado; ENT03; PROT01; RNF02, RNF04, RNF08. |

**Escenario principal**

1. El cliente selecciona “Crear cuenta”.
2. Ingresa celular y correo, y acepta la autorización de tratamiento de datos (RF14).
3. El sistema envía un código de 6 dígitos por SMS.
4. El cliente digita el código; el sistema valida la línea.
5. El cliente captura cédula por ambas caras y una selfie.
6. El sistema comprime las imágenes a ≤300 KB (RNF08), las transmite cifradas (RNF02) y valida la identidad con el proveedor KYC (RF01).
7. El sistema registra la cuenta en estado `VALIDADA`.

**Extensiones**

- 4a. Código incorrecto o expirado (3 minutos): se permite solicitar un nuevo código.
- 6a. Falla biométrica: se notifica y se permiten hasta dos reintentos; al tercer fallo se pasa a revisión manual.
- 6b. Imagen que supera 300 KB después de comprimir: se rechaza el intento y se pide una nueva captura.
- 6c. Documento ya registrado y validado: se rechaza el duplicado.

### 4.2 DSS principal

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant APP as :AppMicrocreditos
    participant SMS as :ServicioSMS
    participant KYC as :ProveedorKYC

    C->>APP: solicitarCodigo(celular, correo)
    APP->>SMS: enviarCodigo(celular)
    SMS-->>C: codigo de 6 digitos
    C->>APP: verificarCodigo(codigo)
    alt codigo valido
        APP-->>C: codigoValidado
        C->>APP: capturarDocumento(frente, reverso, selfie)
        C->>APP: registrarCliente(datos, imagenes)
        Note over APP: comprime a 300 KB y cifra (RNF08, RNF02)
        APP->>KYC: validarIdentidad(documento, imagenes)
        KYC-->>APP: identidadValida
        APP-->>C: clienteValidado
    else codigo invalido o expirado
        APP-->>C: solicitarNuevoCodigo
    end
```

### 4.3 DSS alternativo — fallo biométrico y revisión manual

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant APP as :AppMicrocreditos
    participant KYC as :ProveedorKYC

    Note over C,APP: OTP ya validado. Aplica la extension 7a del CU01
    Note over C,APP: Intento 1 de validacion biometrica
    C->>APP: registrarCliente(datos, imagenes)
    APP->>KYC: validarIdentidad(documento, imagenes)
    KYC-->>APP: identidadNoValida
    APP-->>C: reintentoHabilitado(quedan 2)

    Note over C,APP: Intento 2
    C->>APP: registrarCliente(datos, imagenes)
    APP->>KYC: validarIdentidad(documento, imagenes)
    KYC-->>APP: identidadNoValida
    APP-->>C: reintentoHabilitado(queda 1)

    Note over C,APP: Intento 3
    C->>APP: registrarCliente(datos, imagenes)
    APP->>KYC: validarIdentidad(documento, imagenes)
    KYC-->>APP: identidadNoValida
    APP-->>C: casoEnRevisionManual
```

### 4.4 Realización interna: mensajes del DSS → clases

| Mensaje del DSS | Operación del controlador | Servicio | Dominio | Puertos |
|---|---|---|---|---|
| `solicitarCodigo` | `ControladorRegistrarCliente.solicitar_codigo` | `ServicioRegistroCliente.solicitar_codigo` | — | `ServicioOTP`, `Notificador` |
| `verificarCodigo` | `verificar_codigo` | `verificar_codigo` | — | `ServicioOTP`, `Reloj` |
| `registrarCliente` | `registrar` | `registrar` | `Cliente.autorizar_tratamiento`, `Cliente.registrar_intento_kyc` | `CompresorImagenes`, `Cifrador`, `ProveedorKYC`, `RepositorioClientes`, `BitacoraAuditoria` |
| `clienteValidado` | respuesta | — | `Cliente.estado = VALIDADA` | `RepositorioClientes` |
| `reintentoHabilitado` | excepción `KYCRechazado` | — | `Cliente.intentos_kyc` | `BitacoraAuditoria` |
| `casoEnRevisionManual` | excepción `KYCEnRevisionManual` | — | `Cliente.estado = EN_REVISION_MANUAL` | `BitacoraAuditoria` |

### 4.5 Diagrama de clases de participación

```mermaid
classDiagram
    direction LR

    class ControladorRegistrarCliente {
        +solicitar_codigo(celular, correo, autorizacion)
        +verificar_codigo(celular, codigo) bool
        +registrar(datos, imagenes, codigo) Cliente
    }

    class ServicioRegistroCliente {
        +solicitar_codigo(celular, correo, autorizacion)
        +verificar_codigo(celular, codigo) bool
        +registrar(datos, imagenes, codigo) Cliente
    }

    class Cliente {
        +numero_documento : str
        +estado : EstadoCliente
        +intentos_kyc : int
        +registrar_intento_kyc(exitoso)
        +esta_validado() bool
    }

    class DatosRegistroCliente {
        +numero_documento : str
        +nombre_completo : str
        +celular : str
        +correo : str
        +ingreso_mensual : Decimal
        +zona : str
        +autorizacion_datos : bool
        +version_politica : str
    }

    class ImagenesKYC {
        +frente : bytes
        +reverso : bytes
        +selfie : bytes
    }

    class ProveedorKYC {
        <<interface>>
        +validar(documento, imagenes) ResultadoKYC
    }

    class ServicioOTP {
        <<interface>>
        +enviar(celular)
        +validar(celular, codigo) bool
    }

    class CompresorImagenes {
        <<interface>>
        +comprimir(imagen) bytes
    }

    class RepositorioClientes {
        <<interface>>
        +guardar(cliente)
        +buscar_por_documento(documento) Cliente
    }

    class BitacoraAuditoria {
        <<interface>>
        +registrar(evento)
    }

    class Reloj {
        <<interface>>
        +ahora() datetime
    }

    ControladorRegistrarCliente --> ServicioRegistroCliente
    ServicioRegistroCliente --> Cliente : crea
    ServicioRegistroCliente --> ProveedorKYC
    ServicioRegistroCliente --> ServicioOTP
    ServicioRegistroCliente --> CompresorImagenes
    ServicioRegistroCliente --> RepositorioClientes
    ServicioRegistroCliente --> BitacoraAuditoria
    ServicioRegistroCliente --> Reloj
    ServicioRegistroCliente ..> DatosRegistroCliente
    ServicioRegistroCliente ..> ImagenesKYC
```

### 4.6 Aplicación de GRASP en CU01

| Patrón | Clase y operación | Decisión de diseño | Por qué | Alternativa descartada |
|---|---|---|---|---|
| **Controller** | `ControladorRegistrarCliente.solicitar_codigo`, `verificar_codigo`, `registrar` | Recibe los eventos del sistema del CU01 y delega en el servicio. | Mantiene la interfaz separada de la lógica; el mismo controlador sirve a la app y a las pruebas de sistema. | La UI llamando directamente a `ServicioRegistroCliente` o al dominio. |
| **Creator** | `ServicioRegistroCliente.registrar` crea `Cliente` | El servicio tiene los datos iniciales, registra al cliente y conoce su ciclo de validación. | Es el experto en el momento de creación y evita que la UI construya entidades. | `Cliente` creado por la UI con un constructor público. |
| **Information Expert** | `Cliente.registrar_intento_kyc`, `Cliente.esta_validado` | El cliente cuenta sus intentos y decide si pasa a revisión manual. | La información (estado e intentos) está en `Cliente`; nadie más debería duplicarla. | Llevar el contador en el servicio o en la sesión. |
| **Polymorphism** | `ProveedorKYC` con adaptadores real, stub y revisión manual | La validación de identidad se asigna a una interfaz polimórfica. | Permite cambiar de proveedor y simular respuestas sin tocar el caso de uso. | `if proveedor == "truora"` dentro del servicio. |
| **Pure Fabrication** | `RepositorioClientes`, `ServicioOTP`, `CompresorImagenes`, `Cifrador` | Se inventan clases de servicio para persistencia, OTP, compresión y cifrado. | No son conceptos del negocio; aíslan infraestructura y hacen el dominio testeable. | Poner SQL, HTTP y compresión dentro de `Cliente`. |
| **Indirection** | `ProveedorKYC`, `ServicioOTP`, `Notificador` | El servicio depende de puertos, no de proveedores concretos. | Reduce el acoplamiento y permite inyectar dobles en pruebas. | Llamadas directas a SDKs desde el servicio. |
| **Protected Variations** | `ProveedorKYC`, `Cifrador`, `CompresorImagenes`, `Reloj` | Se protegen los puntos que varían: proveedor KYC, algoritmo de cifrado, compresor y tiempo. | Los cambios de proveedor o de reloj no afectan las reglas del CU01. | Constantes y llamadas globales. |
| **Low Coupling** | `ControladorRegistrarCliente → ServicioRegistroCliente` | El controlador conoce una sola fachada. | Menos dependencias que si conociera repositorios, KYC, OTP y bitácora. | Controlador que orquesta todos los colaboradores. |
| **High Cohesion** | `ServicioRegistroCliente` | Agrupa solo registro, OTP y KYC. | Una razón para cambiar: el proceso de alta. La notificación y el cifrado quedan en sus puertos. | Un “servicio cliente” que también solicite créditos y pague cuotas. |

### 4.7 Ganchos de prueba del CU01

| Nivel | Qué se probará | Operación observable | Requerimiento |
|---|---|---|---|
| Unidad | 1.º y 2.º fallo dejan `PENDIENTE`; 3.º pasa a `EN_REVISION_MANUAL`. | `Cliente.registrar_intento_kyc(False)` | RF01 |
| Unidad | Sin autorización de datos no se registra. | `Cliente.autorizar_tratamiento` | RF14 |
| Componente | OTP inválido, expirado o reenvío. | `ServicioRegistroCliente.verificar_codigo` | CU01 |
| Componente | Imagen >300 KB después de comprimir. | `ServicioRegistroCliente.registrar` | RNF08 |
| Componente | KYC falla 3 veces y no se crea cliente validado. | `ServicioRegistroCliente.registrar` | RF01 |
| Sistema | Alta completa por el controlador. | `ControladorRegistrarCliente.registrar` | CU01, RF14 |
| Sistema | Documento duplicado. | `ControladorRegistrarCliente.registrar` | CU01 |

**IDs reservados:** `CP-CU01-001` a `CP-CU01-015`. La asignación definitiva se hace en la Fase 2.

### 4.8 Supuestos del CU01

- `[VALIDAR con cumplimiento]` “Hasta 2 reintentos” significa 2 reintentos después del primer fallo, es decir, 3 intentos en total.
- `[DISEÑO]` El `Cliente` se crea en estado `PENDIENTE` antes de la validación KYC y se persiste para acumular intentos entre llamadas.
- `[DISEÑO]` El cifrado y la compresión son responsabilidad de adaptadores; el servicio solo verifica el tamaño máximo y delega. RNF02 se verifica por inspección del adaptador y prueba de componente del puerto.
- `[VALIDAR con cumplimiento]` La autorización de datos se guarda con fecha, versión de política y aceptación explícita.

---

## 5. CU02 — Solicitar crédito

### 5.1 Especificación

| Elemento | Contenido |
|---|---|
| Caso de uso | CU02 Solicitar crédito. |
| Actor principal | Cliente solicitante o asesor comercial en modo asistido. |
| Precondiciones | Cliente registrado y validado por CU01. |
| Postcondición de éxito | `Solicitud` persistida en estado `ENVIADA`, con monto dentro del cupo, consentimiento de centrales y, si es asistida, OTP validado. |
| Postcondición de fallo | No se crea la solicitud, o queda en `BORRADOR`/`PENDIENTE_DOCUMENTOS` con vigencia de 72 h. |
| RF | RF05 (panel del asesor, prueba extra), RF07, RF08, RF09, RF12, RF13, RF15, RF16. |
| RNF | RNF09 (persistencia de borradores; alcance parcial en backend). |
| Fuentes | CU02 del consolidado; ENT02; PROT01; OBS01; R01. |

**Escenario principal**

1. El cliente abre “Solicitar crédito”.
2. El sistema muestra el simulador de monto y plazo.
3. El cliente elige monto y número de cuotas.
4. El sistema valida el cupo: 3 × ingreso con tope $2.000.000 (RF07) o 4 × ingreso para historial positivo (RF08).
5. El sistema muestra cuota mensual y total a pagar con igual destaque (RF12), y la explicación de la tasa (RF13).
6. El cliente confirma, ingresa ingreso y ocupación, y acepta la consulta en centrales.
7. El cliente envía la solicitud.
8. El sistema la guarda en estado `ENVIADA` y publica el evento para iniciar CU03.

**Extensiones**

- 1a. Crédito activo con menos del 80 % pagado: se bloquea la solicitud (RF09).
- 3a. Monto superior al cupo: el simulador ajusta al máximo autorizado y notifica (extensión 4a del CU02).
- 6a. Diligenciamiento por asesor: se exige OTP al celular del titular (RF16).
- 6b. El cliente abandona: el borrador se conserva 72 h (RF15).
- 7a. El asesor consulta su panel: solo ve solicitudes pendientes de su zona (RF05, prueba extra).

### 5.2 DSS principal

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant APP as :AppMicrocreditos
    participant SMS as :ServicioSMS

    C->>APP: simularCredito(monto, plazo)
    alt monto dentro del cupo
        APP-->>C: cuotaYTotalAPagar(cuota, total, tasaEA)
    else monto sobre el cupo
        APP-->>C: ajustarAMontoMaximoAutorizado(montoMaximo)
    end
    C->>APP: ingresarDatosEIngreso(ingresoMensual, ocupacion)
    C->>APP: autorizarTratamientoDatosYConsultas(consentimiento)
    opt diligenciamiento asistido por asesor (RF16)
        APP->>SMS: enviarCodigoVerificacion(celular)
        SMS-->>C: codigo OTP
        C->>APP: ingresarCodigoOTP(codigo)
    end
    C->>APP: enviarSolicitud()
    APP-->>C: solicitudRegistradaEnviada
```

### 5.3 DSS alternativo — bloqueo por crédito activo (RF09)

```mermaid
sequenceDiagram
    autonumber
    actor C as Cliente
    participant APP as :AppMicrocreditos

    C->>APP: solicitarCredito(monto, plazo)
    APP->>APP: consultarCreditosActivos(documento)
    alt credito activo con saldo pagado menor al 80 por ciento
        APP-->>C: solicitudBloqueada(motivo)
        Note over C,APP: RF09: no se crea la solicitud
    else sin credito activo o pagado al menos 80 por ciento
        APP-->>C: simulacionHabilitada
    end
```

### 5.4 Realización interna: mensajes del DSS → clases

| Mensaje del DSS | Operación del controlador | Servicio | Dominio | Puertos |
|---|---|---|---|---|
| `simularCredito` | `ControladorSolicitarCredito.simular` | `ServicioSolicitudCredito.simular` | `Cliente.calcular_monto_maximo`, `SimuladorCredito.simular` | `Reloj` |
| `ingresarDatosEIngreso` | La UI acumula; `registrar` recibe `ingreso` y `ocupacion` | `ServicioSolicitudCredito.registrar` | `Cliente.actualizar_datos_laborales` | `RepositorioClientes` |
| `autorizarTratamientoDatosYConsultas` | La UI acumula; `registrar` recibe `autorizacion` | `ServicioSolicitudCredito.registrar` | `Solicitud.autorizacion_centrales` | `RepositorioSolicitudes` |
| `ingresarCodigoOTP` | La UI acumula; `registrar` recibe `otp` | `ServicioSolicitudCredito.registrar` | — | `ServicioOTP` |
| `enviarSolicitud` | `registrar` | `ServicioSolicitudCredito.registrar` | `Solicitud.marcar_enviada`, `Solicitud.respeta_limite` | `RepositorioSolicitudes`, `RepositorioCreditos`, `PublicadorEventos` |
| `solicitudBloqueada` | excepción `CreditoActivoBloquea` | verificación RF09 | `Credito.porcentaje_pagado` | `RepositorioCreditos` |
| `panel(asesor, zona)` | `ControladorSolicitarCredito.panel` | `ServicioPanelAsesor.solicitudes_pendientes` | `Solicitud.esta_pendiente` | `RepositorioSolicitudes` |

> `[DISEÑO]` El comando `registrar` consolida los pasos 6 y 7 del CU02 en una sola operación idempotente. La app puede guardar un borrador (RF15) antes de enviar; el backend no escribe una solicitud `ENVIADA` hasta que el comando llega completo y validado.

### 5.5 Diagrama de clases de participación

```mermaid
classDiagram
    direction LR

    class ControladorSolicitarCredito {
        +simular(documento, monto, plazo) SimulacionCredito
        +registrar(documento, monto, plazo, ingreso, ocupacion, autorizacion, asesor, otp) Solicitud
        +guardar_borrador(documento, monto, plazo, ingreso, ocupacion) Solicitud
        +recuperar_borrador(documento) Solicitud
        +panel(asesor, zona) list~Solicitud~
    }

    class ServicioSolicitudCredito {
        +simular(documento, monto, plazo) SimulacionCredito
        +registrar(documento, monto, plazo, ingreso, ocupacion, autorizacion, asesor, otp) Solicitud
        +guardar_borrador(documento, monto, plazo, ingreso, ocupacion) Solicitud
        +recuperar_borrador(documento) Solicitud
    }

    class ServicioPanelAsesor {
        +solicitudes_pendientes(asesor, zona) list~Solicitud~
    }

    class Cliente {
        +ingreso_mensual : Decimal
        +historial_positivo : bool
        +crear_solicitud(monto, plazo, autorizacion, politica) Solicitud
        +calcular_monto_maximo(politica) Decimal
    }

    class Solicitud {
        +monto : Decimal
        +plazo_meses : int
        +estado : EstadoSolicitud
        +respeta_limite() bool
        +monto_maximo_autorizado() Decimal
        +esta_pendiente() bool
    }

    class PoliticaCupo {
        <<interface>>
        +multiplicador() int
        +tope_absoluto() Decimal
        +limite_por_ingreso(ingreso) Decimal
    }

    class CupoEstandar
    class CupoHistorialPositivo

    class SimuladorCredito {
        +simular(monto, plazo, cliente, politica) SimulacionCredito
    }

    class CalculadoraAmortizacion {
        +calcular_cuota(monto, tasa, plazo) Decimal
        +generar_cuotas(monto, tasa, plazo, fecha) list~Cuota~
    }

    class RepositorioSolicitudes {
        <<interface>>
        +guardar(solicitud)
        +buscar(numero) Solicitud
    }

    class RepositorioCreditos {
        <<interface>>
        +activos_por_documento(documento) list~Credito~
    }

    class ServicioOTP {
        <<interface>>
        +validar(celular, codigo) bool
    }

    class PublicadorEventos {
        <<interface>>
        +publicar(evento)
    }

    class Reloj {
        <<interface>>
        +ahora() datetime
    }

    ControladorSolicitarCredito --> ServicioSolicitudCredito
    ControladorSolicitarCredito --> ServicioPanelAsesor
    ServicioSolicitudCredito --> Cliente
    ServicioSolicitudCredito --> RepositorioSolicitudes
    ServicioSolicitudCredito --> RepositorioCreditos
    ServicioSolicitudCredito --> SimuladorCredito
    ServicioSolicitudCredito --> ServicioOTP
    ServicioSolicitudCredito --> PublicadorEventos
    ServicioSolicitudCredito --> Reloj
    Cliente --> Solicitud : crea
    Solicitud --> PoliticaCupo
    CupoEstandar ..|> PoliticaCupo
    CupoHistorialPositivo ..|> PoliticaCupo
    SimuladorCredito --> CalculadoraAmortizacion
    ServicioPanelAsesor --> RepositorioSolicitudes
```

### 5.6 Aplicación de GRASP en CU02

| Patrón | Clase y operación | Decisión de diseño | Por qué | Alternativa descartada |
|---|---|---|---|---|
| **Controller** | `ControladorSolicitarCredito.simular`, `registrar`, `panel` | Recibe los eventos del CU02 y delega. | La interfaz no conoce cálculos, cupos ni repositorios. | Controlador que calcula la cuota o consulta créditos directamente. |
| **Creator** | `Cliente.crear_solicitud` | El cliente crea sus propias solicitudes. | `Cliente` agrega `0..*` solicitudes; tiene los datos y la política de cupo aplicable. | `ServicioSolicitudCredito` creando la entidad (menos cohesivo). |
| **Information Expert** | `Solicitud.respeta_limite`, `Solicitud.monto_maximo_autorizado` | La solicitud decide si su monto respeta el cupo. | Conoce su monto y su cliente; delega la variación en `PoliticaCupo`. | Servicio que recalcula el cupo con datos ajenos. |
| **Polymorphism** | `PoliticaCupo` → `CupoEstandar`, `CupoHistorialPositivo` | La regla 3×/4× se asigna a dos políticas intercambiables. | RF07 y RF08 son variantes de la misma responsabilidad; evita `if historial` disperso. | Un único método con banderas y condicionales. |
| **Pure Fabrication** | `SimuladorCredito`, `CalculadoraAmortizacion`, `ServicioPanelAsesor` | Se inventan servicios para simulación, amortización y panel. | No son entidades del negocio; agrupan cálculos y consultas y facilitan probarlos aislados. | Meter la amortización en `Solicitud` o el panel en el controlador. |
| **Indirection** | `PublicadorEventos`, `RepositorioCreditos`, `Reloj` | CU02 no llama directamente a CU03 ni a la base de datos. | Baja el acoplamiento y permite probar el envío sin evaluar. | `ServicioSolicitudCredito` invocando `ServicioEvaluacionSolicitud`. |
| **Protected Variations** | `PoliticaCupo`, `Reloj`, `ServicioOTP`, `PublicadorEventos` | Se protegen los puntos que varían: política de cupo, tiempo, OTP y transporte de eventos. | Los cambios de política o de proveedor no tocan el caso de uso. | Constantes `3`, `4`, `2000000` y `datetime.now()` regadas. |
| **Low Coupling** | `ServicioSolicitudCredito` | Depende de interfaces, no de adaptadores. | El servicio se prueba con repositorios y reloj en memoria. | Dependencia de SQLAlchemy, requests o SDKs. |
| **High Cohesion** | `ServicioPanelAsesor` separado de `ServicioSolicitudCredito` | El panel tiene su propia clase. | RF05 es una consulta de solo lectura; no comparte el ciclo de vida de la solicitud. | Un servicio gigante con simulación, envío y panel. |

### 5.7 Reglas y ganchos de prueba del CU02

| Regla / RNF | Operación observable | Casos previstos | Requerimiento |
|---|---|---|---|
| Cupo base 3× ingreso y tope $2.000.000 | `Solicitud.respeta_limite()` | Justo en 3×, un peso arriba, justo en 2 M, un peso arriba | RF07 |
| Cupo 4× para historial positivo, con tope | `Solicitud.respeta_limite()` con `CupoHistorialPositivo` | 4× dentro, 4× fuera, tope 2 M | RF08 |
| Bloqueo por crédito activo <80 % | `ServicioSolicitudCredito.registrar` | 75 % bloquea; 80 % permite; sin crédito permite | RF09 |
| Cuota y total con igual destaque | `SimulacionCredito` | Ambos campos presentes y coherentes | RF12 |
| Explicación de tasa en pesos | `SimulacionCredito.explicacion_tasa` | Texto no vacío, con tasa E.A. y valor | RF13 |
| Borrador 72 h | `guardar_borrador`, `recuperar_borrador` | 71 h recupera; 73 h expira | RF15 |
| OTP en modo asistido | `ServicioSolicitudCredito.registrar` | Sin OTP bloquea; OTP inválido bloquea; válido permite | RF16 |
| Panel del asesor | `ServicioPanelAsesor.solicitudes_pendientes` | Solo pendientes, solo su zona, no de otros asesores | RF05 |
| Persistencia sin red | `RepositorioBorradores` (diseño) | Alcance parcial: se prueba el borrador y la vigencia; la persistencia local del dispositivo es externa | RNF09 |

**V(G) prevista:** `Solicitud.respeta_limite()` tiene dos decisiones (límite por ingreso y tope absoluto) → `V(G) = 2 + 1 = 3`. Los tres caminos son: rechazo por ingreso, rechazo por tope y aceptación.

**IDs reservados:** `CP-CU02-001` a `CP-CU02-035`, incluida la prueba extra de RF05.

### 5.8 Supuestos del CU02

- `[VALIDAR con riesgo]` RF07 es inclusivo: se acepta `monto ≤ 3 × ingreso` y `monto ≤ $2.000.000`.
- `[VALIDAR con riesgo]` RF08 sube el multiplicador a 4, pero **mantiene** el tope de $2.000.000. No se elimina el tope.
- RF09 confirmado por el usuario el 2026-12-03: un crédito activo bloquea mientras el capital original amortizado sea inferior al 80 %; al 80 % exacto se permite continuar. Se mide el abono a capital de las cuotas pagadas, no la cantidad de cuotas ni el total de sus pagos.
- `[VALIDAR con comercial]` El panel de RF05 muestra solicitudes en estado `ENVIADA` o `PENDIENTE_DOCUMENTOS` de la zona del asesor. “Pendiente” no está definido en el consolidado.
- `[VALIDAR con tesorería]` Tasa mensual de fixture 2,00 % y amortización francesa; el valor es parametrizable y no se presenta como regla del negocio.
- `[DISEÑO]` Se agrega `PENDIENTE_DOCUMENTOS` al enum de solicitud para RF15, aunque no aparece en el diccionario del consolidado.
- `[DISEÑO]` Se agrega `zona` al cliente para poder filtrar el panel de RF05.
- `[DISEÑO]` El backend rechaza un monto sobre el cupo aunque la UI lo haya ajustado; la defensa en profundidad evita que un cliente manipulado guarde un monto inválido.

---

## 6. CU03 — Evaluar solicitud

### 6.1 Especificación

| Elemento | Contenido |
|---|---|
| Caso de uso | CU03 Evaluar solicitud. |
| Actor principal | Sistema transaccional central (`:App de microcréditos`). |
| Actores de apoyo | Servicio de listas restrictivas (SARLAFT), centrales de riesgo, analista de riesgo, servicio de SMS. |
| Precondiciones | `Solicitud` en estado `ENVIADA`. |
| Postcondición de éxito | `Evaluacion` persistida; solicitud en `APROBADA` o `RECHAZADA`; motivo de rechazo en bitácora inmutable; notificación enviada. |
| Postcondición alternativa | Solicitud en `EN_REVISION_MANUAL`, asignada a un analista, sin decisión automática. |
| RF | RF02 (scoring), RF03 (notificación <30 s), RF04 (listas), RF10 (timeout), RF11 (motivo inmutable). |
| RNF | RNF01 (95 % <30 s), RNF03 (500/h), RNF05 (retención 5 años), RNF06 (pruebas antes de desplegar scoring). |
| Fuentes | CU03 del consolidado; ENT02; ENT03; R01; RNF01, RNF03, RNF05, RNF06. |

**Escenario principal**

1. El sistema recibe la solicitud en estado `ENVIADA`.
2. Consulta de forma síncrona las listas restrictivas (RF04).
3. Las listas confirman que no hay coincidencias.
4. Consulta el historial en las centrales de riesgo.
5. La central responde en ≤10 s.
6. El sistema ejecuta el scoring (RF02), obtiene un puntaje entre 0 y 1000 y decide.
7. Cambia el estado a `APROBADA` o `RECHAZADA` y notifica por app y SMS en <30 s (RF03, RNF01).
8. Registra la decisión y, si es rechazo, el motivo específico en la bitácora inmutable (RF11, RNF05, RNF11).

**Extensiones**

- 3a. Coincidencia en listas: rechazo inmediato, motivo en bitácora (RF11) y notificación genérica al cliente, sin revelar el detalle (hallazgo de ENT03).
- 5a. La central no responde en 10 s: la solicitud pasa a `EN_REVISION_MANUAL` y se asigna a la bandeja del analista (RF10).
- 6a. Puntaje inferior al mínimo: rechazo con motivo `Puntaje insuficiente` (RF02, RF11).
- 7a. Falla el canal de notificación: se reintenta por el canal alterno; la decisión ya quedó persistida.

### 6.2 DSS principal

```mermaid
sequenceDiagram
    autonumber
    participant APP as :AppMicrocreditos
    participant LIS as :ListasRestrictivas
    participant CEN as :CentralRiesgo
    participant SMS as :ServicioSMS

    Note over APP: La solicitud llega en estado Enviada
    APP->>LIS: consultar(documento)
    LIS-->>APP: sinCoincidencias
    APP->>CEN: consultarHistorial(documento)
    alt respuesta en 10 s o menos
        CEN-->>APP: reporteCrediticio
        APP->>APP: ejecutarScoringYDecidir()
        APP->>SMS: notificarDecision(aprobada o rechazada)
        SMS-->>APP: notificacionEntregada
        Note over APP: solicitud en estado Aprobada o Rechazada
    else sin respuesta en 10 s
        APP->>APP: marcarEnRevisionManualYAsignarAnalista()
        Note over APP: solicitud en estado En revision manual
    end
```

### 6.3 DSS alternativo — listas, timeout y decisión

```mermaid
sequenceDiagram
    autonumber
    participant APP as :AppMicrocreditos
    participant LIS as :ListasRestrictivas
    participant CEN as :CentralRiesgo
    participant SMS as :ServicioSMS
    participant BIT as :Bitacora

    APP->>LIS: consultar(documento)
    alt coincidencia en listas
        LIS-->>APP: coincidencia
        APP->>BIT: registrarMotivoRechazo(RF11)
        APP->>SMS: notificarRechazoGenerico()
        Note over APP: solicitud Rechazada sin revelar el motivo
    else sin coincidencia
        LIS-->>APP: sinCoincidencias
        APP->>CEN: consultarHistorial(documento)
        alt timeout mayor a 10 s
            CEN--xAPP: sinRespuesta
            APP->>APP: marcarEnRevisionManual(RF10)
        else respuesta oportuna
            CEN-->>APP: reporteCrediticio
            APP->>APP: decidirPorPuntaje()
        end
    end
```

### 6.4 Realización interna: mensajes del DSS → clases

| Mensaje del DSS | Operación del controlador | Servicio | Dominio | Puertos |
|---|---|---|---|---|
| `consultar(listas)` | `ControladorEvaluarSolicitud.evaluar` | `ServicioEvaluacionSolicitud.evaluar` | — | `ConsultorListasRestrictivas` |
| `consultarHistorial` | — | `ServicioEvaluacionSolicitud.evaluar` | — | `ConsultorCentralRiesgo` |
| `ejecutarScoringYDecidir` | — | — | `EvaluadorRiesgo.decidir`, `MotorScoring.calcular` | `Configuracion` |
| `notificarDecision` | — | `ServicioEvaluacionSolicitud.evaluar` | — | `Notificador` |
| `registrarMotivoRechazo` | — | — | `Evaluacion` (motivo obligatorio) | `BitacoraAuditoria` |
| `marcarEnRevisionManual` | — | `ServicioEvaluacionSolicitud.evaluar` | `Solicitud.marcar_revision_manual` | `RepositorioSolicitudes` |

### 6.5 Diagrama de clases de participación

```mermaid
classDiagram
    direction LR

    class ControladorEvaluarSolicitud {
        +evaluar(numero) ResultadoEvaluacion
    }

    class ServicioEvaluacionSolicitud {
        +evaluar(numero) ResultadoEvaluacion
    }

    class EvaluadorRiesgo {
        +decidir(solicitud, listas, reporte, central_disponible) ResultadoDecision
    }

    class MotorScoring {
        +calcular(cliente, solicitud, reporte) int
    }

    class Solicitud {
        +estado : EstadoSolicitud
        +marcar_en_evaluacion()
        +marcar_revision_manual(analista)
        +registrar_evaluacion(puntaje, decision, motivo, fecha) Evaluacion
    }

    class Evaluacion {
        +puntaje : int
        +decision : DecisionEvaluacion
        +motivo_rechazo : str
    }

    class ResultadoDecision {
        +decision : DecisionEvaluacion
        +puntaje : int
        +motivo : str
        +requiere_revision : bool
    }

    class ResultadoListas {
        +coincidencia : bool
        +listas : tuple
    }

    class ReporteCentral {
        +puntaje : int
        +moras_12m : int
        +endeudamiento : Decimal
    }

    class ConsultorListasRestrictivas {
        <<interface>>
        +consultar(documento) ResultadoListas
    }

    class ConsultorCentralRiesgo {
        <<interface>>
        +consultar(documento) ReporteCentral
    }

    class BitacoraAuditoria {
        <<interface>>
        +registrar(evento)
        +listar() tuple
    }

    class Notificador {
        <<interface>>
        +notificar_decision(celular, decision, motivo)
    }

    class RepositorioSolicitudes {
        <<interface>>
        +guardar(solicitud)
        +buscar(numero) Solicitud
    }

    class Reloj {
        <<interface>>
        +ahora() datetime
    }

    class Configuracion {
        +puntaje_minimo : int
        +timeout_central_seg : int
    }

    ControladorEvaluarSolicitud --> ServicioEvaluacionSolicitud
    ServicioEvaluacionSolicitud --> RepositorioSolicitudes
    ServicioEvaluacionSolicitud --> ConsultorListasRestrictivas
    ServicioEvaluacionSolicitud --> ConsultorCentralRiesgo
    ServicioEvaluacionSolicitud --> EvaluadorRiesgo
    ServicioEvaluacionSolicitud --> BitacoraAuditoria
    ServicioEvaluacionSolicitud --> Notificador
    ServicioEvaluacionSolicitud --> Reloj
    ServicioEvaluacionSolicitud --> Solicitud
    Solicitud --> Evaluacion : crea
    EvaluadorRiesgo --> MotorScoring
    EvaluadorRiesgo --> Configuracion
    EvaluadorRiesgo ..> ResultadoDecision
    EvaluadorRiesgo ..> ResultadoListas
    EvaluadorRiesgo ..> ReporteCentral
```

### 6.6 Aplicación de GRASP en CU03

| Patrón | Clase y operación | Decisión de diseño | Por qué | Alternativa descartada |
|---|---|---|---|---|
| **Controller** | `ControladorEvaluarSolicitud.evaluar` | Recibe el evento “evaluar solicitud” y delega. | El controlador no conoce scoring, listas ni centrales. | El planificador llamando directamente a `EvaluadorRiesgo`. |
| **Information Expert** | `Evaluacion` (invariantes), `Solicitud` (estado), `MotorScoring` (fórmula) | Cada clase valida lo que conoce. | El puntaje y el motivo son responsabilidad de `Evaluacion`; la transición de estado, de `Solicitud`; la fórmula, de `MotorScoring`. | Un servicio que valide todo con `if`s y “setters”. |
| **Polymorphism** | `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo` | Las consultas externas se asignan a interfaces con adaptadores reales y stubs. | Permiten simular coincidencia, respuesta y timeout sin red. | `if proveedor == ...` o llamadas HTTP directas. |
| **Pure Fabrication** | `EvaluadorRiesgo`, `MotorScoring`, `Configuracion` | Se inventan servicios de decisión y scoring. | La decisión combina tres reglas y no pertenece a una entidad; el scoring es un cálculo paramétrico. | Poner el scoring dentro de `Solicitud` o `Cliente`. |
| **Indirection** | `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo`, `Notificador`, `BitacoraAuditoria` | El servicio depende de puertos. | Aísla SARLAFT, centrales, SMS y auditoría; permite probar el flujo sin servicios externos. | Llamadas directas a SDKs y escritura de logs con `print`. |
| **Protected Variations** | Puertos externos, `Configuracion.puntaje_minimo`, `Configuracion.timeout_central_seg` | Se protegen el proveedor, el umbral y el timeout. | Cambiar el umbral o el proveedor no toca el caso de uso. | Constantes `600` y `10` dispersas. |
| **Low Coupling** | `ServicioEvaluacionSolicitud` | Orquesta a través de interfaces. | El servicio se prueba con dobles; no depende de HTTP ni de SQL. | Un servicio que instancia adaptadores concretos. |
| **High Cohesion** | `MotorScoring`, `EvaluadorRiesgo`, `ServicioEvaluacionSolicitud` | Se separa cálculo, decisión y orquestación. | Cada clase tiene una sola razón para cambiar: fórmula, regla o flujo. | Una clase “Evaluación” que consulte, calcule, decida, notifique y audite. |

### 6.7 Reglas y ganchos de prueba del CU03

| Regla / RNF | Operación observable | Casos previstos | Requerimiento |
|---|---|---|---|
| Puntaje en [0, 1000] | `MotorScoring.calcular` | Perfil bueno, regular, malo; extremos | RF02 |
| Decisión por umbral | `EvaluadorRiesgo.decidir` | Puntaje 599, 600, 1000 | RF02 |
| Coincidencia en listas | `EvaluadorRiesgo.decidir` | Coincidencia → rechazo sin consultar central | RF04 |
| Timeout de central | `EvaluadorRiesgo.decidir` | `central_disponible=False` → revisión manual | RF10 |
| Motivo de rechazo | `Evaluacion` + `BitacoraAuditoria` | Rechazo sin motivo falla; con motivo queda en bitácora | RF11 |
| Notificación <30 s | `ServicioEvaluacionSolicitud.evaluar` | El arnés usa `time.perf_counter`; `RelojFijo` solo controla fechas y no mide duración | RF03, RNF01 |
| Retención 5 años | `BitacoraAuditoria.listar` | Inspección de fecha, hora, usuario y resultado; la retención requiere política y almacenamiento externos | RNF05 |
| Pruebas antes de scoring | Proceso de CI | Evidencia requerida: configuración y ejecución de CI que bloquee cambios sin la suite; no está acreditada en este repositorio | RNF06 |
| Carga 500/h | Arnés de rendimiento | 500 evaluaciones secuenciales en una ejecución; no mide una hora sostenida ni disponibilidad | RNF03 |

**V(G) prevista:** `EvaluadorRiesgo.decidir()` tiene tres decisiones (listas, disponibilidad de central, puntaje) → `V(G) = 3 + 1 = 4`. Caminos: coincidencia; timeout; puntaje insuficiente; aprobación.

**IDs reservados:** `CP-CU03-001` a `CP-CU03-030`.

### 6.8 Supuestos del CU03

- `[VALIDAR con riesgo]` El puntaje mínimo es 600 y es parametrizable. El consolidado no lo fija; la guía usa 600 como ejemplo.
- `[VALIDAR con riesgo]` La fórmula de scoring no está en el consolidado. Se define una fórmula determinista, documentada y marcada; las pruebas verifican rango, monotonía y casos de fixture, no una verdad normativa.
- `[VALIDAR con riesgo]` El orden es listas → central → scoring. Una coincidencia en listas no consulta centrales (ahorra tiempo y evita exponer datos).
- `[DISEÑO]` El timeout se mide en el adaptador de centrales; el servicio recibe `central_disponible=False` o captura `TimeoutConsulta`.
- `[DISEÑO]` La notificación de rechazo por listas es genérica; el motivo detallado solo va a la bitácora (ENT03).
- `[DISEÑO]` La evaluación manual del analista, cuando existe, reutiliza `Solicitud.registrar_evaluacion` con `origen="MANUAL"`.

---

## 7. CU04 — Pagar cuota

### 7.1 Especificación

| Elemento | Contenido |
|---|---|
| Caso de uso | CU04 Pagar cuota. |
| Actor principal | Cliente con crédito activo, representado por la cajera de la tienda aliada. |
| Actores de apoyo | Cajera, tesorería, pasarela PSE, servicio de SMS/notificaciones. |
| Precondiciones | Cliente con crédito activo y saldo pendiente; conoce su próxima cuota (RF20). |
| Garantías de éxito | Pago en efectivo registrado en `EN_CONCILIACION`; comprobante digital y confirmación provisional; tras T+1, pago `CONFIRMADO` y saldo actualizado. |
| RF | RF06, RF17, RF18, RF19, RF20, RF21, RF22, RF23, RF24, RF25, RF26. |
| RNF | RNF04, RNF07, RNF10, RNF11. |
| Fuentes | CU04 del consolidado; OBS02; R02; DSS y tabla paso→mensaje del CU04; diagrama de estados. |

**Escenario principal**

1. El cliente entrega el efectivo a la cajera.
2. La cajera consulta la cuota por número de cédula (RF20).
3. La cajera registra el pago en el momento de recibir el efectivo (RF19).
4. El sistema registra el pago en `EN_CONCILIACION` y muestra confirmación provisional (RF18).
5. El sistema genera el comprobante digital y lo envía por SMS/WhatsApp (RF22, RNF10).
6. Al día hábil siguiente, tesorería concilia el pago con los fondos.
7. El sistema cambia el pago a `CONFIRMADO`, actualiza el saldo y notifica la confirmación definitiva.

**Extensiones**

- 2a. Sin crédito activo con cuotas pendientes: se informa y no se permite registrar el pago (RF23).
- 2b. Varios créditos con cuotas pendientes: se muestran para que la cajera elija (RF24).
- 4a. Pago en tienda aliada: queda `EN_CONCILIACION` y se envía comprobante (RNF10).
- 4b. Pago de dos cuotas juntas: se registra el monto total sin distribución automática (RF21).
- 4c. PSE falla: se conserva el intento, se pide reintentar y no se marca como pagado.
- 5a. Cobranza intenta recordar mora: se bloquea mientras el pago esté en conciliación (RF17).
- 6a. Tesorería no concilia en 24 h: se escala al analista y se notifica al cliente (RF26).
- 6b. Fondos incompletos: pago `RECHAZADO`; si la inconsistencia no se subsana, la cuota vuelve a `ATRASADA` con código de soporte (RF25).

### 7.2 DSS principal

```mermaid
sequenceDiagram
    autonumber
    actor CAJ as Cajera
    participant APP as :AppMicrocreditos
    participant SMS as :ServicioSMS
    participant TES as :Tesoreria

    CAJ->>APP: identificarCliente(cedula)
    APP-->>CAJ: cuotaPendienteYFechaLimite()
    CAJ->>APP: ingresarValorRecibido(monto)
    alt monto suficiente
        APP-->>CAJ: resultadoVerificacion(ok)
        CAJ->>APP: registrarPago()
        APP-->>CAJ: pagoEnVerificacion(confirmacionProvisional)
        APP->>SMS: enviarComprobantePago(comprobante, celular)
        SMS-->>CAJ: comprobanteDigitalEntregado
        Note over APP: Se suspenden recordatorios de mora (RF17)
        TES->>APP: conciliarPago(pagoId, fondosConfirmados=true)
        APP-->>TES: pagoConfirmado(saldoActualizado)
        APP->>SMS: notificarConfirmacionDefinitiva()
    else monto insuficiente
        APP-->>CAJ: mostrarFaltante(faltante)
        CAJ->>APP: cancelarPago()
    end
```

### 7.3 DSS alternativo A — sin crédito, varios créditos o pago unificado

```mermaid
sequenceDiagram
    autonumber
    actor CAJ as Cajera
    participant APP as :AppMicrocreditos

    CAJ->>APP: identificarCliente(cedula)
    alt sin credito activo con cuotas pendientes
        APP-->>CAJ: sinCreditoActivo (RF23)
        Note over CAJ: no se permite registrar el pago
    else varios creditos con cuotas pendientes
        APP-->>CAJ: listaDeCreditos (RF24)
        CAJ->>APP: seleccionarCredito(numero)
        APP-->>CAJ: cuotaPendienteYFechaLimite()
    else un credito
        APP-->>CAJ: cuotaPendienteYFechaLimite()
    end
    CAJ->>APP: seleccionarCuotaAdicional(numeroCuota)
    APP-->>CAJ: subtotalActualizado()
    CAJ->>APP: ingresarValorRecibido(montoDosCuotas)
    APP-->>CAJ: resultadoVerificacion(ok)
    CAJ->>APP: registrarPago()
    APP-->>CAJ: pagoEnVerificacion(montoTotal, distribucionPendiente)
```

### 7.4 DSS alternativo B — conciliación fallida, reversión y escalación

```mermaid
sequenceDiagram
    autonumber
    participant APP as :AppMicrocreditos
    participant TES as :Tesoreria
    participant SMS as :ServicioSMS

    Note over APP: Pago en estado En verificacion
    opt no se concilia en un dia habil
        APP->>APP: escalarCasoAlAnalista (RF26)
        APP->>SMS: notificarPagoEnRevision()
    end
    TES->>APP: conciliarPago(pagoId, fondosConfirmados=false)
    APP-->>TES: pagoRechazado(motivo)
    APP->>SMS: notificarCliente(pagoRechazado)
    alt inconsistencia no subsanada
        TES->>APP: revertirPago(pagoId, codigoSoporte)
        APP->>APP: cuota pasa de Pago Rechazado a Atrasada (RF25)
        APP->>SMS: notificarRepago(codigoSoporte)
    end
```

### 7.5 Realización interna: mensajes del DSS → clases

| Mensaje del DSS | Operación del controlador | Servicio | Dominio | Puertos |
|---|---|---|---|---|
| `identificarCliente` | `ControladorPagarCuota.identificar_cliente` | `ServicioPagoCuota.consultar_cliente` | `Cliente`, `Credito.esta_activo`, `Credito.cuotas_pendientes` | `RepositorioClientes`, `RepositorioCreditos` |
| `seleccionarCredito` | `seleccionar_credito` | `consultar_cliente` | `Credito` | `RepositorioCreditos` |
| `seleccionarCuotaAdicional` | `seleccionar_cuota` | `subtotal` | `Cuota.valor_pendiente` | `RepositorioCreditos` |
| `ingresarValorRecibido` | `validar_monto` | `validar_monto` | `Cuota.valor_pendiente` | — |
| `registrarPago` | `registrar_pago` | `ServicioPagoCuota.registrar_pago` | `Pago`, `Cuota.marcar_en_verificacion` | `RepositorioPagos`, `GeneradorComprobante`, `Notificador`, `Reloj`, `PublicadorEventos` |
| `conciliarPago` | `confirmar_conciliacion` | `ServicioConciliacionPagos.confirmar` | `Pago.confirmar`, `Cuota.marcar_pagada` | `RepositorioPagos`, `Notificador` |
| `revertirPago` | `revertir_pago` | `ServicioConciliacionPagos.revertir` | `Pago.revertir_cuotas`, `Cuota.revertir_a_atrasada` | `RepositorioPagos`, `Notificador`, `BitacoraAuditoria` |
| `escalarCaso` | `escalar_conciliacion` | `ServicioConciliacionPagos.escalar_si_tardio` | `Pago.escalado` | `Reloj`, `Notificador`, `BitacoraAuditoria` |

### 7.6 Diagrama de clases de participación

```mermaid
classDiagram
    direction LR

    class ControladorPagarCuota {
        +identificar_cliente(cedula) ClienteCuotasDTO
        +registrar_pago(cedula, credito, cuotas, monto, canal) Pago
        +confirmar_conciliacion(pago, monto, exito) Pago
        +revertir_pago(pago, codigo, autorizado) Pago
        +escalar_conciliacion(pago) bool
    }

    class ServicioPagoCuota {
        +consultar_cliente(cedula) ClienteCuotasDTO
        +registrar_pago(cedula, credito, cuotas, monto, canal) Pago
    }

    class ServicioConciliacionPagos {
        +confirmar(pago, monto, exito) Pago
        +revertir(pago, codigo, autorizado) Pago
        +escalar_si_tardio(pago) bool
    }

    class ServicioRecordatorios {
        +recordatorios_pendientes(credito, ahora) list
    }

    class Cliente {
        +numero_documento : str
    }

    class Credito {
        +saldo_pendiente : Decimal
        +capital_amortizado : Decimal
        +porcentaje_pagado() Decimal
        +alcanza_porcentaje_pagado(umbral) bool
        +esta_activo() bool
        +cuotas_pendientes() list~Cuota~
    }

    class Cuota {
        +numero : int
        +valor : Decimal
        +abono_capital : Decimal
        +estado : EstadoCuota
        +valor_pendiente() Decimal
        +dias_atraso(fecha) int
        +marcar_en_verificacion()
        +marcar_pagada()
        +revertir_a_atrasada()
    }

    class Pago {
        +id_transaccion : str
        +monto_pagado : Decimal
        +estado : EstadoConciliacion
        +distribucion_pendiente : bool
        +total_cuotas() Decimal
        +confirmar()
        +rechazar(motivo)
        +revertir_cuotas()
    }

    class GeneradorComprobante {
        <<interface>>
        +generar(pago, cliente) Comprobante
    }

    class Notificador {
        <<interface>>
        +enviar_comprobante(celular, comprobante)
        +notificar_confirmacion(celular, pago)
    }

    class RepositorioPagos {
        <<interface>>
        +guardar(pago)
        +buscar(id_transaccion) Pago
        +en_conciliacion_por_credito(credito) list~Pago~
    }

    class RepositorioCreditos {
        <<interface>>
        +por_documento(documento) list~Credito~
        +guardar(credito)
    }

    class RepositorioClientes {
        <<interface>>
        +buscar_por_documento(documento) Cliente
    }

    class Reloj {
        <<interface>>
        +ahora() datetime
    }

    class PublicadorEventos {
        <<interface>>
        +publicar(evento)
    }

    ControladorPagarCuota --> ServicioPagoCuota
    ControladorPagarCuota --> ServicioConciliacionPagos
    ServicioPagoCuota --> RepositorioClientes
    ServicioPagoCuota --> RepositorioCreditos
    ServicioPagoCuota --> RepositorioPagos
    ServicioPagoCuota --> GeneradorComprobante
    ServicioPagoCuota --> Notificador
    ServicioPagoCuota --> Reloj
    ServicioPagoCuota --> PublicadorEventos
    ServicioPagoCuota --> Pago : crea
    Pago --> Cuota : aplica
    Credito --> Cuota : compone
    ServicioConciliacionPagos --> RepositorioPagos
    ServicioConciliacionPagos --> Notificador
    ServicioConciliacionPagos --> Reloj
    ServicioConciliacionPagos --> PublicadorEventos
    ServicioRecordatorios --> RepositorioPagos
    ServicioRecordatorios --> Notificador
    ServicioRecordatorios --> Reloj
```

### 7.7 Aplicación de GRASP en CU04

| Patrón | Clase y operación | Decisión de diseño | Por qué | Alternativa descartada |
|---|---|---|---|---|
| **Controller** | `ControladorPagarCuota.identificar_cliente`, `registrar_pago`, `confirmar_conciliacion` | Recibe los eventos del CU04 y delega en dos servicios. | Mantiene la interfaz de la cajera separada de la conciliación y del cálculo de saldos. | Un controlador que hable con repositorios y genere el PDF. |
| **Creator** | `ServicioPagoCuota.registrar_pago` crea `Pago`; `Credito` crea `Cuota` | El servicio registra el pago que abarca una o varias cuotas; el crédito compone sus cuotas. | El servicio tiene los datos de la transacción; el crédito tiene la tabla de amortización. | `Cuota` creando el `Pago` (no conoce el monto total ni el canal). |
| **Information Expert** | `Credito.saldo_pendiente`, `Credito.capital_amortizado`, `Credito.alcanza_porcentaje_pagado`, `Cuota.abono_capital`, `Cuota.valor_pendiente`, `Pago.total_cuotas` | Cada objeto calcula lo que sus datos permiten. | Evita duplicar la suma de cuotas, el capital amortizado y el saldo en servicios. | Un servicio que recorra todas las listas y calcule todo. |
| **Polymorphism** | `GeneradorComprobante` (PDF/texto) y `Notificador` (SMS/WhatsApp/correo) | El comprobante y la notificación se asignan a interfaces con varias implementaciones. | RF22 y RNF10 admiten varios canales y formatos; el caso de uso no cambia. | `if canal == "SMS"` y generación de PDF dentro del servicio. |
| **Pure Fabrication** | `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, `GeneradorComprobante` | Se inventan servicios para registro, conciliación, recordatorios y comprobante. | No son entidades del negocio; separan el flujo T+1 y la mora. | Poner la conciliación y los recordatorios dentro de `Pago`. |
| **Indirection** | `Notificador`, `GeneradorComprobante`, `RepositorioPagos`, `Reloj`, `PublicadorEventos` | Los servicios dependen de puertos. | Permiten simular SMS, PDF, reloj y persistencia; desacoplan cobranza. | Llamadas directas a la pasarela y a `datetime.now()`. |
| **Protected Variations** | Canales de notificación, formatos de comprobante, `Reloj`, regla T+1 | Se protegen los puntos que varían: canal, formato, calendario y plazo. | Cambiar SMS por WhatsApp o el plazo de conciliación no altera el flujo. | Constantes y condicionales por canal. |
| **Low Coupling** | `ControladorPagarCuota` | Conoce dos fachadas de servicio, no cinco repositorios. | Menos dependencias y pruebas de sistema más simples. | Controlador que orquesta todo el T+1. |
| **High Cohesion** | `ServicioPagoCuota` vs. `ServicioConciliacionPagos` vs. `ServicioRecordatorios` | Se separa registro, conciliación y mora. | Cada servicio tiene una razón para cambiar; RF17/RF06 no contaminan el registro del pago. | Un “servicio pago” que haga registro, conciliación, reversión y recordatorios. |

### 7.8 Reglas y ganchos de prueba del CU04

| Regla / RNF | Operación observable | Casos previstos | Requerimiento |
|---|---|---|---|
| Consulta por cédula | `ServicioPagoCuota.consultar_cliente` | Cédula con un crédito, varios, ninguno | RF20, RF23, RF24 |
| Registro síncrono | `ServicioPagoCuota.registrar_pago` | Al retornar, el pago ya está en el repositorio | RF19 |
| Confirmación provisional | `Pago.estado = EN_CONCILIACION` | Estado y aviso antes del T+1 | RF18 |
| Bloqueo de recordatorios | `ServicioRecordatorios.recordatorios_pendientes` | Pago en conciliación → lista vacía | RF17 |
| Pago de dos cuotas | `ServicioPagoCuota.registrar_pago` | Un `Pago`, dos cuotas, `distribucion_pendiente=True` | RF21 |
| Comprobante digital | `GeneradorComprobante.generar` + `Notificador` | PDF generado y enviado; latencia medida | RF22, RNF10 |
| Conciliación exitosa | `Pago.confirmar` | Cuotas pasan a `PAGADA`, saldo baja | RF18 |
| Conciliación fallida | `Pago.rechazar` | Cuotas pasan a `PAGO_RECHAZADO` | RF18, RF25 |
| Reversión | `Pago.revertir_cuotas` | Cuota vuelve a `ATRASADA` con código de soporte | RF25 |
| Escalación T+1 | `ServicioConciliacionPagos.escalar_si_tardio` | Un día hábil sin conciliar → `escalado=True` y aviso | RF26 |
| Mora 3/7 días | `ServicioRecordatorios` | 3 días → recordatorio; 7 días → cobranza | RF06 |
| Bitácora append-only | `BitacoraAuditoria.listar` | Intento de modificar/eliminar no afecta el registro | RNF11 |
| Respuesta <3 s p95 | Arnés de rendimiento | Percentil 95 de operaciones de pago | RNF07 |

**V(G) prevista:** `Cuota.valor_pendiente()` tiene una decisión (`estado == PAGADA`) → `V(G) = 2`. `Pago.confirmar()` tiene dos decisiones (estado y monto suficiente) → `V(G) = 3`. La Fase 2 calculará ambos grafos sobre el código real y elegirá el conjunto básico.

**IDs reservados:** `CP-CU04-001` a `CP-CU04-045`.

### 7.9 Supuestos del CU04

- `[VALIDAR con tesorería]` Un `Pago` puede cubrir N cuotas consecutivas; con N > 1 queda `distribucion_pendiente=True` y no se distribuye por cuota hasta que Tesorería defina la regla (RF21).
- `[VALIDAR con tesorería]` La confirmación exige `monto_pagado ≥ suma de cuotas seleccionadas`; si falta dinero, el pago se rechaza.
- `[VALIDAR con tesorería]` El plazo de conciliación es un día hábil; no se modelan festivos, solo sábados y domingos.
- `[DISEÑO]` Mientras el pago está `EN_CONCILIACION`, el saldo sigue mostrando la cuota pendiente con aviso; solo al confirmar se reduce (RF18).
- `[DISEÑO]` La reversión de RF25 deja el `Pago` en `RECHAZADO` y devuelve las cuotas a `ATRASADA`; no se borra el pago. No se crea una penalidad nueva: la mora se calcula sobre la cuota original para no duplicar el castigo.
- `[DISEÑO]` El comprobante PDF se genera con la biblioteca estándar; si el dispositivo no puede renderizarlo, se ofrece una versión de texto equivalente. RNF10 se verifica con el generador y el notificador.
- `[VALIDAR]` La pasarela PSE y el fallo de PSE quedan fuera del camino crítico implementado; el diseño conserva el punto de extensión `CanalRecaudo.PSE` y el flujo de reintento.

---

## 8. Matriz de trazabilidad consolidada

### 8.1 CU → RF/RNF → clases

| CU | RF | RNF | Clases principales | Patrones dominantes |
|---|---|---|---|---|
| CU01 Registrar cliente | RF01, RF14 | RNF02, RNF04, RNF08 | `ControladorRegistrarCliente`, `ServicioRegistroCliente`, `Cliente`, `ProveedorKYC`, `ServicioOTP`, `CompresorImagenes`, `RepositorioClientes`, `BitacoraAuditoria` | Controller, Creator, Expert, Indirection, Protected Variations |
| CU02 Solicitar crédito | RF05, RF07, RF08, RF09, RF12, RF13, RF15, RF16 | RNF09 | `ControladorSolicitarCredito`, `ServicioSolicitudCredito`, `ServicioPanelAsesor`, `Cliente`, `Solicitud`, `PoliticaCupo`, `CupoEstandar`, `CupoHistorialPositivo`, `SimuladorCredito`, `CalculadoraAmortizacion`, `RepositorioSolicitudes`, `RepositorioCreditos`, `ServicioOTP`, `PublicadorEventos` | Controller, Creator, Expert, Polymorphism, Pure Fabrication, Indirection |
| CU03 Evaluar solicitud | RF02, RF03, RF04, RF10, RF11 | RNF01, RNF03, RNF05, RNF06 | `ControladorEvaluarSolicitud`, `ServicioEvaluacionSolicitud`, `EvaluadorRiesgo`, `MotorScoring`, `Solicitud`, `Evaluacion`, `ConsultorListasRestrictivas`, `ConsultorCentralRiesgo`, `BitacoraAuditoria`, `Notificador`, `Configuracion` | Controller, Expert, Pure Fabrication, Indirection, Protected Variations |
| CU04 Pagar cuota | RF06, RF17–RF26 | RNF04, RNF07, RNF10, RNF11 | `ControladorPagarCuota`, `ServicioPagoCuota`, `ServicioConciliacionPagos`, `ServicioRecordatorios`, `Cliente`, `Credito`, `Cuota`, `Pago`, `GeneradorComprobante`, `Notificador`, `RepositorioPagos` | Controller, Creator, Expert, Polymorphism, Pure Fabrication, High Cohesion |

### 8.2 Cobertura de requerimientos funcionales

| RF | Resumen | CU | Clase / operación que lo realiza | Nivel de prueba | Estado |
|---|---|---|---|---|---|
| RF01 | KYC con documento y selfie | CU01 | `ServicioRegistroCliente.registrar`, `ProveedorKYC.validar` | Unidad, componente, sistema | Cubierto por diseño |
| RF02 | Scoring 0–1000 | CU03 | `MotorScoring.calcular`, `EvaluadorRiesgo.decidir` | Unidad, componente | Cubierto por diseño |
| RF03 | Notificación <30 s | CU03 | `Notificador.notificar_decision` | Sistema, rendimiento | Cubierto por diseño |
| RF04 | Listas restrictivas | CU03 | `ConsultorListasRestrictivas.consultar`, `EvaluadorRiesgo.decidir` | Componente, sistema | Cubierto por diseño |
| RF05 | Panel del asesor | CU02 | `ServicioPanelAsesor.solicitudes_pendientes` | Componente, sistema | Cubierto por diseño (prueba extra) |
| RF06 | Recordatorios 3/7 días | CU04 | `ServicioRecordatorios.recordatorios_pendientes` | Unidad, componente | Cubierto por diseño |
| RF07 | Límite 3× ingreso y $2.000.000 | CU02 | `Solicitud.respeta_limite`, `CupoEstandar` | Unidad | Cubierto por diseño |
| RF08 | Límite 4× por historial positivo | CU02 | `CupoHistorialPositivo` | Unidad | Cubierto por diseño `[VALIDAR]` |
| RF09 | Bloqueo por crédito activo con capital amortizado <80 % | CU02 | `Credito.capital_amortizado`, `Credito.alcanza_porcentaje_pagado`, `ServicioSolicitudCredito.registrar` | Unidad, componente | Cubierto con umbral inclusivo confirmado |
| RF10 | Revisión manual por timeout | CU03 | `ConsultorCentralRiesgo`, `ServicioEvaluacionSolicitud.evaluar` | Componente | Cubierto por diseño |
| RF11 | Motivo de rechazo inmutable | CU03 | `Evaluacion`, `BitacoraAuditoria.registrar` | Unidad, componente | Cubierto por diseño |
| RF12 | Total a pagar con igual destaque | CU02 | `SimulacionCredito` (cuota y total) | Componente, interfaz | Cubierto por diseño |
| RF13 | Explicación de la tasa E.A. | CU02 | `SimuladorCredito.simular` | Unidad, componente | Cubierto por diseño |
| RF14 | Autorización de datos resumida | CU01 | `Cliente.autorizar_tratamiento`, `ServicioRegistroCliente.registrar` | Unidad, componente | Cubierto por diseño |
| RF15 | Borrador 72 h | CU02 | `Solicitud`, `ServicioSolicitudCredito.guardar_borrador`, `Reloj` | Componente | Cubierto por diseño |
| RF16 | OTP en diligenciamiento asistido | CU02 | `ServicioOTP.validar`, `ServicioSolicitudCredito.registrar` | Componente, sistema | Cubierto por diseño |
| RF17 | Bloqueo de recordatorios en conciliación | CU04 | `ServicioRecordatorios` | Unidad, componente | Cubierto por diseño |
| RF18 | Confirmación provisional y definitiva | CU04 | `Pago`, `Cuota`, `ServicioPagoCuota`, `ServicioConciliacionPagos` | Unidad, componente, sistema | Cubierto por diseño |
| RF19 | Registro inmediato del pago | CU04 | `ServicioPagoCuota.registrar_pago` | Componente, sistema | Cubierto por diseño |
| RF20 | Consulta de cuota por cédula | CU04 | `ServicioPagoCuota.consultar_cliente` | Componente, sistema | Cubierto por diseño |
| RF21 | Recaudo unificado de cuotas | CU04 | `Pago`, `ServicioPagoCuota.registrar_pago` | Componente | Cubierto por diseño `[VALIDAR]` |
| RF22 | Comprobante digital/PDF | CU04 | `GeneradorComprobante`, `Notificador` | Componente, sistema | Cubierto por diseño |
| RF23 | Cédula sin crédito activo | CU04 | `ServicioPagoCuota.consultar_cliente` | Componente, sistema | Cubierto por diseño |
| RF24 | Varios créditos: selección | CU04 | `ServicioPagoCuota.consultar_cliente` | Componente, sistema | Cubierto por diseño |
| RF25 | Reversión de pago rechazado | CU04 | `ServicioConciliacionPagos.revertir`, `Pago.revertir_cuotas` | Unidad, componente | Cubierto por diseño |
| RF26 | Escalación por conciliación tardía | CU04 | `ServicioConciliacionPagos.escalar_si_tardio` | Componente | Cubierto por diseño |

**Conteo:** los 26 RF tienen responsabilidades y verificaciones propuestas en el diseño. La tabla es trazabilidad de diseño; no prueba por sí sola implementación, ejecución ni aceptación.

### 8.3 Cobertura de requerimientos no funcionales

| RNF | Resumen | CU | Cómo se atiende | Verificación prevista |
|---|---|---|---|---|
| RNF01 | Al menos 95 % de decisiones y notificaciones <30 s | CU03 | La decisión y la notificación recorren el controlador con adaptadores en memoria. | `CP-CU03-030` y `CP-POST-PERF-004` miden tiempo de ejecución local con `time.perf_counter`; el reloj fijo solo controla dominio. El notificador es simulado; no es evidencia de producción. |
| RNF02 | AES-256 en reposo y TLS 1.3 en tránsito | CU01 | Puerto `Cifrador`; en el entorno académico se usa `CifradorSimulado`. | `CP-CU01-014` comprueba orden y tamaño, no algoritmo ni cifrado real. Requiere adaptador y entorno de producción para validación. |
| RNF03 | 500 solicitudes/hora y disponibilidad ≥99,5 % | CU03 | El arnés procesa 500 evaluaciones en lote acelerado; el plan sostenido de una hora está especificado por separado. | `CP-CU03-030` y `CP-POST-PERF-004` reportan conteo y latencia local; no miden 500/h sostenidas ni disponibilidad. |
| RNF04 | Uso en Android 9+ con 2 GB | CU01, CU04 | Requiere aplicación y dispositivos reales. | No hay evidencia de ejecución en Android; pendiente de verificación externa. |
| RNF05 | Retención durante 5 años de listas y auditoría | CU03 | Evento con fecha, hora, usuario y resultado en bitácora en memoria. | `CP-CU03-024` comprueba atributos e inmutabilidad del objeto; no demuestra retención efectiva ni política de eliminación. |
| RNF06 | Ejecutar pruebas de scoring antes de desplegar cambios | CU03 | Requiere una barrera de CI/CD. | No se encontró configuración o registro de CI que pruebe la barrera; pendiente de evidencia externa. |
| RNF07 | Al menos 95 % de operaciones de pago <3 s | CU04 | Lotes secuenciales de 200 consultas y registros en memoria. | `CP-CU04-040/041` y `CP-POST-PERF-005/006` miden p95 local. El umbral de 3 s continúa `[VALIDAR]`; no implica rendimiento de producción. |
| RNF08 | Imágenes comprimidas ≤300 KB antes de KYC | CU01 | El servicio valida el tamaño entregado por el compresor. | `CP-CU01-010/014` y `CP-POST-008/009` comprueban límites con dobles; no miden compresión real del dispositivo. |
| RNF09 | Persistencia local durante 24 h sin conexión | CU02 | El repositorio de pruebas está en memoria; el borrador tiene vigencia de 72 h. | `CP-CU02-028/029` y `CP-POST-025/026` comprueban recuperación/expiración de borrador, no persistencia offline por 24 h. |
| RNF10 | Comprobante legible generado y enviado <30 s | CU04 | El generador y notificador son simulados; una ampliación mide el generador por separado. | `CP-CU04-023/042/044` comprueban comportamiento simulado; `CP-POST-PERF-007` mide generación directa. Ninguno demuestra legibilidad visual ni entrega externa. |
| RNF11 | Bitácora append-only e inmutable | CU03, CU04 | `EventoAuditoria` es inmutable; la bitácora es en memoria. | `CP-CU03-024/CP-CU04-032` comprueban objeto/evento en memoria, no almacenamiento durable ni retención. |

El diseño y la matriz vinculan los 11 RNF con casos y verificaciones previstas;
esa trazabilidad no equivale a validación efectiva. La fuente normativa original
de los RNF no está disponible en el repositorio. Los estados y el alcance de la
evidencia obtenida se detallan en [`docs/04_validacion.md`](docs/04_validacion.md).

---

## 9. Matriz GRASP consolidada

| Patrón | CU01 | CU02 | CU03 | CU04 | Evidencia principal |
|---|---|---|---|---|---|
| **Controller** | `ControladorRegistrarCliente` | `ControladorSolicitarCredito` | `ControladorEvaluarSolicitud` | `ControladorPagarCuota` | Un controlador por caso de uso, delgado. |
| **Creator** | `ServicioRegistroCliente` crea `Cliente` | `Cliente` crea `Solicitud`; `Solicitud` crea `Credito` | `Solicitud` crea `Evaluacion` | `ServicioPagoCuota` crea `Pago`; `Credito` crea `Cuota` | Contenedor/agregador crea la parte. |
| **Information Expert** | `Cliente` (KYC) | `Solicitud` (cupo), `Credito` (saldo) | `Evaluacion`, `MotorScoring` | `Credito`, `Cuota`, `Pago` | Cada clase calcula con sus datos. |
| **Polymorphism** | `ProveedorKYC` | `PoliticaCupo` | `ConsultorListas`, `ConsultorCentral` | `GeneradorComprobante`, `Notificador` | Variantes intercambiables. |
| **Pure Fabrication** | Repos, OTP, compresor | Simulador, calculadora, panel | Evaluador, scoring, configuración | Servicios de pago, conciliación, mora | Servicios inventados, sin estado de negocio. |
| **Indirection** | Puertos KYC/OTP | `PublicadorEventos` | Puertos de listas/central | Puertos de notificación/comprobante | Interfaz intermedia. |
| **Protected Variations** | Proveedor, cifrado, compresor | Política de cupo, reloj | Umbral, timeout, proveedores | Canales, formatos, calendario | Puntos de cambio aislados. |
| **Low Coupling** | Controlador → servicio | Servicio → puertos | Servicio → puertos | Controlador → dos fachadas | Dependencias mínimas. |
| **High Cohesion** | Registro/KYC | Panel separado | Scoring/decisión/orquestación | Registro/conciliación/mora | Una razón para cambiar por clase. |

**Patrones no aplicados deliberadamente:** Singleton (el sistema se inyecta, no hay estado global), Factory abstracta (no hay familias de productos), Observer completo (el bus de eventos cubre la necesidad sin infraestructura extra). Se documentan como descartados para no sobre-diseñar.

---

## 10. Diseño de pruebas que habilita esta arquitectura

> Esta sección define **qué** se probará y **cómo** la arquitectura lo hace posible. Los casos concretos, sus datos y sus IDs se escriben en la Fase 2, antes del código, y se congelan.

### 10.1 Niveles y técnicas

| Nivel | Objetivo | Técnica | Ejemplo de operación | CU |
|---|---|---|---|---|
| Unidad | Reglas de dominio aisladas | Particiones de equivalencia, valores límite, tablas de decisión, transición de estados, V(G) | `Solicitud.respeta_limite`, `Cliente.registrar_intento_kyc`, `Pago.confirmar` | Todos |
| Componente | Servicio + repos + dobles de puertos | Caja negra sobre la interfaz del servicio; dobles configurables | `ServicioRegistroCliente.registrar`, `ServicioEvaluacionSolicitud.evaluar` | Todos |
| Sistema | Controlador + sistema completo en memoria | Flujo de aceptación de punta a punta | `ControladorPagarCuota.registrar_pago` | Todos |
| Regresión | Que lo anterior siga pasando | Suite completa | `pytest` | Todos |
| Rendimiento | Latencia por operación y carga planificada | Lotes secuenciales acelerados; tasa, errores, percentiles; escenario sostenido planificado | 500 evaluaciones en lote y plan de 500/h durante 3600 s; concurrencia 1 en evidencia local | CU03, CU04 |
| Usuario | Alfa, beta y aceptación | Criterios documentados; el acuerdo formal no está acreditado | 9/10 clientes sin ayuda en <10 min | CU01, CU02, CU04 |
| Camino | Cobertura de decisiones | Grafo de flujo, V(G), conjunto básico | `EvaluadorRiesgo.decidir` (V(G)=4) | Todos |

### 10.2 Estructura de `tests/` y convención de IDs

```text
tests/
  conftest.py                 Fixtures: reloj fijo, generador de IDs, sistema en memoria.
  unit/
    test_cu01_registro.py
    test_cu02_solicitud.py
    test_cu03_evaluacion.py
    test_cu04_pago.py
  component/
    test_cu01_registro_componente.py
    ...
  system/
    test_cu01_sistema.py
    ...
  performance/
    test_rendimiento.py
  acceptance/
    criterios_aceptacion.md
  trazabilidad/
    matriz_cp.csv
```

Cada prueba lleva en el nombre o en el docstring su ID `CP-CUxx-nnn` y el RF/RNF que verifica. Ejemplo:

```python
def test_cp_cu02_007_rechaza_monto_sobre_tres_veces_el_ingreso():
    """CP-CU02-007 | RF07 | Partición inválida: monto > 3 * ingreso."""
```

### 10.3 Congelamiento de las pruebas

Antes de escribir la primera línea de producción:

1. Se crea el repositorio Git y se hace un commit solo con `tests/`.
2. Se genera `tests/FROZEN.sha256` con el hash de cada archivo de prueba.
3. El agente de construcción recibe el diseño y `tests/`, pero no puede modificar `tests/`.
4. Al finalizar, se comparan los hashes y el commit. Si un archivo cambió, el resultado de esa prueba no cuenta hasta que el grupo justifique el cambio en el informe.
5. Si una prueba está mal, se marca `[VALIDAR]` y se explica; no se “arregla” para que pase.

### 10.4 Plan de rendimiento

| RNF | Operación | Perfil / carga | Métrica | Criterio |
|---|---|---|---|---|
| RNF01 | Decisión y notificación | Lote acelerado de 500, secuencial, concurrencia 1 | P95 local de decisión + notificación | P95 <30 s; sin extrapolar a producción |
| RNF03 | Evaluaciones por hora | Plan sostenido de 3600 s; 500 llegadas uniformes cada 7,2 s, concurrencia 1 | Iniciadas, completadas, fallidas/perdidas, tasa observada y P95 | 500 completadas en la ventana, 0 fallidas/perdidas; no ejecutado. Disponibilidad ≥99,5 % pendiente |
| RNF07 | Consultas y registros de pago | Lotes separados de 200, secuenciales, concurrencia 1 | P95 por operación | P95 <3 s `[VALIDAR]`; umbral no aprobado normativamente |
| RNF10 | Generación de comprobante | Lote separado de 200 llamadas directas al generador, concurrencia 1 | P95 de generación; envío se informa aparte | P95 <30 s en adaptador simulado; legibilidad y entrega externa no medidas |

El perfil operacional de la guía (55 % consultas, 25 % pagos, 15 % solicitudes, 5 % otras) se conserva como supuesto `[VALIDAR con comercial]`, no como carga ejecutada. Los lotes acelerados se miden con `tools/medir_rendimiento.py`; el escenario RNF03 de una hora es un plan y no se ejecutó. No se implementa concurrencia porque la composición académica usa repositorios/adaptadores en memoria y no representa contención real. Se reportan operaciones iniciadas/completadas/fallidas, tiempo total, tasa observada, media, P95 de rango más próximo (`ceil(0.95*n)`) y máximo. Las mediciones no son evidencia de producción.

### 10.5 Plan de pruebas de usuario

| Tipo | Quién | Dónde / cuándo | Criterio |
|---|---|---|---|
| Alfa | 3 asesores comerciales | Con el equipo, una semana | Detectar problemas de flujo y claridad de la tasa (RF13) antes de la beta. |
| Beta | 20 tiendas aliadas | En su entorno, un mes | Medir registro de pagos, comprobante y bloqueo de recordatorios en condiciones reales. |
| Aceptación | Comercial, riesgo y tesorería | Con datos propios, antes de la entrega | 9/10 clientes terminan la solicitud sin ayuda en <10 min `[VALIDAR]`; ningún pago se pierde; la cajera registra en <2 min; tesorería concilia en T+1. |

Las seis etapas de aceptación (criterios, planear, derivar, ejecutar, negociar, aceptar/rechazar) se documentan en `tests/acceptance/criterios_aceptacion.md` en la Fase 2. Ese archivo conserva criterios y un proceso previsto; no se encontró acta que acredite acuerdo formal, sesiones alfa/beta o aceptación de negocio.

### 10.6 Plan de prueba del camino

| CU | Operación | Decisiones previstas | V(G) prevista | Caminos |
|---|---|---|---|---|
| CU01 | `Cliente.registrar_intento_kyc` | `exitoso`, `intentos >= 3` | 3 | valida; falla y queda pendiente; falla y pasa a revisión |
| CU02 | `Solicitud.respeta_limite` | límite por ingreso, tope absoluto | 3 | rechazo por ingreso; rechazo por tope; aceptación |
| CU03 | `EvaluadorRiesgo.decidir` | listas, central disponible, puntaje | 4 | coincidencia; timeout; puntaje bajo; aprobación |
| CU04 | `Cuota.valor_pendiente` | `estado == PAGADA` | 2 | pendiente; pagada |
| CU04 | `Pago.confirmar` (extra) | estado, monto suficiente | 3 | confirma; rechaza por estado; rechaza por monto |

Para que el cálculo coincida con el diseño, `Cliente.registrar_intento_kyc` no tendrá una guarda adicional de estado (el servicio impide llamarlo después de validado), `Solicitud.respeta_limite` tendrá exactamente dos comparaciones y `Pago.confirmar` no tendrá validaciones adicionales fuera de las dos decisiones declaradas. Cualquier guarda extra se reflejará en el grafo y en el número de casos.

La Fase 2 dibujará el grafo de flujo real, calculará V(G) por regiones, por aristas−nodos+2 y por predicados+1, y verificará que los tres resultados coincidan. La salida esperada de cada camino sale del RF, no del código.

### 10.7 Datos de fixture y determinismo

| Dato | Valor | Uso |
|---|---|---|
| Documento | `1000000001` | Cliente de pruebas |
| Ingreso mensual | `$1.000.000` | RF07/RF08 |
| Tope | `$2.000.000` | RF07/RF08 |
| Monto válido | `$1.500.000` | Camino feliz |
| Monto sobre ingreso | `$3.100.000` | Rechazo por 3× |
| Monto sobre tope | `$2.100.000` con ingreso `$1.000.000` | Rechazo por tope |
| Tasa mensual | `2,00 %` `[VALIDAR]` | Simulación y amortización |
| Plazo | `12` meses | Simulación |
| Fecha base | `2026-01-15T10:00:00Z` | Reloj fijo |
| Puntaje mínimo | `600` `[VALIDAR]` | Evaluación |
| Mora | `3` y `7` días | RF06 |

---

## 11. Supuestos y ambigüedades `[VALIDAR]`

**RF09 confirmado por el usuario el 2026-12-03:** el umbral se calcula sobre el capital original amortizado; menos del 80 % bloquea y 80 % o más permite solicitar. Esta confirmación resuelve el supuesto A03.

| ID | Supuesto | Impacto | Responsable de validar | Tratamiento en pruebas |
|---|---|---|---|---|
| A01 | RF07 es inclusivo: `≤ 3 × ingreso` y `≤ $2.000.000`. | Cambia el borde de aceptación. | Riesgo | Límites exactos y un peso arriba. |
| A02 | RF08 mantiene el tope de $2.000.000; solo sube el multiplicador a 4. | Un cliente con historial no puede superar 2 M. | Riesgo | Caso con 4× > 2 M y tope. |
| A04 | Puntaje mínimo = 600, parametrizable. | Aprueba/rechaza. | Riesgo | 599, 600, 1000. |
| A05 | Fórmula de scoring determinista, documentada, no normativa. | Puntajes de fixture. | Riesgo | Rango, monotonía, fixture. |
| A06 | RF21: un `Pago` para N cuotas, `distribucion_pendiente=True`. | Saldo y confirmación. | Tesorería | Dos cuotas, un pago, sin distribución. |
| A07 | “Hasta 2 reintentos” = 3 intentos totales. | Estado final del cliente. | Cumplimiento | 1.º, 2.º y 3.er fallo. |
| A08 | Amortización francesa, tasa mensual 2,00 % de fixture. | Cuota y total. | Tesorería | Cuota conocida, total, redondeo. |
| A09 | RF05 “pendiente” = `ENVIADA` o `PENDIENTE_DOCUMENTOS`, filtrado por zona. | Panel del asesor. | Comercial | Solo pendientes y zona. |
| A10 | RF15: borrador 72 h, estado `PENDIENTE_DOCUMENTOS`. | Recuperación de datos. | Comercial | 71 h y 73 h. |
| A11 | RF23/RF24: sin crédito activo se bloquea; con varios se exige selección. | Flujo de caja. | Cobranza | 0, 1 y 2 créditos. |
| A12 | Plazo de conciliación = un día hábil, sin festivos. | RF25/RF26. | Tesorería | Viernes → lunes; sábado/domingo. |
| A13 | RNF09 se limita al borrador y la vigencia en backend; la persistencia local es del dispositivo. | Cobertura del RNF. | Arquitectura | Prueba parcial y aceptación móvil. |
| A14 | RNF02 se implementa con un puerto de cifrado; en el entorno académico el adaptador es simulado. | Auditoría de seguridad. | Arquitectura | Prueba de componente del puerto e inspección. |
| A15 | RNF07 (3 s) está marcado `[VALIDAR]` en el consolidado. | Umbral de rendimiento. | Comercial | p95 con umbral parametrizable. |
| A16 | Se agrega `zona` al cliente para RF05. | Filtro del panel. | Comercial | Zona propia vs. ajena. |
| A17 | `Pago` tiene estados `EN_CONCILIACION`, `CONFIRMADO`, `RECHAZADO`; PSE queda como extensión. | Flujo de pago. | Tesorería | Solo efectivo en el camino crítico. |
| A18 | El comprobante PDF se genera con stdlib; si no, texto equivalente. | RF22/RNF10. | Producto | PDF con encabezado y contenido; fallback. |

---

## 12. Riesgos de diseño y mitigaciones

| Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|
| Ambigüedad de RF07/RF08/RF09/RF21 | Alta | Alto | Defaults marcados `[VALIDAR]`, parametrizados y con pruebas de borde. |
| Fórmula de scoring inventada | Alta | Medio | Documentarla como `[VALIDAR]`; probar propiedades, no valores absolutos. |
| Sobre-diseño por aplicar los nueve patrones | Media | Medio | Aplicar solo donde hay una variación real; patrones descartados documentados. |
| Acoplamiento oculto CU02→CU03 | Media | Medio | `PublicadorEventos`; el sistema puede evaluar de forma síncrona o asíncrona. |
| Falsos positivos por dobles demasiado simples | Media | Alto | Pruebas de sistema con adaptadores en memoria realistas; pruebas de contrato de puertos. |
| Redondeo de dinero | Media | Alto | `Decimal`, `ROUND_HALF_UP`, última cuota ajustada, pruebas de suma exacta. |
| Fechas y festivos | Media | Medio | `Reloj` inyectado; días hábiles sin festivos, marcado `[VALIDAR]`. |
| Rendimiento no representativo | Alta | Medio | Declarar entorno, usar percentiles, no afirmar producción. |
| Pruebas modificadas durante la construcción | Media | Alto | Git + `FROZEN.sha256`; revisión obligatoria. |
| Cobertura aparente de RNF no funcionales | Media | Alto | Separar “verificado con pytest” de “verificación externa/inspección”. |

---

## 13. Checklist de la Fase 1

- [x] Los cuatro casos de uso están especificados con actor, precondiciones, postcondiciones, RF y RNF.
- [x] Cada CU tiene DSS principal y al menos un DSS alternativo en Mermaid.
- [x] Cada CU tiene diagrama de clases de participación.
- [x] El dominio tiene diagrama de clases global y diccionario.
- [x] Cada CU tiene tabla GRASP con clase, operación, decisión, justificación y alternativa descartada.
- [x] Hay matriz CU → RF/RNF → clase → operación → nivel de prueba.
- [x] Los 26 RF y los 11 RNF están mapeados, con salvedades explícitas.
- [x] Las decisiones de testabilidad (reloj, IDs, puertos, repos, bitácora, eventos) están definidas.
- [x] Los supuestos ambiguos están marcados `[VALIDAR]` con responsable y tratamiento.
- [x] El orden “pruebas antes de construir” quedó corregido y documentado.
- [ ] Aprobación del grupo/docente para pasar a la Fase 2.
- [ ] Validación de renderizado de los diagramas (se ejecuta al cierre de esta fase).

---

## 14. Correspondencia con la rúbrica del trabajo final

| Criterio | Peso | Dónde se cubre en este documento | Evidencia para la entrega |
|---|---|---|---|
| Especificación (I–III) | 15 % | Secciones 4–7 y 8 | CU, RF/RNF, DSS, clases y GRASP coherentes. |
| Pruebas antes de construir (IV) | 30 % | Sección 10 y Fase 2 | `tests/` congelado antes del código; IDs CP; matriz. |
| Rendimiento, usuario y camino | 15 % | Secciones 10.4–10.6 | Plan de carga con percentiles, criterios de aceptación y V(G). |
| Construcción con agente | 15 % | Fase 3 | Prompts, plan aprobado, ciclos cortos y `pytest` después de cada cambio. |
| Validación | 15 % | Fase 4 | Pruebas ejecutadas sin modificar; análisis de fallas. |
| Recomendaciones y conclusiones | 10 % | Fase 5 | Qué funcionó, qué no, qué harían distinto y qué aprendieron. |

---

## 15. Nota de cierre de la fase

Este documento no afirma que el sistema esté construido ni que las pruebas hayan pasado. Su función es fijar el contrato de diseño que la Fase 2 convertirá en pruebas ejecutables y la Fase 3 en código. Cualquier cambio posterior en una clase, un mensaje del DSS o una regla de negocio debe actualizar este documento y explicar su impacto en la matriz de trazabilidad.

## Apéndice retrospectivo — complejidad verificada después de construir

Este apéndice no cambia la intención ni los supuestos originales de la Fase 1.
La Fase 1 documentó complejidad **prevista**; el análisis post-construcción de
la corrección 12 se calculó desde el código vigente y cuenta las condiciones
`if`/`elif` y el ciclo `for` como decisiones. El resultado de
`Pago.confirmar` es V(G)=4, no el valor previsto 3: el ciclo de marcado de
cuotas agrega una decisión de iteración. El resumen de las cinco operaciones,
los grafos, las rutas factibles y la evidencia de pruebas está en
[`docs/02_diseno_pruebas.md`](02_diseno_pruebas.md) y
[`docs/04_validacion.md`](04_validacion.md).

La suite existente cubre los caminos factibles analizados; no se añadió ni
modificó una prueba histórica. La salida de cero iteraciones en `Pago.confirmar`
es estructural, pero contradice la invariante de que un pago debe contener al
menos una cuota; la mutabilidad de la lista se conserva como limitación
observada, no como un estado válido probado.

