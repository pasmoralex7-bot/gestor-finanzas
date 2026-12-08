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
    crear_usuario,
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

# Los datos de los tests son de esta cuenta (la que crea el fixture `conexion`).
USUARIO = 1


@pytest.fixture
def conexion(tmp_path):
    """Base de datos nueva y vacía para cada test, en una carpeta temporal.

    Así los tests nunca tocan tus datos reales.
    """
    con = conectar(tmp_path / "prueba.sqlite")
    crear_tablas(con)
    assert crear_usuario(con, "duena@ejemplo.com", "hash-inventado") == USUARIO
    yield con
    con.close()


def test_base_nueva_esta_vacia(conexion):
    assert listar_movimientos(conexion, USUARIO) == []


def test_agregar_y_listar_un_movimiento(conexion):
    agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    movimientos = listar_movimientos(conexion, USUARIO)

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
    crear_usuario(con, "duena@ejemplo.com", "hash-inventado")
    agregar_movimiento(con, USUARIO, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    con.close()

    con = conectar(ruta)
    crear_tablas(con)  # llamarla otra vez no debe borrar nada
    assert len(listar_movimientos(con, USUARIO)) == 1
    con.close()


def test_lista_ordenada_del_mas_reciente_al_mas_antiguo(conexion):
    agregar_movimiento(conexion, USUARIO, "gasto", 1000, "2026-11-30", "Otros", "viejo")
    agregar_movimiento(conexion, USUARIO, "gasto", 2000, "2026-12-05", "Otros", "nuevo")

    fechas = [m["fecha"] for m in listar_movimientos(conexion, USUARIO)]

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
        agregar_movimiento(conexion, USUARIO, tipo, monto, fecha, "Otros", "")
    assert listar_movimientos(conexion, USUARIO) == []


# --- calcular_saldo: ingresos menos gastos ---

def test_saldo_de_base_vacia_es_cero(conexion):
    assert calcular_saldo(conexion, USUARIO) == 0


def test_saldo_resta_gastos_a_ingresos(conexion):
    agregar_movimiento(conexion, USUARIO, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-02", "Comida", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 300000, "2026-12-03", "Transporte", "")

    saldo = calcular_saldo(conexion, USUARIO)

    assert saldo == 4655000
    assert isinstance(saldo, int)


def test_saldo_puede_ser_negativo(conexion):
    agregar_movimiento(conexion, USUARIO, "gasto", 75500, "2026-12-01", "Otros", "")
    assert calcular_saldo(conexion, USUARIO) == -75500


# --- obtener, actualizar y borrar un movimiento ---

def test_obtener_movimiento_por_id(conexion):
    id_ = agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    m = obtener_movimiento(conexion, USUARIO, id_)

    assert m["id"] == id_
    assert m["monto"] == 45000


def test_obtener_movimiento_inexistente_devuelve_none(conexion):
    assert obtener_movimiento(conexion, USUARIO, 999) is None


def test_actualizar_movimiento(conexion):
    id_ = agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    encontrado = actualizar_movimiento(
        conexion, USUARIO, id_, "ingreso", 60000, "2026-12-08", "Otros", "Corregido"
    )

    assert encontrado is True
    m = obtener_movimiento(conexion, USUARIO, id_)
    assert (m["tipo"], m["monto"], m["fecha"], m["categoria"], m["descripcion"]) == (
        "ingreso", 60000, "2026-12-08", "Otros", "Corregido"
    )


def test_actualizar_con_datos_invalidos_no_cambia_nada(conexion):
    id_ = agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-07", "Comida", "Almuerzo")

    with pytest.raises(ValueError):
        actualizar_movimiento(conexion, USUARIO, id_, "gasto", -1, "2026-12-07", "Comida", "")

    assert obtener_movimiento(conexion, USUARIO, id_)["monto"] == 45000


def test_actualizar_inexistente_devuelve_false(conexion):
    assert actualizar_movimiento(conexion, USUARIO, 999, "gasto", 1000, "2026-12-07", "Otros", "") is False


def test_borrar_movimiento(conexion):
    id_borrar = agregar_movimiento(conexion, USUARIO, "gasto", 1000, "2026-12-07", "Otros", "borrar")
    agregar_movimiento(conexion, USUARIO, "gasto", 2000, "2026-12-07", "Otros", "queda")

    assert borrar_movimiento(conexion, USUARIO, id_borrar) is True

    restantes = [m["descripcion"] for m in listar_movimientos(conexion, USUARIO)]
    assert restantes == ["queda"]


def test_borrar_inexistente_devuelve_false(conexion):
    assert borrar_movimiento(conexion, USUARIO, 999) is False


# --- filtros por mes y categoría (Versión 2) ---

@pytest.fixture
def con_datos(conexion):
    """Base de datos con movimientos de noviembre y diciembre."""
    agregar_movimiento(conexion, USUARIO, "ingreso", 5000000, "2026-11-01", "Sueldo", "nov")
    agregar_movimiento(conexion, USUARIO, "gasto", 300000, "2026-11-15", "Comida", "nov")
    agregar_movimiento(conexion, USUARIO, "ingreso", 5000000, "2026-12-01", "Sueldo", "dic")
    agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-02", "Comida", "dic")
    agregar_movimiento(conexion, USUARIO, "gasto", 20000, "2026-12-03", "Transporte", "dic")
    return conexion


def test_filtrar_por_mes(con_datos):
    movimientos = listar_movimientos(con_datos, USUARIO, mes="2026-12")

    assert len(movimientos) == 3
    assert all(m["fecha"].startswith("2026-12") for m in movimientos)


def test_filtrar_por_categoria(con_datos):
    movimientos = listar_movimientos(con_datos, USUARIO, categoria="Comida")

    assert [m["monto"] for m in movimientos] == [45000, 300000]


def test_filtrar_por_mes_y_categoria(con_datos):
    movimientos = listar_movimientos(con_datos, USUARIO, mes="2026-11", categoria="Comida")

    assert [m["monto"] for m in movimientos] == [300000]


def test_sin_filtros_devuelve_todo(con_datos):
    assert len(listar_movimientos(con_datos, USUARIO)) == 5


@pytest.mark.parametrize("mes", ["2026-13", "2026-1", "diciembre", "2026-12-01", ""])
def test_mes_invalido_lanza_error(con_datos, mes):
    with pytest.raises(ValueError):
        listar_movimientos(con_datos, USUARIO, mes=mes)


def test_resumir_un_mes(con_datos):
    assert resumir(con_datos, USUARIO, mes="2026-12") == {
        "ingresos": 5000000,
        "gastos": 65000,
        "balance": 4935000,
    }


def test_resumir_mes_y_categoria(con_datos):
    assert resumir(con_datos, USUARIO, mes="2026-12", categoria="Comida") == {
        "ingresos": 0,
        "gastos": 45000,
        "balance": -45000,
    }


def test_resumir_sin_movimientos_da_ceros(conexion):
    assert resumir(conexion, USUARIO, mes="2026-12") == {"ingresos": 0, "gastos": 0, "balance": 0}


def test_listar_categorias_sin_repetir_y_ordenadas(con_datos):
    assert listar_categorias(con_datos, USUARIO) == ["Comida", "Sueldo", "Transporte"]


# --- gastos por categoría (para el gráfico) ---

def test_gastos_por_categoria_suma_y_ordena_de_mayor_a_menor(conexion):
    agregar_movimiento(conexion, USUARIO, "gasto", 45000, "2026-12-02", "Comida", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 30000, "2026-12-03", "Comida", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 120000, "2026-12-04", "Supermercado", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 20000, "2026-12-05", "Transporte", "")
    agregar_movimiento(conexion, USUARIO, "ingreso", 5000000, "2026-12-01", "Sueldo", "")  # no cuenta

    assert gastos_por_categoria(conexion, USUARIO) == [
        {"categoria": "Supermercado", "total": 120000},
        {"categoria": "Comida", "total": 75000},
        {"categoria": "Transporte", "total": 20000},
    ]


def test_gastos_por_categoria_respeta_los_filtros(con_datos):
    # con_datos: Comida 300.000 en noviembre; Comida 45.000 y Transporte 20.000 en diciembre
    assert gastos_por_categoria(con_datos, USUARIO, mes="2026-12") == [
        {"categoria": "Comida", "total": 45000},
        {"categoria": "Transporte", "total": 20000},
    ]
    assert gastos_por_categoria(con_datos, USUARIO, mes="2026-12", categoria="Transporte") == [
        {"categoria": "Transporte", "total": 20000},
    ]


def test_gastos_por_categoria_sin_gastos_da_lista_vacia(conexion):
    agregar_movimiento(conexion, USUARIO, "ingreso", 5000000, "2026-12-01", "Sueldo", "")
    assert gastos_por_categoria(conexion, USUARIO) == []


# --- presupuestos (Versión 2) ---

def test_sin_presupuestos_la_lista_esta_vacia(conexion):
    assert listar_presupuestos(conexion, USUARIO) == []


def test_guardar_y_listar_presupuestos_en_orden_alfabetico(conexion):
    guardar_presupuesto(conexion, USUARIO, "Ocio", 300000)
    guardar_presupuesto(conexion, USUARIO, "Comida", 800000)

    assert listar_presupuestos(conexion, USUARIO) == [
        {"categoria": "Comida", "monto": 800000},
        {"categoria": "Ocio", "monto": 300000},
    ]


def test_guardar_otra_vez_la_misma_categoria_cambia_el_monto(conexion):
    guardar_presupuesto(conexion, USUARIO, "Comida", 800000)
    guardar_presupuesto(conexion, USUARIO, "Comida", 900000)

    assert listar_presupuestos(conexion, USUARIO) == [{"categoria": "Comida", "monto": 900000}]


@pytest.mark.parametrize(
    "categoria, monto",
    [("", 1000), ("   ", 1000), ("Comida", 0), ("Comida", -5), ("Comida", 10.5)],
)
def test_guardar_presupuesto_rechaza_datos_invalidos(conexion, categoria, monto):
    with pytest.raises(ValueError):
        guardar_presupuesto(conexion, USUARIO, categoria, monto)
    assert listar_presupuestos(conexion, USUARIO) == []


def test_borrar_presupuesto(conexion):
    guardar_presupuesto(conexion, USUARIO, "Comida", 800000)

    assert borrar_presupuesto(conexion, USUARIO, "Comida") is True
    assert listar_presupuestos(conexion, USUARIO) == []
    assert borrar_presupuesto(conexion, USUARIO, "Comida") is False  # ya no existe


def test_presupuestos_con_gasto_del_mes(con_datos):
    # con_datos: Comida 300.000 en nov; Comida 45.000 y Transporte 20.000 en dic
    guardar_presupuesto(con_datos, USUARIO, "Comida", 800000)
    guardar_presupuesto(con_datos, USUARIO, "Ocio", 300000)  # sin gastos: gastado 0

    assert presupuestos_con_gasto(con_datos, USUARIO, "2026-12") == [
        {"categoria": "Comida", "presupuesto": 800000, "gastado": 45000},
        {"categoria": "Ocio", "presupuesto": 300000, "gastado": 0},
    ]
    assert presupuestos_con_gasto(con_datos, USUARIO, "2026-11")[0]["gastado"] == 300000


def test_presupuestos_con_gasto_filtrado_por_categoria(con_datos):
    guardar_presupuesto(con_datos, USUARIO, "Comida", 800000)
    guardar_presupuesto(con_datos, USUARIO, "Ocio", 300000)

    assert presupuestos_con_gasto(con_datos, USUARIO, "2026-12", categoria="Ocio") == [
        {"categoria": "Ocio", "presupuesto": 300000, "gastado": 0},
    ]


def test_presupuestos_con_gasto_no_cuenta_ingresos(conexion):
    guardar_presupuesto(conexion, USUARIO, "Otros", 100000)
    agregar_movimiento(conexion, USUARIO, "ingreso", 500000, "2026-12-01", "Otros", "")

    assert presupuestos_con_gasto(conexion, USUARIO, "2026-12")[0]["gastado"] == 0


def test_presupuestos_con_gasto_exige_un_mes_valido(conexion):
    with pytest.raises(ValueError):
        presupuestos_con_gasto(conexion, USUARIO, "2026-13")


# --- movimientos fijos ---

SUELDO = ("Sueldo", "ingreso", "Sueldo", 3000000, "2026-12")


def test_agregar_y_listar_fijos(conexion):
    id_ = agregar_fijo(conexion, USUARIO, *SUELDO)

    assert listar_fijos(conexion, USUARIO) == [{
        "id": id_, "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo",
        "monto": 3000000, "desde_mes": "2026-12", "usuario_id": USUARIO,
    }]
    assert obtener_fijo(conexion, USUARIO, id_)["monto"] == 3000000
    assert obtener_fijo(conexion, USUARIO, 999) is None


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
        agregar_fijo(conexion, USUARIO, **campos)
    assert listar_fijos(conexion, USUARIO) == []


def test_actualizar_fijo_por_ejemplo_un_aumento(conexion):
    id_ = agregar_fijo(conexion, USUARIO, *SUELDO)

    assert actualizar_fijo(conexion, USUARIO, id_, "Sueldo", "ingreso", "Sueldo", 3000000, "2026-12")
    assert obtener_fijo(conexion, USUARIO, id_)["monto"] == 3000000
    assert actualizar_fijo(conexion, USUARIO, 999, *SUELDO) is False


def test_borrar_fijo(conexion):
    id_ = agregar_fijo(conexion, USUARIO, *SUELDO)

    assert borrar_fijo(conexion, USUARIO, id_) is True
    assert listar_fijos(conexion, USUARIO) == []
    assert borrar_fijo(conexion, USUARIO, id_) is False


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
    # Esa base no tenía cuentas: el fijo queda sin dueño hasta que se cree la primera.
    crear_usuario(con, "duena@ejemplo.com", "hash-inventado")

    assert listar_fijos(con, USUARIO) == [{
        "id": 7, "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo",
        "monto": 3000000, "desde_mes": "2026-12", "usuario_id": USUARIO,
    }]
    con.close()


def test_meses_registrados_por_tipo_y_categoria(conexion):
    agregar_movimiento(conexion, USUARIO, "ingreso", 3000000, "2026-12-03", "Sueldo", "")
    agregar_movimiento(conexion, USUARIO, "ingreso", 3000000, "2027-01-02", "Sueldo", "")
    agregar_movimiento(conexion, USUARIO, "gasto", 1000, "2027-02-01", "Sueldo", "")     # gasto: no cuenta
    agregar_movimiento(conexion, USUARIO, "ingreso", 500000, "2027-03-01", "Otros", "")  # otra categoría

    assert meses_registrados(conexion, USUARIO, "ingreso", "Sueldo") == {"2026-12", "2027-01"}


# ---------- Evolución: totales de cada mes ----------

def test_totales_por_mes(con_datos):
    totales = totales_por_mes(con_datos, USUARIO, "2026-11", "2026-12")

    assert totales == {
        "2026-11": {"ingresos": 5000000, "gastos": 300000},
        "2026-12": {"ingresos": 5000000, "gastos": 65000},
    }


def test_totales_por_mes_respeta_el_rango(con_datos):
    assert list(totales_por_mes(con_datos, USUARIO, "2026-12", "2027-03")) == ["2026-12"]
    assert totales_por_mes(con_datos, USUARIO, "2027-01", "2027-03") == {}


def test_totales_por_mes_rechaza_meses_invalidos(conexion):
    with pytest.raises(ValueError, match="Mes no válido"):
        totales_por_mes(conexion, USUARIO, "2026-13", "2026-12")


# ---------- Usuarios ----------

import sqlite3

from app.db import buscar_usuario_por_correo, obtener_usuario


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


# ---------- Datos separados por cuenta ----------

OTRA = 2   # una segunda cuenta


@pytest.fixture
def dos_cuentas(conexion):
    """La cuenta USUARIO y la cuenta OTRA, cada una con sus datos."""
    assert crear_usuario(conexion, "otra@ejemplo.com", "hash-inventado") == OTRA
    for cuenta, monto in ((USUARIO, 100000), (OTRA, 900000)):
        agregar_movimiento(conexion, cuenta, "gasto", monto, "2026-12-05", "Comida", "")
        agregar_fijo(conexion, cuenta, "Sueldo", "ingreso", "Sueldo", monto, "2026-12")
        guardar_presupuesto(conexion, cuenta, "Comida", monto)   # misma categoría en las dos
    return conexion


def test_cada_cuenta_solo_lee_lo_suyo(dos_cuentas):
    con = dos_cuentas

    assert [m["monto"] for m in listar_movimientos(con, USUARIO)] == [100000]
    assert calcular_saldo(con, USUARIO) == -100000
    assert resumir(con, USUARIO)["gastos"] == 100000
    assert gastos_por_categoria(con, USUARIO) == [{"categoria": "Comida", "total": 100000}]
    assert totales_por_mes(con, USUARIO, "2026-12", "2026-12") == {
        "2026-12": {"ingresos": 0, "gastos": 100000}}
    assert [f["monto"] for f in listar_fijos(con, USUARIO)] == [100000]
    assert listar_presupuestos(con, USUARIO) == [{"categoria": "Comida", "monto": 100000}]
    assert presupuestos_con_gasto(con, USUARIO, "2026-12") == [
        {"categoria": "Comida", "presupuesto": 100000, "gastado": 100000}]


def test_una_cuenta_nueva_no_ve_nada_de_las_demas(dos_cuentas):
    con = dos_cuentas
    nueva = crear_usuario(con, "nueva@ejemplo.com", "hash-inventado")

    assert listar_movimientos(con, nueva) == []
    assert calcular_saldo(con, nueva) == 0
    assert listar_categorias(con, nueva) == []
    assert listar_fijos(con, nueva) == []
    assert listar_presupuestos(con, nueva) == []
    assert meses_registrados(con, nueva, "gasto", "Comida") == set()


def test_no_se_puede_tocar_lo_de_otra_cuenta(dos_cuentas):
    con = dos_cuentas
    ajeno = listar_movimientos(con, OTRA)[0]["id"]
    fijo_ajeno = listar_fijos(con, OTRA)[0]["id"]

    # Para USUARIO, lo de OTRA es como si no existiera.
    assert obtener_movimiento(con, USUARIO, ajeno) is None
    assert actualizar_movimiento(con, USUARIO, ajeno, "gasto", 1, "2026-12-05", "X", "") is False
    assert borrar_movimiento(con, USUARIO, ajeno) is False
    assert obtener_fijo(con, USUARIO, fijo_ajeno) is None
    assert actualizar_fijo(con, USUARIO, fijo_ajeno, "X", "gasto", "X", 1, "2026-12") is False
    assert borrar_fijo(con, USUARIO, fijo_ajeno) is False
    borrar_presupuesto(con, USUARIO, "Comida")            # borra solo el de USUARIO

    # Lo de OTRA sigue intacto.
    assert obtener_movimiento(con, OTRA, ajeno)["monto"] == 900000
    assert obtener_fijo(con, OTRA, fijo_ajeno)["monto"] == 900000
    assert listar_presupuestos(con, OTRA) == [{"categoria": "Comida", "monto": 900000}]


def test_cada_dato_debe_ser_de_una_cuenta_que_exista(conexion):
    with pytest.raises(sqlite3.IntegrityError):
        agregar_movimiento(conexion, 999, "gasto", 1000, "2026-12-05", "Comida", "")


def crear_base_anterior_a_las_cuentas(ruta, con_cuenta):
    """Una base como las de antes de la fase 2: tablas sin usuario_id (y quizá ya con cuenta)."""
    con = conectar(ruta)
    con.executescript("""
        CREATE TABLE movimientos (id INTEGER PRIMARY KEY, tipo TEXT NOT NULL, monto INTEGER NOT NULL,
            fecha TEXT NOT NULL, categoria TEXT NOT NULL, descripcion TEXT NOT NULL DEFAULT '') STRICT;
        CREATE TABLE presupuestos (categoria TEXT PRIMARY KEY, monto INTEGER NOT NULL) STRICT;
        CREATE TABLE fijos (id INTEGER PRIMARY KEY, nombre TEXT NOT NULL, tipo TEXT NOT NULL,
            categoria TEXT NOT NULL, monto INTEGER NOT NULL, desde_mes TEXT NOT NULL) STRICT;
        INSERT INTO movimientos VALUES (1, 'gasto', 45000, '2026-12-02', 'Comida', 'viejo');
        INSERT INTO presupuestos VALUES ('Comida', 800000);
        INSERT INTO fijos VALUES (1, 'Sueldo', 'ingreso', 'Sueldo', 3000000, '2026-12');
    """)
    if con_cuenta:
        con.executescript("""
            CREATE TABLE usuarios (id INTEGER PRIMARY KEY, correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
                clave_hash TEXT NOT NULL, creado TEXT NOT NULL) STRICT;
            INSERT INTO usuarios VALUES (1, 'duena@ejemplo.com', 'hash-inventado', '2026-12-08');
        """)
    return con


def todo_es_de(con, cuenta):
    """True si los datos de la base anterior aparecen, completos, en esa cuenta."""
    return (
        [m["descripcion"] for m in listar_movimientos(con, cuenta)] == ["viejo"]
        and listar_presupuestos(con, cuenta) == [{"categoria": "Comida", "monto": 800000}]
        and [f["nombre"] for f in listar_fijos(con, cuenta)] == ["Sueldo"]
    )


def test_base_anterior_con_cuenta_pasa_todo_a_esa_cuenta(tmp_path):
    # Es el caso de quien ya usaba la app y creó su cuenta en el paso 1 de la fase 2.
    con = crear_base_anterior_a_las_cuentas(tmp_path / "vieja.sqlite", con_cuenta=True)

    crear_tablas(con)
    crear_tablas(con)  # una segunda vez no debe hacer nada

    assert todo_es_de(con, USUARIO)
    otra = crear_usuario(con, "otra@ejemplo.com", "hash-inventado")
    assert listar_movimientos(con, otra) == []
    guardar_presupuesto(con, otra, "Comida", 5000)   # la categoría ya no es única en toda la base
    assert listar_presupuestos(con, USUARIO) == [{"categoria": "Comida", "monto": 800000}]
    con.close()


def test_datos_sin_dueno_los_adopta_solo_la_primera_cuenta(tmp_path):
    con = crear_base_anterior_a_las_cuentas(tmp_path / "vieja.sqlite", con_cuenta=False)
    crear_tablas(con)

    primera = crear_usuario(con, "primera@ejemplo.com", "hash-inventado")
    segunda = crear_usuario(con, "segunda@ejemplo.com", "hash-inventado")

    assert todo_es_de(con, primera)
    assert listar_movimientos(con, segunda) == []
    con.close()
