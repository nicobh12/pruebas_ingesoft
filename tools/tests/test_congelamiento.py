"""Pruebas independientes de las herramientas de congelamiento."""

from __future__ import annotations

import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / "tools"))

from congelamiento import (  # noqa: E402
    analizar_manifiesto,
    clasificar_cambios_historicos,
    comparar_inventarios,
    crear_contenido_manifiesto,
    inventariar_suite,
    sha256_bytes,
    escribir_manifiesto,
)
import verificar_congelamiento  # noqa: E402
import verificar_suite_historica  # noqa: E402


_ORIGINAL = {
    "tests/unit/test_regla.py": sha256_bytes(b"original"),
    "tests/acceptance/test_flujo.py": sha256_bytes(b"aceptacion original"),
}
_CORREGIDO = {
    "tests/unit/test_regla.py": sha256_bytes(b"original"),
    "tests/acceptance/test_flujo.py": sha256_bytes(b"aceptacion corregida"),
}
_MANIFIESTO_ORIGINAL = crear_contenido_manifiesto(_ORIGINAL).encode("utf-8")
_MANIFIESTO_CORREGIDO = crear_contenido_manifiesto(_CORREGIDO).encode("utf-8")


def _ejecutar_verificador_historico(
    actual: dict[str, str],
    *,
    permitir_post_build: bool = False,
    manifiesto_actual: bytes | None = None,
) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as temporal:
        raiz = Path(temporal)
        ruta_manifiesto = raiz / "tests" / "FROZEN.sha256"
        ruta_manifiesto.parent.mkdir(parents=True)
        ruta_manifiesto.write_bytes(
            _MANIFIESTO_CORREGIDO
            if manifiesto_actual is None
            else manifiesto_actual
        )

        def leer_manifiesto(_raiz: Path, commit: str):
            if commit == verificar_suite_historica.COMMIT_ORIGINAL:
                return _MANIFIESTO_ORIGINAL, _ORIGINAL
            return _MANIFIESTO_CORREGIDO, _CORREGIDO

        def leer_snapshot(_raiz: Path, commit: str):
            if commit == verificar_suite_historica.COMMIT_ORIGINAL:
                return _ORIGINAL
            return _CORREGIDO

        argumentos = ["--root", str(raiz)]
        if permitir_post_build:
            argumentos.append("--allow-post-build")

        salida = StringIO()
        with (
            patch.object(
                verificar_suite_historica, "_manifest_git", leer_manifiesto
            ),
            patch.object(
                verificar_suite_historica, "_snapshot_git", leer_snapshot
            ),
            patch.object(
                verificar_suite_historica,
                "inventariar_suite",
                return_value=actual,
            ),
            redirect_stdout(salida),
        ):
            resultado = verificar_suite_historica.main(argumentos)

        return resultado, salida.getvalue()


class CongelamientoTests(unittest.TestCase):
    def test_inventario_excluye_solo_manifiesto_y_artefactos_generados(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            tests = raiz / "tests"
            (tests / "__pycache__").mkdir(parents=True)
            (tests / ".pytest_cache" / "v").mkdir(parents=True)
            (tests / "caso.py").write_text("test", encoding="utf-8")
            (tests / "nota.md").write_text("parte de la suite", encoding="utf-8")
            (tests / ".gitattributes").write_text("* -text\n", encoding="utf-8")
            (tests / "FROZEN.sha256").write_text("manifest", encoding="utf-8")
            (tests / "__pycache__" / "caso.pyc").write_bytes(b"cache")
            (tests / ".pytest_cache" / "v" / "nodeids").write_text(
                "cache", encoding="utf-8"
            )
            (tests / "generado.pyo").write_bytes(b"bytecode")

            inventario = inventariar_suite(raiz)

            self.assertEqual(
                set(inventario),
                {"tests/.gitattributes", "tests/caso.py", "tests/nota.md"},
            )

    def test_comparacion_distingue_modificados_eliminados_y_agregados(self):
        diferencias = comparar_inventarios(
            {
                "tests/modificado.py": "anterior",
                "tests/eliminado.py": "hash",
            },
            {
                "tests/modificado.py": "nuevo",
                "tests/agregado.py": "hash",
            },
        )

        self.assertEqual(diferencias["modificados"], ["tests/modificado.py"])
        self.assertEqual(diferencias["eliminados"], ["tests/eliminado.py"])
        self.assertEqual(diferencias["agregados"], ["tests/agregado.py"])

    def test_historia_separa_correccion_reconocida_de_ampliacion_nueva(self):
        original = {"tests/aceptacion.py": "antes", "tests/unidad.py": "igual"}
        corregido = {"tests/aceptacion.py": "corregido", "tests/unidad.py": "igual"}
        actual = {
            "tests/aceptacion.py": "corregido",
            "tests/unidad.py": "igual",
            "tests/nuevo.py": "nuevo",
        }

        reconocidos, nuevos = clasificar_cambios_historicos(
            original, corregido, actual
        )

        self.assertEqual(reconocidos, [("modificados", "tests/aceptacion.py")])
        self.assertEqual(nuevos["agregados"], ["tests/nuevo.py"])
        self.assertEqual(nuevos["modificados"], [])
        self.assertEqual(nuevos["eliminados"], [])

    def test_cambio_posterior_a_la_correccion_no_se_clasifica_como_historico(self):
        original = {"tests/aceptacion.py": "antes"}
        corregido = {"tests/aceptacion.py": "corregido"}
        actual = {"tests/aceptacion.py": "cambio nuevo"}

        reconocidos, nuevos = clasificar_cambios_historicos(
            original, corregido, actual
        )

        self.assertEqual(reconocidos, [])
        self.assertEqual(nuevos["modificados"], ["tests/aceptacion.py"])

    def test_analizador_rechaza_hashes_rutas_y_duplicados_invalidos(self):
        contenidos_invalidos = (
            "abc  tests/caso.py\n",
            f"{'a' * 64}  ../fuera.py\n",
            f"{'a' * 64}  tests\\fuera.py\n",
            f"{'a' * 64}  tests/caso.py\n{'b' * 64}  tests/caso.py\n",
        )
        for contenido in contenidos_invalidos:
            with self.subTest(contenido=contenido):
                with self.assertRaises(ValueError):
                    analizar_manifiesto(contenido)

    def test_manifiesto_existente_no_se_sobrescribe_sin_autorizacion(self):
        with tempfile.TemporaryDirectory() as temporal:
            destino = Path(temporal) / "tests" / "FROZEN.sha256"
            destino.parent.mkdir()
            destino.write_text("referencia vigente\n", encoding="utf-8")

            with self.assertRaises(FileExistsError):
                escribir_manifiesto(
                    destino, "nuevo manifiesto\n", actualizar=False
                )

            self.assertEqual(
                destino.read_text(encoding="utf-8"), "referencia vigente\n"
            )

            escribir_manifiesto(destino, "nuevo manifiesto\n", actualizar=True)
            self.assertEqual(
                destino.read_text(encoding="utf-8"), "nuevo manifiesto\n"
            )

    def test_verificador_vigente_informa_modificados_eliminados_y_agregados(self):
        with tempfile.TemporaryDirectory() as temporal:
            raiz = Path(temporal)
            tests = raiz / "tests"
            tests.mkdir()
            (tests / "modificado.py").write_text("actual", encoding="utf-8")
            (tests / "agregado.py").write_text("nuevo", encoding="utf-8")
            manifiesto = tests / "FROZEN.sha256"
            manifiesto.write_text(
                "\n".join(
                    (
                        f"{sha256_bytes(b'anterior')}  tests/modificado.py",
                        f"{sha256_bytes(b'ausente')}  tests/eliminado.py",
                    )
                )
                + "\n",
                encoding="utf-8",
            )
            salida = StringIO()

            with (
                patch.object(verificar_congelamiento, "RAIZ", raiz),
                patch.object(verificar_congelamiento, "MANIFIESTO", manifiesto),
                redirect_stdout(salida),
            ):
                resultado = verificar_congelamiento.main()

            self.assertEqual(resultado, 1)
            self.assertIn("MODIFICADOS (1)", salida.getvalue())
            self.assertIn("ELIMINADOS (1)", salida.getvalue())
            self.assertIn("AGREGADOS (1)", salida.getvalue())

    def test_modo_post_build_admite_solo_ampliaciones_autorizadas(self):
        archivo_post_build = "tests/post_build/test_regresion.py"
        actual = {
            **_CORREGIDO,
            archivo_post_build: sha256_bytes(b"ampliacion"),
        }

        resultado, salida = _ejecutar_verificador_historico(
            actual, permitir_post_build=True
        )

        self.assertEqual(resultado, 0)
        self.assertIn(archivo_post_build, salida)
        self.assertIn("Ampliaciones post-construcción autorizadas (1)", salida)
        self.assertIn("Suite histórica intacta", salida)

    def test_modo_estricto_pasa_sin_cambios_posteriores(self):
        resultado, salida = _ejecutar_verificador_historico(dict(_CORREGIDO))

        self.assertEqual(resultado, 0)
        self.assertIn("No hay cambios nuevos respecto al estado corregido", salida)

    def test_modo_estricto_rechaza_ampliacion_post_build(self):
        archivo_post_build = "tests/post_build/test_regresion.py"
        actual = {
            **_CORREGIDO,
            archivo_post_build: sha256_bytes(b"ampliacion"),
        }

        resultado, salida = _ejecutar_verificador_historico(actual)

        self.assertEqual(resultado, 1)
        self.assertIn(archivo_post_build, salida)
        self.assertIn("cambios nuevos no permitidos", salida)

    def test_modo_post_build_rechaza_archivos_nuevos_fuera_del_directorio(self):
        archivo_no_autorizado = "tests/unit/test_extra.py"
        actual = {
            **_CORREGIDO,
            archivo_no_autorizado: sha256_bytes(b"no autorizado"),
        }

        resultado, salida = _ejecutar_verificador_historico(
            actual, permitir_post_build=True
        )

        self.assertEqual(resultado, 1)
        self.assertIn(archivo_no_autorizado, salida)
        self.assertIn("cambios nuevos no permitidos", salida)

    def test_modo_post_build_detecta_modificaciones_y_eliminaciones_historicas(self):
        actual = {
            "tests/unit/test_regla.py": sha256_bytes(b"modificada"),
            "tests/post_build/test_regresion.py": sha256_bytes(b"ampliacion"),
        }

        resultado, salida = _ejecutar_verificador_historico(
            actual, permitir_post_build=True
        )

        self.assertEqual(resultado, 1)
        self.assertIn("MODIFICADO tests/unit/test_regla.py", salida)
        self.assertIn("ELIMINADO tests/acceptance/test_flujo.py", salida)

    def test_modo_post_build_detecta_manifiesto_modificado(self):
        actual = dict(_CORREGIDO)
        manifiesto_alterado = _MANIFIESTO_CORREGIDO + b"# cambio no autorizado\n"

        resultado, salida = _ejecutar_verificador_historico(
            actual,
            permitir_post_build=True,
            manifiesto_actual=manifiesto_alterado,
        )

        self.assertEqual(resultado, 1)
        self.assertIn("CAMBIO NUEVO MODIFICADO tests/FROZEN.sha256", salida)


if __name__ == "__main__":
    unittest.main()
