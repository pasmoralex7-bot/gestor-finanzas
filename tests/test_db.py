import pytest

from app.db import (
    agregar_movimiento,
    calcular_saldo,
    conectar,
    crear_tablas,
    listar_movimientos,
)


@pytest.fixture
def conexion(tmp_path):
    """Base de datos nueva y vacía para cada test, en una carpeta temporal.

    Así los tests nunca tocan tus datos reales.
    """
    con = conectar(tmp_path / "prueba.sqlite")
    crear_tablas(con)
    yield con
    con.close()


def test_base_nueva_esta_vacia(conexion):
    assert listar_movimientos(conexion) == []


def test_agregar_y_listar_un_movimiento(conexion):
    agregar_movimiento(conexion, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    movimientos = listar_movimientos(conexion)

    assert len(movimientos) == 1
    m = movimientos[0]
    assert m["tipo"] == "gasto"
    assert m["monto"] == 45000
    assert isinstance(m["monto"], int)  # regla del proyecto: nunca float
    assert m["fecha"] == "2026-12-07"
    assert m["categoria"] == "Comida"
    assert m["descripcion"] == "Almuerzo"


def test_los_datos_siguen_al_cerrar_y_reabrir(tmp_path):
    ruta = tmp_path / "prueba.sqlite"
    con = conectar(ruta)
    crear_tablas(con)
    agregar_movimiento(con, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    con.close()

    con = conectar(ruta)
    crear_tablas(con)  # llamarla otra vez no debe borrar nada
    assert len(listar_movimientos(con)) == 1
    con.close()


def test_lista_ordenada_del_mas_reciente_al_mas_antiguo(conexion):
    agregar_movimiento(conexion, "gasto", 1000, "2026-11-30", "Otros", "viejo")
    agregar_movimiento(conexion, "gasto", 2000, "2026-12-05", "Otros", "nuevo")

    fechas = [m["fecha"] for m in listar_movimientos(conexion)]

    assert fechas == ["2026-12-05", "2026-11-30"]


@pytest.mark.parametrize(
    "tipo, monto, fecha",
    [
        ("regalo", 1000, "2026-12-07"),     # tipo desconocido
        ("gasto", 0, "2026-12-07"),         # monto 0
        ("gasto", -500, "2026-12-07"),      # monto negativo
        ("gasto", 10.5, "2026-12-07"),      # float: prohibido
        ("gasto", 1000, "07/12/2026"),      # fecha no ISO
        ("gasto", 1000, "2026-12-7"),       # falta el cero
        ("gasto", 1000, "2026-02-30"),      # fecha que no existe
    ],
)
def test_agregar_rechaza_datos_invalidos(conexion, tipo, monto, fecha):
    with pytest.raises(ValueError):
        agregar_movimiento(conexion, tipo, monto, fecha, "Otros", "")
    assert listar_movimientos(conexion) == []


# --- calcular_saldo: ingresos menos gastos ---

def test_saldo_de_base_vacia_es_cero(conexion):
    assert calcular_saldo(conexion) == 0


def test_saldo_resta_gastos_a_ingresos(conexion):
    agregar_movimiento(conexion, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    agregar_movimiento(conexion, "gasto", 45000, "2026-12-02", "Comida", "")
    agregar_movimiento(conexion, "gasto", 300000, "2026-12-03", "Transporte", "")

    saldo = calcular_saldo(conexion)

    assert saldo == 4655000
    assert isinstance(saldo, int)


def test_saldo_puede_ser_negativo(conexion):
    agregar_movimiento(conexion, "gasto", 75500, "2026-12-01", "Otros", "")
    assert calcular_saldo(conexion) == -75500
