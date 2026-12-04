"""Compara la suite actual con el original y con el estado corregido conocido."""

from __future__ import annotations

import argparse
import subprocess
from pathlib import Path

from congelamiento import (
    MANIFIESTO_RELATIVO,
    analizar_manifiesto,
    clasificar_cambios_historicos,
    es_artefacto_generado,
    inventariar_suite,
    sha256_bytes,
)

RAIZ = Path(__file__).resolve().parents[1]
COMMIT_ORIGINAL = "03c4fd4d3e02e0c3b24ca9824b6257f427fedf38"
COMMIT_CORREGIDO = "183c9bacb7dbc7fbd2057e62abb46ffdc0980dc5"
PREFIJO_POST_BUILD = "tests/post_build/"


def _git_bytes(raiz: Path, commit: str, ruta: str) -> bytes:
    resultado = subprocess.run(
        ["git", "show", f"{commit}:{ruta}"],
        cwd=raiz,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return resultado.stdout


def _snapshot_git(raiz: Path, commit: str) -> dict[str, str]:
    resultado = subprocess.run(
        ["git", "ls-tree", "-r", "--name-only", "-z", commit, "--", "tests"],
        cwd=raiz,
        check=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    rutas = resultado.stdout.decode("utf-8").split("\0")
    inventario: dict[str, str] = {}
    for ruta in rutas:
        if not ruta or es_artefacto_generado(ruta):
            continue
        inventario[ruta] = sha256_bytes(_git_bytes(raiz, commit, ruta))
    return dict(sorted(inventario.items()))


def _manifest_git(raiz: Path, commit: str) -> tuple[bytes, dict[str, str]]:
    contenido = _git_bytes(raiz, commit, MANIFIESTO_RELATIVO)
    return contenido, analizar_manifiesto(contenido.decode("utf-8"))


def _mostrar_diferencias(
    titulo: str,
    diferencias: dict[str, list[str]],
    prefijo: str = "  ",
) -> None:
    print(titulo)
    for estado, etiqueta in (
        ("modificados", "MODIFICADO"),
        ("eliminados", "ELIMINADO"),
        ("agregados", "AGREGADO"),
    ):
        for ruta in diferencias[estado]:
            print(f"{prefijo}{etiqueta} {ruta}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--root",
        type=Path,
        default=RAIZ,
        help=argparse.SUPPRESS,
    )
    parser.add_argument(
        "--allow-post-build",
        action="store_true",
        help=(
            "Permite archivos nuevos solo bajo tests/post_build/, "
            "sin tolerar cambios históricos."
        ),
    )
    argumentos = parser.parse_args(argv)
    raiz = argumentos.root.resolve()

    try:
        original_manifest_bytes, original_manifest = _manifest_git(
            raiz, COMMIT_ORIGINAL
        )
        corregido_manifest_bytes, corregido_manifest = _manifest_git(
            raiz, COMMIT_CORREGIDO
        )
        original = _snapshot_git(raiz, COMMIT_ORIGINAL)
        corregido = _snapshot_git(raiz, COMMIT_CORREGIDO)
        actual = inventariar_suite(raiz)
        manifiesto_actual = raiz / MANIFIESTO_RELATIVO
        manifiesto_actual_bytes = (
            manifiesto_actual.read_bytes() if manifiesto_actual.is_file() else None
        )
    except (
        OSError,
        UnicodeError,
        ValueError,
        subprocess.CalledProcessError,
    ) as error:
        detalle = getattr(error, "stderr", b"")
        if isinstance(detalle, bytes):
            detalle = detalle.decode("utf-8", errors="replace").strip()
        sufijo = f": {detalle}" if detalle else f": {error}"
        print(f"No se pudo leer la referencia histórica{sufijo}")
        return 2

    if original != original_manifest:
        print(
            "Error: el manifiesto original no coincide con los archivos "
            f"versionados en {COMMIT_ORIGINAL}."
        )
        return 2
    if corregido != corregido_manifest:
        print(
            "Error: el manifiesto corregido no coincide con los archivos "
            f"versionados en {COMMIT_CORREGIDO}."
        )
        return 2

    reconocidos, nuevos = clasificar_cambios_historicos(
        original, corregido, actual
    )
    print(f"Congelamiento original: {COMMIT_ORIGINAL}")
    print(f"Estado corregido de comparación: {COMMIT_CORREGIDO}")
    print("Modificaciones históricas reconocidas (original -> corregido):")
    if reconocidos:
        for estado, ruta in reconocidos:
            print(f"  {estado.upper()} {ruta}")
    else:
        print("  Ninguna coincide con el contenido corregido conocido.")

    manifiesto_nuevo = False
    if manifiesto_actual_bytes is None:
        print(f"CAMBIO NUEVO ELIMINADO {MANIFIESTO_RELATIVO}")
        manifiesto_nuevo = True
    else:
        if manifiesto_actual_bytes == corregido_manifest_bytes:
            if original_manifest_bytes != corregido_manifest_bytes:
                print(
                    "Modificación histórica reconocida: "
                    f"{MANIFIESTO_RELATIVO} fue regenerado en "
                    f"{COMMIT_CORREGIDO}."
                )
        else:
            print(
                "CAMBIO NUEVO MODIFICADO "
                f"{MANIFIESTO_RELATIVO}: no coincide con el manifiesto "
                f"preservado en {COMMIT_CORREGIDO}."
            )
            manifiesto_nuevo = True

    cantidad_nueva = sum(len(rutas) for rutas in nuevos.values())
    ampliaciones_post_build = [
        ruta
        for ruta in nuevos["agregados"]
        if ruta.startswith(PREFIJO_POST_BUILD)
    ]
    agregados_no_autorizados = [
        ruta
        for ruta in nuevos["agregados"]
        if ruta not in ampliaciones_post_build
    ]

    if argumentos.allow_post_build:
        _mostrar_diferencias(
            "Cambios históricos nuevos (no permitidos):",
            {
                "modificados": nuevos["modificados"],
                "eliminados": nuevos["eliminados"],
                "agregados": agregados_no_autorizados,
            },
        )
        print(
            "Ampliaciones post-construcción autorizadas "
            f"({len(ampliaciones_post_build)}):"
        )
        for ruta in ampliaciones_post_build:
            print(f"  {ruta}")
        hay_cambios_no_permitidos = bool(
            nuevos["modificados"]
            or nuevos["eliminados"]
            or agregados_no_autorizados
            or manifiesto_nuevo
        )
    else:
        _mostrar_diferencias(
            "Cambios nuevos respecto al estado corregido:",
            nuevos,
        )
        hay_cambios_no_permitidos = bool(cantidad_nueva or manifiesto_nuevo)

    if hay_cambios_no_permitidos:
        print(
            "Se detectaron cambios nuevos no permitidos en la suite"
            + (
                " y una divergencia del manifiesto vigente."
                if manifiesto_nuevo
                else "."
            )
        )
        return 1

    if argumentos.allow_post_build:
        print(
            "Suite histórica intacta; las únicas ampliaciones están bajo "
            "tests/post_build/."
        )
    else:
        print("No hay cambios nuevos respecto al estado corregido preservado.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
