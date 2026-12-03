"""Genera tests/trazabilidad/matriz_cp.csv desde los docstrings de las pruebas.

Uso:
    python tools/generar_matriz_cp.py
"""

from __future__ import annotations

import ast
import csv
import re
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TESTS = RAIZ / "tests"
SALIDA = TESTS / "trazabilidad" / "matriz_cp.csv"
PATRON_ID = re.compile(r"CP-CU(0[1-4])-(\d{3})")

NIVELES = {
    "unit": "Unidad",
    "component": "Componente",
    "system": "Sistema",
    "performance": "Rendimiento",
    "acceptance": "Aceptación",
}

TECNICAS = {
    "unit": "Particiones de equivalencia, valores límite, transición de estados y V(G)",
    "component": "Caja negra sobre servicio, dobles configurables y eventos observables",
    "system": "Flujo punta a punta por controlador sobre sistema en memoria",
    "performance": "Carga, esfuerzo y percentiles (p95)",
    "acceptance": "Criterio de aceptación medible y automatizable",
}

CAMINOS = {
    "CP-CU01-002": "V(G) CU01 camino 1/3: fallo no terminal",
    "CP-CU01-004": "V(G) CU01 camino 2/3: tercer fallo",
    "CP-CU01-005": "V(G) CU01 camino 3/3: éxito",
    "CP-CU02-003": "V(G) CU02 camino 1/3: rechazo por ingreso",
    "CP-CU02-005": "V(G) CU02 camino 2/3: rechazo por tope",
    "CP-CU02-006": "V(G) CU02 camino 3/3: aceptación",
    "CP-CU03-008": "V(G) CU03 camino 1/4: listas",
    "CP-CU03-009": "V(G) CU03 camino 2/4: timeout",
    "CP-CU03-010": "V(G) CU03 camino 3/4: puntaje bajo",
    "CP-CU03-011": "V(G) CU03 camino 4/4: aprobación",
    "CP-CU04-001": "V(G) Cuota.valor_pendiente camino 1/2: pendiente",
    "CP-CU04-002": "V(G) Cuota.valor_pendiente camino 2/2: pagada",
    "CP-CU04-013": "V(G) Pago.confirmar camino 1/3: confirma",
    "CP-CU04-014": "V(G) Pago.confirmar camino 2/3: estado inválido",
    "CP-CU04-015": "V(G) Pago.confirmar camino 3/3: monto insuficiente",
}


def extraer() -> list[dict[str, str]]:
    filas: list[dict[str, str]] = []
    for archivo in sorted(TESTS.rglob("test_*.py")):
        nivel = NIVELES.get(archivo.parent.name, archivo.parent.name)
        modulo = ast.parse(archivo.read_text(encoding="utf-8"))
        for nodo in modulo.body:
            if not isinstance(nodo, ast.FunctionDef) or not nodo.name.startswith("test_"):
                continue
            doc = ast.get_docstring(nodo) or ""
            coincidencia = PATRON_ID.search(doc)
            if not coincidencia:
                continue
            id_cp = coincidencia.group(0)
            partes = [parte.strip() for parte in doc.split("|")]
            requerimiento = partes[1] if len(partes) > 1 else ""
            criterio = partes[2] if len(partes) > 2 else ""
            filas.append(
                {
                    "id_cp": id_cp,
                    "cu": f"CU{coincidencia.group(1)}",
                    "nivel": nivel,
                    "archivo": archivo.relative_to(RAIZ).as_posix(),
                    "prueba": nodo.name,
                    "requerimiento": requerimiento,
                    "tecnica": TECNICAS.get(archivo.parent.name, ""),
                    "camino_vg": CAMINOS.get(id_cp, ""),
                    "criterio": criterio,
                    "automatizada": "sí",
                    "estado_fase2": "congelada",
                }
            )
    filas.sort(key=lambda fila: fila["id_cp"])
    return filas


def main() -> None:
    filas = extraer()
    SALIDA.parent.mkdir(parents=True, exist_ok=True)
    with SALIDA.open("w", encoding="utf-8", newline="") as manejador:
        escritor = csv.DictWriter(
            manejador,
            fieldnames=[
                "id_cp",
                "cu",
                "nivel",
                "archivo",
                "prueba",
                "requerimiento",
                "tecnica",
                "camino_vg",
                "criterio",
                "automatizada",
                "estado_fase2",
            ],
        )
        escritor.writeheader()
        escritor.writerows(filas)
    print(f"{len(filas)} casos escritos en {SALIDA.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
