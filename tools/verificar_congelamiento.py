"""Compara la suite actual con tests/FROZEN.sha256 vigente."""

from __future__ import annotations

from pathlib import Path

from congelamiento import (
    analizar_manifiesto,
    comparar_inventarios,
    inventariar_suite,
)

RAIZ = Path(__file__).resolve().parents[1]
MANIFIESTO = RAIZ / "tests" / "FROZEN.sha256"


def main() -> int:
    if not MANIFIESTO.is_file():
        print("No existe tests/FROZEN.sha256")
        return 2

    try:
        esperado = analizar_manifiesto(MANIFIESTO.read_text(encoding="utf-8"))
        actual = inventariar_suite(RAIZ)
    except (OSError, UnicodeError, ValueError) as error:
        print(f"No se pudo verificar el manifiesto vigente: {error}")
        return 2

    diferencias = comparar_inventarios(esperado, actual)
    total = sum(len(rutas) for rutas in diferencias.values())
    for estado, etiqueta in (
        ("modificados", "MODIFICADOS"),
        ("eliminados", "ELIMINADOS"),
        ("agregados", "AGREGADOS"),
    ):
        rutas = diferencias[estado]
        print(f"{etiqueta} ({len(rutas)}):")
        for ruta in rutas:
            print(f"  {ruta}")

    if total:
        print(
            f"Suite distinta del manifiesto vigente: {total} "
            "diferencia(s)."
        )
        return 1

    print(
        f"Integridad vigente verificada: {len(esperado)} archivos coinciden."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
