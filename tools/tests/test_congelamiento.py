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
    inventariar_suite,
    sha256_bytes,
    escribir_manifiesto,
)
import verificar_congelamiento  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
