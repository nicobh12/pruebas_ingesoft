"""Genera tests/FROZEN.sha256 con los hashes de la suite congelada.

Uso:
    python tools/congelar_pruebas.py
"""

from __future__ import annotations

import hashlib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
TESTS = RAIZ / "tests"
MANIFIESTO = TESTS / "FROZEN.sha256"
EXCLUIDOS = {"FROZEN.sha256"}


def sha256(archivo: Path) -> str:
    digest = hashlib.sha256()
    with archivo.open("rb") as manejador:
        for bloque in iter(lambda: manejador.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def main() -> None:
    archivos = [
        archivo
        for archivo in TESTS.rglob("*")
        if archivo.is_file()
        and "__pycache__" not in archivo.parts
        and archivo.name not in EXCLUIDOS
    ]
    archivos.sort(key=lambda archivo: archivo.relative_to(RAIZ).as_posix())
    lineas = [
        f"{sha256(archivo)}  {archivo.relative_to(RAIZ).as_posix()}"
        for archivo in archivos
    ]
    MANIFIESTO.write_text("\n".join(lineas) + "\n", encoding="utf-8")
    print(f"{len(lineas)} archivos congelados en {MANIFIESTO.relative_to(RAIZ)}")


if __name__ == "__main__":
    main()
