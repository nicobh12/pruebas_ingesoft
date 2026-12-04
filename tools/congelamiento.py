"""Utilidades compartidas para inventariar y comparar la suite de pruebas."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
from pathlib import Path, PurePosixPath

MANIFIESTO_RELATIVO = "tests/FROZEN.sha256"
DIRECTORIOS_GENERADOS = {"__pycache__", ".pytest_cache"}
SUFIJOS_GENERADOS = {".pyc", ".pyo"}
FORMATO_HASH = re.compile(r"^[0-9a-fA-F]{64}$")


def sha256_bytes(contenido: bytes) -> str:
    return hashlib.sha256(contenido).hexdigest()


def sha256_archivo(archivo: Path) -> str:
    digest = hashlib.sha256()
    with archivo.open("rb") as manejador:
        for bloque in iter(lambda: manejador.read(1024 * 1024), b""):
            digest.update(bloque)
    return digest.hexdigest()


def es_artefacto_generado(ruta: str) -> bool:
    partes = PurePosixPath(ruta).parts
    nombre = PurePosixPath(ruta).name
    return (
        MANIFIESTO_RELATIVO == ruta
        or any(parte in DIRECTORIOS_GENERADOS for parte in partes)
        or PurePosixPath(nombre).suffix.lower() in SUFIJOS_GENERADOS
    )


def inventariar_suite(raiz: Path) -> dict[str, str]:
    tests = raiz / "tests"
    if not tests.is_dir():
        raise FileNotFoundError(f"No existe el directorio {tests}")

    inventario: dict[str, str] = {}
    for archivo in tests.rglob("*"):
        if not archivo.is_file():
            continue
        ruta = archivo.relative_to(raiz).as_posix()
        if es_artefacto_generado(ruta):
            continue
        inventario[ruta] = sha256_archivo(archivo)
    return dict(sorted(inventario.items()))


def crear_contenido_manifiesto(inventario: dict[str, str]) -> str:
    return "".join(
        f"{digest}  {ruta}\n" for ruta, digest in sorted(inventario.items())
    )


def analizar_manifiesto(contenido: str) -> dict[str, str]:
    inventario: dict[str, str] = {}
    for numero, linea in enumerate(contenido.splitlines(), start=1):
        if not linea.strip():
            continue
        partes = linea.split("  ", 1)
        if len(partes) != 2:
            raise ValueError(f"Línea {numero}: formato de manifiesto inválido")
        digest, ruta = partes
        if not FORMATO_HASH.fullmatch(digest):
            raise ValueError(f"Línea {numero}: hash SHA-256 inválido")
        ruta_posix = PurePosixPath(ruta)
        if (
            "\\" in ruta
            or ruta_posix.is_absolute()
            or not ruta_posix.parts
            or ruta_posix.parts[0] != "tests"
            or ".." in ruta_posix.parts
            or ruta != ruta_posix.as_posix()
            or es_artefacto_generado(ruta)
        ):
            raise ValueError(f"Línea {numero}: ruta fuera de la suite: {ruta}")
        if ruta in inventario:
            raise ValueError(f"Línea {numero}: ruta duplicada: {ruta}")
        inventario[ruta] = digest.lower()
    return dict(sorted(inventario.items()))


def comparar_inventarios(
    esperado: dict[str, str], actual: dict[str, str]
) -> dict[str, list[str]]:
    comunes = esperado.keys() & actual.keys()
    return {
        "modificados": sorted(
            ruta for ruta in comunes if esperado[ruta] != actual[ruta]
        ),
        "eliminados": sorted(esperado.keys() - actual.keys()),
        "agregados": sorted(actual.keys() - esperado.keys()),
    }


def clasificar_cambios_historicos(
    original: dict[str, str],
    corregido: dict[str, str],
    actual: dict[str, str],
) -> tuple[list[tuple[str, str]], dict[str, list[str]]]:
    """Separa el delta original→corregido de cambios posteriores al corregido."""
    delta_historico = comparar_inventarios(original, corregido)
    reconocidos: list[tuple[str, str]] = []
    for estado, rutas in delta_historico.items():
        for ruta in rutas:
            if actual.get(ruta) == corregido.get(ruta):
                reconocidos.append((estado, ruta))
    reconocidos.sort(key=lambda elemento: elemento[1])
    nuevos = comparar_inventarios(corregido, actual)
    return reconocidos, nuevos


def escribir_manifiesto(
    destino: Path, contenido: str, *, actualizar: bool
) -> None:
    if destino.exists() and not actualizar:
        raise FileExistsError(
            f"{destino} ya existe; use --update-current para reemplazar "
            "explícitamente solo el manifiesto vigente"
        )

    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            newline="\n",
            dir=destino.parent,
            prefix=f".{destino.name}.",
            suffix=".tmp",
            delete=False,
        ) as manejador:
            temporal = Path(manejador.name)
            manejador.write(contenido)
        os.replace(temporal, destino)
    finally:
        if temporal is not None and temporal.exists():
            temporal.unlink()
