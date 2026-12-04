# Registro de estados históricos de pruebas

Este registro identifica estados de referencia locales para recuperar los
manifiestos y archivos de prueba tal como existían en cada commit. Las
referencias son etiquetas anotadas y no alteran commits. Se crearon primero
localmente; su publicación remota es una operación separada y su resultado se
documenta en el cierre final.

## Estados preservados

| Estado | Commit | Referencia local | Interpretación |
|---|---|---|---|
| Congelamiento original | `03c4fd4d3e02e0c3b24ca9824b6257f427fedf38` | `audit/estados/03c4fd4-congelamiento-original` | Suite original y manifiesto congelados antes de construir. |
| Primera implementación | `a12ac4e51c24832b2d15aa746a5774dc415da961` | `audit/estados/a12ac4e-primera-implementacion` | Implementación inicial contrastada con la suite original. |
| Suite corregida | `183c9bacb7dbc7fbd2057e62abb46ffdc0980dc5` | `audit/estados/183c9ba-suite-corregida` | Estado posterior a corregir la preparación de CP-CU04-044/045 y regenerar el manifiesto. |
| Estado auditado | `3b45f085eeac1ba1c76a4d90421a9fa4659918e2` | `audit/estados/3b45f08-validacion-125-aprobadas` | Estado documentado con 125 pruebas aprobadas. |

Las referencias preservan estos commits y permiten recuperarlos aun si cambia la
rama de trabajo. No deben confundirse con una prueba de que los tests nunca
cambiaron: la transición de la suite original a la corregida está registrada
en `183c9ba`.

## Suites y límites de interpretación

- **Suite original:** la suite del commit `03c4fd4`, con su propio
  `tests/FROZEN.sha256`. Es la referencia preconstrucción.
- **Primera implementación:** el commit `a12ac4e` representa el código inicial;
  la suite relevante para comparar es la preservada en ese mismo commit.
- **Suite corregida:** el commit `183c9ba` contiene cambios únicamente en la
  preparación redundante de CP-CU04-044/045 y un import, según el diff auditado.
  Las aserciones se mantuvieron; el manifiesto se regeneró y constituye una
  nueva referencia de hashes, no el manifiesto original.
- **Estado auditado:** `3b45f08` preserva el estado posterior reportado con
  125 pruebas aprobadas. El resultado registrado se refiere a esa suite vigente.
- **Ampliaciones futuras:** toda prueba nueva o cambio posterior a estos estados
  es una ampliación posterior a la construcción. Debe quedar en commits nuevos
  y no presentarse como parte de la suite original ni de la corregida. Estas
  etiquetas no se mueven para representar ampliaciones futuras.

## Recuperación y comparación

Ejecutar desde la raíz del repositorio en PowerShell. Los archivos ZIP se crean
en `%TEMP%` y contienen la carpeta `tests/` del commit indicado, incluido el
manifiesto que existía en ese estado:

```powershell
git show audit/estados/03c4fd4-congelamiento-original:tests/FROZEN.sha256
git archive --format=zip --output="$env:TEMP\tests-03c4fd4-original.zip" audit/estados/03c4fd4-congelamiento-original tests

git show audit/estados/a12ac4e-primera-implementacion:tests/FROZEN.sha256
git archive --format=zip --output="$env:TEMP\tests-a12ac4e-implementacion.zip" audit/estados/a12ac4e-primera-implementacion tests

git show audit/estados/183c9ba-suite-corregida:tests/FROZEN.sha256
git archive --format=zip --output="$env:TEMP\tests-183c9ba-corregida.zip" audit/estados/183c9ba-suite-corregida tests

git show audit/estados/3b45f08-validacion-125-aprobadas:tests/FROZEN.sha256
git archive --format=zip --output="$env:TEMP\tests-3b45f08-auditada.zip" audit/estados/3b45f08-validacion-125-aprobadas tests
```

Para inspeccionar las diferencias de la suite entre estados:

```powershell
git diff audit/estados/03c4fd4-congelamiento-original audit/estados/183c9ba-suite-corregida -- tests
git diff audit/estados/183c9ba-suite-corregida audit/estados/3b45f08-validacion-125-aprobadas -- tests
```

## Herramientas de integridad

Desde la raíz del repositorio:

```powershell
python tools/verificar_congelamiento.py
python tools/verificar_suite_historica.py
python -m unittest discover -s tools/tests -v
```

- `verificar_congelamiento.py` compara el inventario actual con el manifiesto
  vigente y muestra por separado archivos modificados, eliminados y agregados.
- `verificar_suite_historica.py` recupera el manifiesto y los archivos del
  commit original, compara además con `183c9ba`, y clasifica las diferencias
  verificadas en ese commit como históricas reconocidas. Cualquier divergencia
  respecto a `183c9ba`, incluido un manifiesto regenerado posteriormente, se
  informa como cambio nuevo.
- Las herramientas excluyen únicamente `FROZEN.sha256` (manifiesto generado),
  directorios `__pycache__` y `.pytest_cache`, y archivos `.pyc`/`.pyo`.
  El manifiesto vigente se valida aparte; los históricos se leen directamente
  desde sus commits Git.
- `congelar_pruebas.py` no escribe sin autorización explícita. Para actualizar
  únicamente el manifiesto vigente, ejecute
  `python tools/congelar_pruebas.py --update-current`. Esto no cambia ni
  reemplaza la referencia original de `03c4fd4`.

El verificador histórico termina con código 0 si no hay cambios nuevos desde
`183c9ba`, 1 si los detecta y 2 si no puede leer o validar las referencias
históricas. Las pruebas independientes de las herramientas viven en
`tools/tests/`, fuera de la suite histórica `tests/`.

## Evidencia de reproducción posterior

El commit `a12ac4e` se reprodujo posteriormente en un worktree detached, sin
cambiar `main`. La suite dio 123 aprobadas y 2 fallidas; las ejecuciones
individuales de CP-CU04-044 y CP-CU04-045 confirmaron `DocumentoDuplicado`
durante la preparación. No son logs originales de la construcción.

Los reportes de texto, trazas completas, tres archivos JUnit y metadatos están
en [`evidencia/reproduccion_a12ac4e/`](evidencia/reproduccion_a12ac4e/). Los
archivos están preservados íntegramente. El `.gitattributes` local impide
normalizar sus saltos de línea y evita tratar espacios al final de las líneas
de traza como errores de whitespace; los datos no se editaron. Los detalles
del entorno y las limitaciones de la comparación se describen en
[`04_validacion.md`, sección 8](04_validacion.md).
