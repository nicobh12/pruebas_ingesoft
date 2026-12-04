# Trabajo final IS714 — Plataforma FinTech de microcréditos

## Estado actual

| Fase | Estado | Entregable |
|---|---|---|
| 0. Selección de casos de uso | Completada y aprobada | CU01 Registrar cliente, CU02 Solicitar crédito, CU03 Evaluar solicitud, CU04 Pagar cuota. |
| 1. Especificación y diseño GRASP | Completada y aprobada | [`docs/01_diseno_grasp.md`](docs/01_diseno_grasp.md) |
| 2. Diseño de pruebas y `tests/` congelados | Completada y aprobada | [`docs/02_diseno_pruebas.md`](docs/02_diseno_pruebas.md), matriz histórica y [`docs/trazabilidad_consolidada.csv`](docs/trazabilidad_consolidada.csv). |
| 3. Construcción con el agente | Completada; 125/125 en verde | `src/` completo y [`docs/03_reporte_fase3.md`](docs/03_reporte_fase3.md). |
| 4. Validación | Completada; 125/125 y rendimiento medido | [`docs/04_validacion.md`](docs/04_validacion.md). |
| 5. Informe final | Completada; pendiente aprobación de entrega | [`TRABAJO_FINAL.md`](TRABAJO_FINAL.md) con las 11 secciones y [`docs/05_bitacora_agente.md`](docs/05_bitacora_agente.md). |

## Contenido de la Fase 1

- Especificación de los cuatro casos de uso con RF/RNF trazados al consolidado.
- DSS principal y alternativo por caso de uso, en Mermaid.
- Diagrama de clases del dominio y diagramas de participación por CU.
- Tablas GRASP con clase, operación, justificación y alternativa descartada.
- Matriz CU → RF/RNF → clase → operación → nivel de prueba.
- Decisiones de testabilidad: reloj, IDs, puertos, repositorios en memoria, bitácora append-only y bus de eventos.
- Supuestos ambiguos marcados `[VALIDAR]`.

## Contenido de la Fase 2

- 125 casos de prueba con IDs `CP-CU01-001` a `CP-CU04-045`.
- 62 de unidad, 43 de componente, 12 de sistema, 4 de rendimiento y 4 de aceptación.
- `tests/trazabilidad/matriz_cp.csv` generado desde los docstrings de las pruebas.
- `tests/acceptance/criterios_aceptacion.md` con las seis etapas y los criterios medibles.
- `tests/FROZEN.sha256` con 27 archivos congelados.
- Commit de congelamiento: `03c4fd4` (solo `tests/`).
- La matriz histórica [`tests/trazabilidad/matriz_cp.csv`](tests/trazabilidad/matriz_cp.csv)
  permanece intacta. La matriz consolidada
  [`docs/trazabilidad_consolidada.csv`](docs/trazabilidad_consolidada.csv) reúne
  sus 125 casos y 29 escenarios post-construcción, con estado y alcance de evidencia.

En la Fase 2 la suite estaba deliberadamente en rojo: `src/` todavía no existía.
Ese fue el estado esperado. La primera iteración de la Fase 3 construyó el
código sin modificar `tests/`; después se corrigió la preparación redundante
de CP-CU04-044/045 en `183c9ba`, sin cambiar sus aserciones. El registro
histórico distingue la suite original de la corregida.

## Contenido de la Fase 3

- `src/domain/`, `src/application/` y `src/infrastructure/` implementados con
  biblioteca estándar y puertos/adaptadores en memoria.
- `python -m pytest -q`: 125 casos recolectados y 125 en verde.
- Se corrigieron dos pruebas de aceptación (`CP-CU04-044` y `CP-CU04-045`) que
  registraban dos veces el mismo documento y contradecían `CP-CU01-013`. La
  corrección se hizo con aprobación explícita y se documenta en
  [`docs/03_reporte_fase3.md`](docs/03_reporte_fase3.md).
- `tests/FROZEN.sha256` regenerado (27 archivos) y verificado:
  `Congelamiento intacto.`

## Contenido de la Fase 4

- `python -m pytest -q`: 125/125 en verde.
- 125 IDs únicos; 62 unidad, 43 componente, 12 sistema, 4 rendimiento y 4
  aceptación.
- Rendimiento medido con `python tools/medir_rendimiento.py`: p95 muy por debajo
  de los umbrales en el entorno académico en memoria.
- Recalculo de V(G) por aristas−nodos+2, regiones y predicados+1 para las cinco
  operaciones medidas.
- Trazabilidad de los 26 RF y 11 RNF; el estado de evidencia distingue pruebas,
  evidencia parcial/simulada, verificaciones externas y pendientes de validación.
- Detalle en [`docs/04_validacion.md`](docs/04_validacion.md).

## Contenido de la Fase 5

- [`TRABAJO_FINAL.md`](TRABAJO_FINAL.md) con las 11 secciones: portada,
  introducción, CU justificados, GRASP, implementación, estrategia, diseño de
  pruebas por CU, matriz de trazabilidad, resultados, conclusiones y anexos.
- 5 bloques Mermaid nuevos validados con `@mermaid-js/mermaid-cli`; los 14 del
  diseño original ya estaban renderizados.
- Resultados finales: 125/125, `Congelamiento intacto.`, V(G) y percentiles.
- Balance del agente, correcciones y recomendaciones en
  [`docs/05_bitacora_agente.md`](docs/05_bitacora_agente.md).
- Portada con `[COMPLETAR: nombres y códigos]` hasta que el grupo los confirme.

Comandos:

```powershell
python -m pytest -q
python tools/verificar_congelamiento.py
python tools/verificar_suite_historica.py
python -m unittest discover -s tools/tests -v
```

`verificar_congelamiento.py` comprueba el manifiesto vigente; `verificar_suite_historica.py`
compara con el commit original `03c4fd4` y reconoce por separado el estado
corregido de `183c9ba`. Para actualizar deliberadamente solo el manifiesto
vigente, use `python tools/congelar_pruebas.py --update-current`. El manifiesto
original se recupera desde Git y no se sobrescribe con ese comando.

## Diagramas

Los bloques Mermaid viven dentro del documento. Para regenerar los archivos `.mmd` y validar que renderizan:

```powershell
python tools/extraer_mermaid.py docs/01_diseno_grasp.md docs/diagramas
Get-ChildItem docs/diagramas/*.mmd | ForEach-Object {
    npx -y @mermaid-js/mermaid-cli -i $_.FullName -o ($_.FullName -replace '\.mmd$','.svg')
}
```

Los 14 diagramas fueron renderizados con `@mermaid-js/mermaid-cli` sin errores.

## Orden de trabajo

La rúbrica asigna 30 % a “pruebas antes de construir”. Por eso el orden es:

1. Diseño (Fase 1).
2. Pruebas escritas y congeladas (Fase 2).
3. Código para hacerlas pasar, sin modificarlas (Fase 3).
4. Ejecución y análisis de fallas (Fase 4).
5. Informe final (Fase 5).

## Requisitos del entorno

- Python 3.13 o superior.
- `pytest` 9.x.
- Solo biblioteca estándar de Python para el código de producción.
- Node.js y `npx` solo para validar los diagramas Mermaid; no son dependencias del proyecto.
