"""Fixtures compartidas de la suite de pruebas.

Las pruebas se escribieron antes del código de producción (Fase 2). Los imports
apuntan al contrato de construcción documentado en docs/02_diseno_pruebas.md.
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.infrastructure.composicion import crear_sistema
from src.infrastructure.reloj import RelojFijo

FECHA_BASE = datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def reloj() -> RelojFijo:
    """Reloj determinista: 2026-01-15T10:00:00Z."""
    return RelojFijo(FECHA_BASE)


@pytest.fixture
def sistema(reloj):
    """Sistema completo en memoria, con dobles deterministas."""
    return crear_sistema(reloj=reloj)
