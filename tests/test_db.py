import pytest

from app.db import (
    actualizar_fijo,
    actualizar_movimiento,
    agregar_fijo,
    agregar_movimiento,
    borrar_fijo,
    borrar_movimiento,
    borrar_presupuesto,
    calcular_saldo,
    conectar,
    crear_tablas,
    gastos_por_categoria,
    guardar_presupuesto,
    listar_categorias,
    listar_fijos,
    listar_movimientos,
    listar_presupuestos,
    meses_registrados,
    obtener_fijo,
    obtener_movimiento,
    presupuestos_con_gasto,
    resumir,
    totales_por_mes,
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


# --- obtener, actualizar y borrar un movimiento ---

def test_obtener_movimiento_por_id(conexion):
    id_ = agregar_movimiento(conexion, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    m = obtener_movimiento(conexion, id_)

    assert m["id"] == id_
    assert m["monto"] == 45000


def test_obtener_movimiento_inexistente_devuelve_none(conexion):
    assert obtener_movimiento(conexion, 999) is None


def test_actualizar_movimiento(conexion):
    id_ = agregar_movimiento(conexion, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    encontrado = actualizar_movimiento(
        conexion, id_, "ingreso", 60000, "2026-12-08", "Otros", "Corregido"
    )

    assert encontrado is True
    m = obtener_movimiento(conexion, id_)
    assert (m["tipo"], m["monto"], m["fecha"], m["categoria"], m["descripcion"]) == (
        "ingreso", 60000, "2026-12-08", "Otros", "Corregido"
    )


def test_actualizar_con_datos_invalidos_no_cambia_nada(conexion):
    id_ = agregar_movimiento(conexion, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    with pytest.raises(ValueError):
        actualizar_movimiento(conexion, id_, "gasto", -1, "2026-12-07", "Comida", "")

    assert obtener_movimiento(conexion, id_)["monto"] == 45000


def test_actualizar_inexistente_devuelve_false(conexion):
    assert actualizar_movimiento(conexion, 999, "gasto", 1000, "2026-12-07", "Otros", "") is False


def test_borrar_movimiento(conexion):
    id_borrar = agregar_movimiento(conexion, "gasto", 1000, "2026-12-07", "Otros", "borrar")
    agregar_movimiento(conexion, "gasto", 2000, "2026-12-07", "Otros", "queda")

    assert borrar_movimiento(conexion, id_borrar) is True

    restantes = [m["descripcion"] for m in listar_movimientos(conexion)]
    assert restantes == ["queda"]


def test_borrar_inexistente_devuelve_false(conexion):
    assert borrar_movimiento(conexion, 999) is False


# --- filtros por mes y categoría (Versión 2) ---

@pytest.fixture
def con_datos(conexion):
    """Base de datos con movimientos de noviembre y diciembre."""
    agregar_movimiento(conexion, "ingreso", 5000000, "2026-11-01", "Sueldo", "nov")
    agregar_movimiento(conexion, "gasto", 300000, "2026-11-15", "Comida", "nov")
    agregar_movimiento(conexion, "ingreso", 5000000, "2026-12-01", "Sueldo", "dic")
    agregar_movimiento(conexion, "gasto", 45000, "2026-12-02", "Comida", "dic")
    agregar_movimiento(conexion, "gasto", 20000, "2026-12-03", "Transporte", "dic")
    return conexion


def test_filtrar_por_mes(con_datos):
    movimientos = listar_movimientos(con_datos, mes="2026-12")

    assert len(movimientos) == 3
    assert all(m["fecha"].startswith("2026-12") for m in movimientos)


def test_filtrar_por_categoria(con_datos):
    movimientos = listar_movimientos(con_datos, categoria="Comida")

    assert [m["monto"] for m in movimientos] == [45000, 300000]


def test_filtrar_por_mes_y_categoria(con_datos):
    movimientos = listar_movimientos(con_datos, mes="2026-11", categoria="Comida")

    assert [m["monto"] for m in movimientos] == [300000]


def test_sin_filtros_devuelve_todo(con_datos):
    assert len(listar_movimientos(con_datos)) == 5


@pytest.mark.parametrize("mes", ["2026-13", "2026-1", "diciembre", "2026-12-01", ""])
def test_mes_invalido_lanza_error(con_datos, mes):
    with pytest.raises(ValueError):
        listar_movimientos(con_datos, mes=mes)


def test_resumir_un_mes(con_datos):
    assert resumir(con_datos, mes="2026-12") == {
        "ingresos": 5000000,
        "gastos": 65000,
        "balance": 4935000,
    }


def test_resumir_mes_y_categoria(con_datos):
    assert resumir(con_datos, mes="2026-12", categoria="Comida") == {
        "ingresos": 0,
        "gastos": 45000,
        "balance": -45000,
    }


def test_resumir_sin_movimientos_da_ceros(conexion):
    assert resumir(conexion, mes="2026-12") == {"ingresos": 0, "gastos": 0, "balance": 0}


def test_listar_categorias_sin_repetir_y_ordenadas(con_datos):
    assert listar_categorias(con_datos) == ["Comida", "Sueldo", "Transporte"]


# --- gastos por categoría (para el gráfico) ---

def test_gastos_por_categoria_suma_y_ordena_de_mayor_a_menor(conexion):
    agregar_movimiento(conexion, "gasto", 45000, "2026-12-02", "Comida", "")
    agregar_movimiento(conexion, "gasto", 30000, "2026-12-03", "Comida", "")
    agregar_movimiento(conexion, "gasto", 120000, "2026-12-04", "Supermercado", "")
    agregar_movimiento(conexion, "gasto", 20000, "2026-12-05", "Transporte", "")
    agregar_movimiento(conexion, "ingreso", 5000000, "2026-12-01", "Sueldo", "")  # no cuenta

    assert gastos_por_categoria(conexion) == [
        {"categoria": "Supermercado", "total": 120000},
        {"categoria": "Comida", "total": 75000},
        {"categoria": "Transporte", "total": 20000},
    ]


def test_gastos_por_categoria_respeta_los_filtros(con_datos):
    # con_datos: Comida 300.000 en noviembre; Comida 45.000 y Transporte 20.000 en diciembre
    assert gastos_por_categoria(con_datos, mes="2026-12") == [
        {"categoria": "Comida", "total": 45000},
        {"categoria": "Transporte", "total": 20000},
    ]
    assert gastos_por_categoria(con_datos, mes="2026-12", categoria="Transporte") == [
        {"categoria": "Transporte", "total": 20000},
    ]


def test_gastos_por_categoria_sin_gastos_da_lista_vacia(conexion):
    agregar_movimiento(conexion, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    assert gastos_por_categoria(conexion) == []


# --- presupuestos (Versión 2) ---

def test_sin_presupuestos_la_lista_esta_vacia(conexion):
    assert listar_presupuestos(conexion) == []


def test_guardar_y_listar_presupuestos_en_orden_alfabetico(conexion):
    guardar_presupuesto(conexion, "Ocio", 300000)
    guardar_presupuesto(conexion, "Comida", 800000)

    assert listar_presupuestos(conexion) == [
        {"categoria": "Comida", "monto": 800000},
        {"categoria": "Ocio", "monto": 300000},
    ]


def test_guardar_otra_vez_la_misma_categoria_cambia_el_monto(conexion):
    guardar_presupuesto(conexion, "Comida", 800000)
    guardar_presupuesto(conexion, "Comida", 900000)

    assert listar_presupuestos(conexion) == [{"categoria": "Comida", "monto": 900000}]


@pytest.mark.parametrize(
    "categoria, monto",
    [("", 1000), ("   ", 1000), ("Comida", 0), ("Comida", -5), ("Comida", 10.5)],
)
def test_guardar_presupuesto_rechaza_datos_invalidos(conexion, categoria, monto):
    with pytest.raises(ValueError):
        guardar_presupuesto(conexion, categoria, monto)
    assert listar_presupuestos(conexion) == []


def test_borrar_presupuesto(conexion):
    guardar_presupuesto(conexion, "Comida", 800000)

    assert borrar_presupuesto(conexion, "Comida") is True
    assert listar_presupuestos(conexion) == []
    assert borrar_presupuesto(conexion, "Comida") is False  # ya no existe


def test_presupuestos_con_gasto_del_mes(con_datos):
    # con_datos: Comida 300.000 en nov; Comida 45.000 y Transporte 20.000 en dic
    guardar_presupuesto(con_datos, "Comida", 800000)
    guardar_presupuesto(con_datos, "Ocio", 300000)  # sin gastos: gastado 0

    assert presupuestos_con_gasto(con_datos, "2026-12") == [
        {"categoria": "Comida", "presupuesto": 800000, "gastado": 45000},
        {"categoria": "Ocio", "presupuesto": 300000, "gastado": 0},
    ]
    assert presupuestos_con_gasto(con_datos, "2026-11")[0]["gastado"] == 300000


def test_presupuestos_con_gasto_filtrado_por_categoria(con_datos):
    guardar_presupuesto(con_datos, "Comida", 800000)
    guardar_presupuesto(con_datos, "Ocio", 300000)

    assert presupuestos_con_gasto(con_datos, "2026-12", categoria="Ocio") == [
        {"categoria": "Ocio", "presupuesto": 300000, "gastado": 0},
    ]


def test_presupuestos_con_gasto_no_cuenta_ingresos(conexion):
    guardar_presupuesto(conexion, "Otros", 100000)
    agregar_movimiento(conexion, "ingreso", 500000, "2026-12-01", "Otros", "")

    assert presupuestos_con_gasto(conexion, "2026-12")[0]["gastado"] == 0


def test_presupuestos_con_gasto_exige_un_mes_valido(conexion):
    with pytest.raises(ValueError):
        presupuestos_con_gasto(conexion, "2026-13")


# --- movimientos fijos ---

SUELDO = ("Sueldo", "ingreso", "Sueldo", 3000000, "2026-12")


def test_agregar_y_listar_fijos(conexion):
    id_ = agregar_fijo(conexion, *SUELDO)

    assert listar_fijos(conexion) == [{
        "id": id_, "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo",
        "monto": 3000000, "desde_mes": "2026-12",
    }]
    assert obtener_fijo(conexion, id_)["monto"] == 3000000
    assert obtener_fijo(conexion, 999) is None


@pytest.mark.parametrize(
    "cambio",
    [
        {"nombre": "  "},
        {"tipo": "regalo"},
        {"categoria": ""},
        {"monto": 0},
        {"monto": 10.5},
        {"desde_mes": "2026-13"},
    ],
)
def test_agregar_fijo_rechaza_datos_invalidos(conexion, cambio):
    campos = dict(zip(["nombre", "tipo", "categoria", "monto", "desde_mes"], SUELDO))
    campos.update(cambio)

    with pytest.raises(ValueError):
        agregar_fijo(conexion, **campos)
    assert listar_fijos(conexion) == []


def test_actualizar_fijo_por_ejemplo_un_aumento(conexion):
    id_ = agregar_fijo(conexion, *SUELDO)

    assert actualizar_fijo(conexion, id_, "Sueldo", "ingreso", "Sueldo", 3000000, "2026-12")
    assert obtener_fijo(conexion, id_)["monto"] == 3000000
    assert actualizar_fijo(conexion, 999, *SUELDO) is False


def test_borrar_fijo(conexion):
    id_ = agregar_fijo(conexion, *SUELDO)

    assert borrar_fijo(conexion, id_) is True
    assert listar_fijos(conexion) == []
    assert borrar_fijo(conexion, id_) is False


def test_tabla_fijos_vieja_se_convierte_sin_perder_datos(tmp_path):
    """Las bases creadas antes tenían los días habituales (dia_desde, dia_hasta)."""
    con = conectar(tmp_path / "vieja.sqlite")
    con.execute(
        """
        CREATE TABLE fijos (
            id        INTEGER PRIMARY KEY,
            nombre    TEXT    NOT NULL,
            tipo      TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
            categoria TEXT    NOT NULL,
            monto     INTEGER NOT NULL CHECK (monto > 0),
            dia_desde INTEGER NOT NULL CHECK (dia_desde BETWEEN 1 AND 31),
            dia_hasta INTEGER NOT NULL CHECK (dia_hasta BETWEEN dia_desde AND 31),
            desde_mes TEXT    NOT NULL
        ) STRICT
        """
    )
    con.execute("INSERT INTO fijos VALUES (7, 'Sueldo', 'ingreso', 'Sueldo', 3000000, 2, 5, '2026-12')")
    con.commit()

    crear_tablas(con)
    crear_tablas(con)  # una segunda vez no debe hacer nada

    assert listar_fijos(con) == [{
        "id": 7, "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo",
        "monto": 3000000, "desde_mes": "2026-12",
    }]
    con.close()


def test_meses_registrados_por_tipo_y_categoria(conexion):
    agregar_movimiento(conexion, "ingreso", 3000000, "2026-12-03", "Sueldo", "")
    agregar_movimiento(conexion, "ingreso", 3000000, "2027-01-02", "Sueldo", "")
    agregar_movimiento(conexion, "gasto", 1000, "2027-02-01", "Sueldo", "")     # gasto: no cuenta
    agregar_movimiento(conexion, "ingreso", 500000, "2027-03-01", "Otros", "")  # otra categoría

    assert meses_registrados(conexion, "ingreso", "Sueldo") == {"2026-12", "2027-01"}


# ---------- Evolución: totales de cada mes ----------

def test_totales_por_mes(con_datos):
    totales = totales_por_mes(con_datos, "2026-11", "2026-12")

    assert totales == {
        "2026-11": {"ingresos": 5000000, "gastos": 300000},
        "2026-12": {"ingresos": 5000000, "gastos": 65000},
    }


def test_totales_por_mes_respeta_el_rango(con_datos):
    assert list(totales_por_mes(con_datos, "2026-12", "2027-03")) == ["2026-12"]
    assert totales_por_mes(con_datos, "2027-01", "2027-03") == {}


def test_totales_por_mes_rechaza_meses_invalidos(conexion):
    with pytest.raises(ValueError, match="Mes no válido"):
        totales_por_mes(conexion, "2026-13", "2026-12")


# ---------- Usuarios ----------

import sqlite3

from app.db import buscar_usuario_por_correo, crear_usuario, obtener_usuario


def test_crear_y_obtener_un_usuario(conexion):
    id_usuario = crear_usuario(conexion, "persona@ejemplo.com", "hash-inventado")

    usuario = obtener_usuario(conexion, id_usuario)
    assert usuario["correo"] == "persona@ejemplo.com"
    assert usuario["clave_hash"] == "hash-inventado"


def test_buscar_usuario_por_correo_no_distingue_mayusculas(conexion):
    id_usuario = crear_usuario(conexion, "persona@ejemplo.com", "hash-inventado")

    assert buscar_usuario_por_correo(conexion, "PERSONA@Ejemplo.com")["id"] == id_usuario
    assert buscar_usuario_por_correo(conexion, "nadie@ejemplo.com") is None
    assert obtener_usuario(conexion, 999) is None


def test_no_puede_haber_dos_usuarios_con_el_mismo_correo(conexion):
    crear_usuario(conexion, "persona@ejemplo.com", "hash-inventado")

    with pytest.raises(sqlite3.IntegrityError):
        crear_usuario(conexion, "Persona@Ejemplo.com", "otro-hash")
