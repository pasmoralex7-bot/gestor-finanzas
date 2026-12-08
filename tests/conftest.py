"""Preparación común a todos los tests: la base de datos de pruebas.

Los tests usan un PostgreSQL instalado en esta computadora (TEST_DATABASE_URL en
`.env`), nunca la base real de Supabase. Por seguridad, si la dirección no es de esta
computadora (localhost) o la base no se llama "...pruebas", los tests no arrancan:
así nunca pueden borrar datos reales.
"""

import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest
from dotenv import dotenv_values

from app.db import conectar, crear_tablas

ARCHIVO_ENV = Path(__file__).resolve().parent.parent / ".env"

COMO_PREPARARLA = (
    "Los tests necesitan TEST_DATABASE_URL en el archivo .env, por ejemplo:\n"
    "TEST_DATABASE_URL=postgresql://postgres:CONTRASEÑA@localhost:5432/gestor_pruebas\n"
    "(PostgreSQL instalado en esta computadora; ver la sección Tests del README)."
)


def direccion_de_pruebas():
    direccion = os.environ.get("TEST_DATABASE_URL") or dotenv_values(ARCHIVO_ENV).get(
        "TEST_DATABASE_URL")
    if not direccion:
        pytest.exit(COMO_PREPARARLA, returncode=1)
    partes = urlsplit(direccion)
    if partes.hostname not in ("localhost", "127.0.0.1") or not partes.path.endswith("pruebas"):
        pytest.exit("TEST_DATABASE_URL debe apuntar a una base de esta computadora (localhost) "
                    "cuyo nombre termine en 'pruebas'. Los tests borran datos: nunca usar la "
                    "base real.", returncode=1)
    return direccion


@pytest.fixture(scope="session")
def _base_de_pruebas():
    """Una vez por ejecución: borra todas las tablas y las crea de nuevo, como en el código."""
    direccion = direccion_de_pruebas()
    with conectar(direccion) as con:
        con.execute("DROP SCHEMA public CASCADE")
        con.execute("CREATE SCHEMA public")
        crear_tablas(con)
    return direccion


@pytest.fixture
def base_de_datos(_base_de_pruebas):
    """Antes de cada test: tablas vacías y los números de id empiezan otra vez en 1."""
    with conectar(_base_de_pruebas) as con:
        # Si algo quedara abierto y bloqueara las tablas, mejor un error claro que esperar para siempre.
        con.execute("SET lock_timeout = '5s'")
        con.execute("TRUNCATE usuarios, movimientos, presupuestos, fijos RESTART IDENTITY CASCADE")
    return _base_de_pruebas
