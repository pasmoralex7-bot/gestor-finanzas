"""Copia de los datos de la época SQLite a PostgreSQL (Supabase). Datos inventados."""

import sqlite3

import pytest

from app.db import (
    buscar_usuario_por_correo,
    calcular_saldo,
    conectar,
    listar_fijos,
    listar_movimientos,
    listar_presupuestos,
)
from app.migrar_sqlite import MigracionImposible, pasar_a_postgres


def crear_sqlite(ruta, filas_extra=""):
    """Un archivo como el de la fase 2: dos cuentas, cada una con sus datos."""
    con = sqlite3.connect(ruta)
    con.executescript(f"""
        CREATE TABLE usuarios (id INTEGER PRIMARY KEY, correo TEXT, clave_hash TEXT, creado TEXT);
        CREATE TABLE movimientos (id INTEGER PRIMARY KEY, tipo TEXT, monto INTEGER, fecha TEXT,
            categoria TEXT, descripcion TEXT, usuario_id INTEGER);
        CREATE TABLE presupuestos (id INTEGER PRIMARY KEY, usuario_id INTEGER, categoria TEXT,
            monto INTEGER);
        CREATE TABLE fijos (id INTEGER PRIMARY KEY, nombre TEXT, tipo TEXT, categoria TEXT,
            monto INTEGER, desde_mes TEXT, usuario_id INTEGER);
        INSERT INTO usuarios VALUES (7, 'ana@ejemplo.com', 'scrypt:hash-de-ana', '2026-12-08');
        INSERT INTO usuarios VALUES (9, 'beto@ejemplo.com', 'scrypt:hash-de-beto', '2026-12-08');
        INSERT INTO movimientos VALUES (1, 'ingreso', 1000000, '2026-12-01', 'Sueldo', '', 7);
        INSERT INTO movimientos VALUES (2, 'gasto', 45000, '2026-12-02', 'Comida', 'Almuerzo', 7);
        INSERT INTO movimientos VALUES (3, 'gasto', 5000, '2026-12-03', 'Comida', '', 9);
        INSERT INTO presupuestos VALUES (1, 7, 'Comida', 800000);
        INSERT INTO fijos VALUES (1, 'Sueldo', 'ingreso', 'Sueldo', 1000000, '2026-12', 7);
        {filas_extra}
    """)
    con.commit()
    con.close()
    return ruta


@pytest.fixture
def destino(base_de_datos):
    con = conectar(base_de_datos)
    yield con
    con.close()


def test_copia_todo_y_cada_dato_queda_con_su_cuenta(tmp_path, destino):
    origen = crear_sqlite(tmp_path / "finanzas.sqlite")

    resumen = pasar_a_postgres(origen, destino)

    assert resumen == {"usuarios": 2, "movimientos": 3, "presupuestos": 1, "fijos": 1}
    ana = buscar_usuario_por_correo(destino, "ana@ejemplo.com")
    beto = buscar_usuario_por_correo(destino, "beto@ejemplo.com")
    assert ana["clave_hash"] == "scrypt:hash-de-ana"       # la contraseña sigue sirviendo
    assert [m["descripcion"] for m in listar_movimientos(destino, ana["id"])] == ["Almuerzo", ""]
    assert calcular_saldo(destino, ana["id"]) == 955000
    assert calcular_saldo(destino, beto["id"]) == -5000
    assert listar_presupuestos(destino, ana["id"]) == [{"categoria": "Comida", "monto": 800000}]
    assert [f["nombre"] for f in listar_fijos(destino, ana["id"])] == ["Sueldo"]
    assert listar_fijos(destino, beto["id"]) == []


def test_el_archivo_sqlite_no_se_modifica(tmp_path, destino):
    origen = crear_sqlite(tmp_path / "finanzas.sqlite")
    antes = origen.read_bytes()

    pasar_a_postgres(origen, destino)

    assert origen.read_bytes() == antes


def test_no_se_puede_copiar_dos_veces(tmp_path, destino):
    origen = crear_sqlite(tmp_path / "finanzas.sqlite")
    pasar_a_postgres(origen, destino)

    with pytest.raises(MigracionImposible, match="ya tiene cuentas"):
        pasar_a_postgres(origen, destino)


def test_datos_sin_duenio_no_se_copian(tmp_path, destino):
    origen = crear_sqlite(tmp_path / "finanzas.sqlite",
                          "INSERT INTO movimientos VALUES (4, 'gasto', 1, '2026-12-04', 'X', '', NULL);")

    with pytest.raises(MigracionImposible, match="sin dueño"):
        pasar_a_postgres(origen, destino)
    assert destino.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"] == 0


def test_si_algo_falla_no_se_guarda_nada(tmp_path, destino):
    # Un monto inválido (cero) hace fallar la copia a mitad de camino: no debe quedar nada.
    origen = crear_sqlite(tmp_path / "finanzas.sqlite",
                          "INSERT INTO movimientos VALUES (4, 'gasto', 0, '2026-12-04', 'X', '', 9);")

    with pytest.raises(Exception):
        pasar_a_postgres(origen, destino)
    for tabla in ("usuarios", "movimientos", "presupuestos", "fijos"):
        assert destino.execute(f"SELECT COUNT(*) AS n FROM {tabla}").fetchone()["n"] == 0  # nosec B608


def test_archivo_inexistente_da_un_error_claro(tmp_path, destino):
    with pytest.raises(MigracionImposible, match="No existe"):
        pasar_a_postgres(tmp_path / "no-esta.sqlite", destino)


def test_main_copia_a_la_base_de_database_url(tmp_path, base_de_datos, monkeypatch, capsys):
    from app.migrar_sqlite import main
    origen = crear_sqlite(tmp_path / "finanzas.sqlite")
    monkeypatch.setenv("DATABASE_URL", base_de_datos)

    assert main([str(origen)])["movimientos"] == 3
    salida = capsys.readouterr().out
    assert "verificada" in salida
    assert "45000" not in salida and "1000000" not in salida   # nunca muestra montos


def test_main_sin_database_url_avisa(tmp_path, monkeypatch):
    from app.migrar_sqlite import main
    monkeypatch.setenv("DATABASE_URL", "temporal")
    monkeypatch.delenv("DATABASE_URL")
    monkeypatch.setattr("app.ARCHIVO_ENV", tmp_path / ".env")

    with pytest.raises(MigracionImposible, match="Falta DATABASE_URL"):
        main([str(tmp_path / "finanzas.sqlite")])


def test_si_los_totales_no_coinciden_no_se_guarda_nada(tmp_path, destino, monkeypatch):
    # Simula una copia que "pierde" una fila por el camino: la verificación final lo detecta.
    import app.migrar_sqlite as migrar
    copiar_de_verdad = migrar._copiar

    def copiar_perdiendo_una_fila(origen, destino):
        resumen = copiar_de_verdad(origen, destino)
        destino.execute("DELETE FROM movimientos WHERE id = (SELECT MIN(id) FROM movimientos)")
        return resumen

    monkeypatch.setattr(migrar, "_copiar", copiar_perdiendo_una_fila)
    origen = crear_sqlite(tmp_path / "finanzas.sqlite")

    with pytest.raises(MigracionImposible, match="no coinciden"):
        pasar_a_postgres(origen, destino)
    assert destino.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"] == 0
