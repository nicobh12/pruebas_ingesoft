"""Verifica que los archivos de tests/ no hayan cambiado desde el congelamiento."""

from __future__ import annotations

import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TESTS = RAIZ / "tests"
MANIFIESTO = TESTS / "FROZEN.sha256"


def sha256(archivo: Path) -> str:
    digest = hashlib.sha256()
    with archivo.open("rb") as manejador:
        for bloque in iter(lambda: manejador.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def main() -> int:
    if not MANIFIESTO.exists():
        print("No existe tests/FROZEN.sha256")
        return 2

    errores = 0
    for linea in MANIFIESTO.read_text(encoding="utf-8").splitlines():
        if not linea.strip():
            continue
        esperado, ruta = linea.split("  ", 1)
        archivo = RAIZ / ruta
        if not archivo.exists():
            print(f"FALTA  {ruta}")
            errores += 1
            continue
        actual = sha256(archivo)
        if actual != esperado:
            print(f"CAMBIO {ruta}")
            errores += 1

    if errores:
        print(f"{errores} archivo(s) alterado(s) o faltante(s).")
        return 1

    print("Congelamiento intacto.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
