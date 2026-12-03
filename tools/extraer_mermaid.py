"""Extrae los bloques ```mermaid de un Markdown y los guarda como .mmd.

Uso:
    python tools/extraer_mermaid.py docs/01_diseno_grasp.md docs/diagramas

El nombre de cada archivo incluye el índice y un slug del encabezado anterior.
"""
from __future__ import annotations

import re
import sys
import unicodedata
from pathlib import Path


def slug(texto: str) -> str:
    texto = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    texto = re.sub(r"[^a-zA-Z0-9]+", "-", texto).strip("-").lower()
    return texto[:60] or "diagrama"


def main() -> int:
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    origen = Path(sys.argv[1])
    destino = Path(sys.argv[2])
    destino.mkdir(parents=True, exist_ok=True)
    lineas = origen.read_text(encoding="utf-8").splitlines()
    encabezado = "inicio"
    bloques: list[tuple[str, str]] = []
    dentro = False
    buffer: list[str] = []
    for linea in lineas:
        if linea.startswith("#"):
            encabezado = linea.lstrip("#").strip()
        if linea.strip().startswith("```mermaid"):
            dentro = True
            buffer = []
            continue
        if dentro and linea.strip() == "```":
            bloques.append((encabezado, "\n".join(buffer).rstrip() + "\n"))
            dentro = False
            continue
        if dentro:
            buffer.append(linea)
    for i, (titulo, contenido) in enumerate(bloques, start=1):
        archivo = destino / f"{i:02d}-{slug(titulo)}.mmd"
        archivo.write_text(contenido, encoding="utf-8")
        print(f"{archivo}\t{len(contenido.splitlines())} lineas")
    print(f"Total: {len(bloques)} bloques")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
