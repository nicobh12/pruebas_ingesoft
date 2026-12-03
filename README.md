# Trabajo final IS714 — Plataforma FinTech de microcréditos

## Estado actual

| Fase | Estado | Entregable |
|---|---|---|
| 0. Selección de casos de uso | Completada y aprobada | CU01 Registrar cliente, CU02 Solicitar crédito, CU03 Evaluar solicitud, CU04 Pagar cuota. |
| 1. Especificación y diseño GRASP | Completada y aprobada | [`docs/01_diseno_grasp.md`](docs/01_diseno_grasp.md) |
| 2. Diseño de pruebas y `tests/` congelados | Completada y aprobada | [`docs/02_diseno_pruebas.md`](docs/02_diseno_pruebas.md), `tests/` y `tests/FROZEN.sha256`. |
| 3. Construcción con el agente | Completada; 123/125 en verde y 2 casos `[VALIDAR]` | `src/` completo y [`docs/03_reporte_fase3.md`](docs/03_reporte_fase3.md). |
| 4. Validación | Pendiente de aprobación | Reporte de ejecución de pytest y decisión sobre el hallazgo `[VALIDAR]`. |
| 5. Informe final | Pendiente | `TRABAJO_FINAL.md` con las 11 secciones. |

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

La suite está deliberadamente en rojo: `src/` todavía no existe. Ese es el estado
esperado de la Fase 2. La Fase 3 construye el código sin modificar `tests/`.

## Contenido de la Fase 3

- `src/domain/`, `src/application/` y `src/infrastructure/` implementados con
  biblioteca estándar y puertos/adaptadores en memoria.
- `python -m pytest -q`: 125 casos recolectados, 123 en verde y 2 en rojo.
- Los dos fallos son de aceptación (`CP-CU04-044` y `CP-CU04-045`) y se deben a
  que las pruebas registran dos veces el mismo documento; `CP-CU01-013` exige
  `DocumentoDuplicado` para ese mismo escenario. La contradicción está
  documentada como `[VALIDAR]` en
  [`docs/03_reporte_fase3.md`](docs/03_reporte_fase3.md), sin tocar `tests/`.
- `python tools/verificar_congelamiento.py` → `Congelamiento intacto.`

Comandos:

```powershell
python -m pytest -q
python tools/verificar_congelamiento.py
```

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
