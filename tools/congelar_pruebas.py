"""Crea o actualiza explícitamente el manifiesto vigente de la suite.

Uso:
    python tools/congelar_pruebas.py --update-current

El congelamiento original se conserva en Git en el commit 03c4fd4; este
comando solo puede escribir tests/FROZEN.sha256 en el checkout actual.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from congelamiento import (
    crear_contenido_manifiesto,
    inventariar_suite,
    escribir_manifiesto,
)

RAIZ = Path(__file__).resolve().parents[1]
MANIFIESTO = RAIZ / "tests" / "FROZEN.sha256"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--update-current",
        action="store_true",
        help="escribe/reemplaza explícitamente solo tests/FROZEN.sha256 vigente",
    )
    args = parser.parse_args(argv)

    if not args.update_current:
        print(
            "No se modificó ningún archivo. Para crear o reemplazar "
            "explícitamente el manifiesto vigente, use --update-current."
        )
        return 2

    try:
        inventario = inventariar_suite(RAIZ)
        contenido = crear_contenido_manifiesto(inventario)
        escribir_manifiesto(MANIFIESTO, contenido, actualizar=True)
    except OSError as error:
        print(f"No se pudo escribir el manifiesto vigente: {error}")
        return 2

    print(
        f"Manifiesto vigente actualizado: {len(inventario)} archivos en "
        f"{MANIFIESTO.relative_to(RAIZ)}."
    )
    print(
        "El congelamiento original no se modificó; se recupera desde "
        "03c4fd4 con Git."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
