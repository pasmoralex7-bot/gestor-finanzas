"""Base de datos SQLite: guardar y leer movimientos (ingresos y gastos).

SQLite guarda todo en un solo archivo, así los datos siguen ahí al cerrar la app.
"""

import re
import sqlite3
from datetime import date

TIPOS_VALIDOS = ("ingreso", "gasto")

# Un mes en formato AAAA-MM, con el mes entre 01 y 12.
_FORMATO_MES = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


def conectar(ruta):
    """Abre (o crea, si no existe) el archivo de base de datos."""
    conexion = sqlite3.connect(ruta)
    # Permite leer las columnas por nombre: fila["monto"] en vez de fila[2].
    conexion.row_factory = sqlite3.Row
    # Que SQLite compruebe los REFERENCES: cada dato debe pertenecer a una cuenta que exista.
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion


# Cada movimiento, presupuesto y fijo es de una cuenta (usuario_id). Puede quedar vacío
# (NULL) solo en datos de antes de que existieran las cuentas, hasta que la primera
# cuenta los adopta (ver crear_usuario). Ninguna consulta muestra datos sin dueño.

# Presupuesto mensual por categoría: el mismo para todos los meses.
# UNIQUE: como mucho un presupuesto por categoría en cada cuenta.
_TABLA_PRESUPUESTOS = """
    CREATE TABLE IF NOT EXISTS presupuestos (
        id         INTEGER PRIMARY KEY,
        usuario_id INTEGER REFERENCES usuarios (id),
        categoria  TEXT    NOT NULL,
        monto      INTEGER NOT NULL CHECK (monto > 0),
        UNIQUE (usuario_id, categoria)
    ) STRICT
"""


def crear_tablas(conexion):
    """Crea las tablas si todavía no existen (no borra nada)."""
    # STRICT hace que SQLite rechace, por ejemplo, un float en una columna INTEGER.
    # Los CHECK son una segunda barrera por si algún dato inválido se cuela.

    # Cuentas de usuario. La contraseña nunca se guarda: solo su "huella" cifrada
    # (clave_hash), de la que no se puede volver a la contraseña.
    # COLLATE NOCASE: "Ana@x.com" y "ana@x.com" cuentan como el mismo correo.
    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS usuarios (
            id         INTEGER PRIMARY KEY,
            correo     TEXT    NOT NULL UNIQUE COLLATE NOCASE,
            clave_hash TEXT    NOT NULL,
            creado     TEXT    NOT NULL
        ) STRICT
        """
    )
    # Bases de datos de versiones anteriores: se ponen al día sin perder nada.
    _quitar_dias_de_fijos(conexion)
    _agregar_dueno(conexion)
    _agregar_dueno_a_presupuestos(conexion)

    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS movimientos (
            id          INTEGER PRIMARY KEY,
            tipo        TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
            monto       INTEGER NOT NULL CHECK (monto > 0),
            fecha       TEXT    NOT NULL,
            categoria   TEXT    NOT NULL,
            descripcion TEXT    NOT NULL DEFAULT '',
            usuario_id  INTEGER REFERENCES usuarios (id)
        ) STRICT
        """
    )
    conexion.execute(_TABLA_PRESUPUESTOS)
    # Movimientos fijos (por ejemplo el sueldo): el "molde" del botón "Cobrar".
    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS fijos (
            id         INTEGER PRIMARY KEY,
            nombre     TEXT    NOT NULL,
            tipo       TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
            categoria  TEXT    NOT NULL,
            monto      INTEGER NOT NULL CHECK (monto > 0),
            desde_mes  TEXT    NOT NULL,
            usuario_id INTEGER REFERENCES usuarios (id)
        ) STRICT
        """
    )
    conexion.commit()


def _columnas(conexion, tabla):
    """Nombres de las columnas de una tabla (vacío si la tabla no existe)."""
    return {fila["name"] for fila in conexion.execute("SELECT name FROM pragma_table_info(?)", (tabla,))}


# Sentencias para dar dueño a movimientos y fijos de versiones anteriores
# (texto fijo, sin datos de nadie). El dueño es la primera cuenta, si ya existe.
_AGREGAR_DUENO = {
    "movimientos": (
        "ALTER TABLE movimientos ADD COLUMN usuario_id INTEGER REFERENCES usuarios (id)",
        "UPDATE movimientos SET usuario_id = (SELECT MIN(id) FROM usuarios)",
    ),
    "fijos": (
        "ALTER TABLE fijos ADD COLUMN usuario_id INTEGER REFERENCES usuarios (id)",
        "UPDATE fijos SET usuario_id = (SELECT MIN(id) FROM usuarios)",
    ),
}


def _agregar_dueno(conexion):
    """Agrega la columna usuario_id a movimientos y fijos de bases anteriores a las cuentas."""
    for tabla, (agregar_columna, asignar_dueno) in _AGREGAR_DUENO.items():
        columnas = _columnas(conexion, tabla)
        if columnas and "usuario_id" not in columnas:
            conexion.execute(agregar_columna)
            conexion.execute(asignar_dueno)


def _agregar_dueno_a_presupuestos(conexion):
    """Presupuestos de bases anteriores: antes la categoría era única en toda la base;
    ahora lo es dentro de cada cuenta. SQLite no deja cambiar eso en una tabla existente,
    así que se crea la nueva, se copian los datos (con su dueño) y se borra la vieja."""
    columnas = _columnas(conexion, "presupuestos")
    if not columnas or "usuario_id" in columnas:
        return
    conexion.execute("ALTER TABLE presupuestos RENAME TO presupuestos_viejo")
    conexion.execute(_TABLA_PRESUPUESTOS)
    conexion.execute(
        "INSERT INTO presupuestos (usuario_id, categoria, monto)"
        " SELECT (SELECT MIN(id) FROM usuarios), categoria, monto FROM presupuestos_viejo"
    )
    conexion.execute("DROP TABLE presupuestos_viejo")


def _quitar_dias_de_fijos(conexion):
    """Convierte la tabla `fijos` del formato viejo (con días habituales) al nuevo.

    Antes cada fijo guardaba "del día 2 al 5"; desde que existe el botón "Cobrar"
    esos días no se usan. SQLite no deja borrar esas columnas directamente
    (las usa un CHECK), así que se crea la tabla nueva, se copian los datos
    y se borra la vieja. Si la tabla no existe o ya está convertida, no hace nada.
    """
    if "dia_desde" not in _columnas(conexion, "fijos"):
        return
    conexion.execute("ALTER TABLE fijos RENAME TO fijos_viejo")
    conexion.execute(
        """
        CREATE TABLE fijos (
            id        INTEGER PRIMARY KEY,
            nombre    TEXT    NOT NULL,
            tipo      TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
            categoria TEXT    NOT NULL,
            monto     INTEGER NOT NULL CHECK (monto > 0),
            desde_mes TEXT    NOT NULL
        ) STRICT
        """
    )
    conexion.execute(
        "INSERT INTO fijos (id, nombre, tipo, categoria, monto, desde_mes)"
        " SELECT id, nombre, tipo, categoria, monto, desde_mes FROM fijos_viejo"
    )
    conexion.execute("DROP TABLE fijos_viejo")


def _validar(tipo, monto, fecha, categoria):
    """Lanza ValueError con un mensaje claro si algún dato no es válido."""
    if tipo not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo no válido: {tipo!r}. Debe ser 'ingreso' o 'gasto'.")

    # type(...) is int (y no isinstance) para rechazar también True/False.
    if type(monto) is not int or monto <= 0:
        raise ValueError("El monto debe ser un número entero mayor que cero.")

    try:
        es_iso = date.fromisoformat(fecha).isoformat() == fecha
    except (TypeError, ValueError):
        es_iso = False
    if not es_iso:
        raise ValueError(f"Fecha no válida: {fecha!r}. Formato: AAAA-MM-DD.")

    if not categoria.strip():
        raise ValueError("La categoría es obligatoria.")


def agregar_movimiento(conexion, id_usuario, tipo, monto, fecha, categoria, descripcion):
    """Guarda un movimiento nuevo de esa cuenta y devuelve su id."""
    _validar(tipo, monto, fecha, categoria)
    cursor = conexion.execute(
        "INSERT INTO movimientos (usuario_id, tipo, monto, fecha, categoria, descripcion)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (id_usuario, tipo, monto, fecha, categoria.strip(), descripcion.strip()),
    )
    conexion.commit()
    return cursor.lastrowid


def es_mes_valido(mes):
    """True si `mes` tiene el formato AAAA-MM (por ejemplo "2026-12")."""
    return bool(_FORMATO_MES.fullmatch(mes))


def _condiciones(id_usuario, mes, categoria):
    """Arma la parte WHERE de la consulta: siempre la cuenta, y los filtros que se usen.

    Devuelve (texto_sql, valores).
    Los valores van aparte (con "?") para que SQLite los trate como datos
    y nunca como código: así se evitan errores y ataques de "inyección SQL".
    """
    partes, valores = ["usuario_id = ?"], [id_usuario]
    if mes is not None:
        if not es_mes_valido(mes):
            raise ValueError(f"Mes no válido: {mes!r}. Formato: AAAA-MM.")
        # Las fechas son "AAAA-MM-DD": sus 7 primeros caracteres son el mes.
        partes.append("substr(fecha, 1, 7) = ?")
        valores.append(mes)
    if categoria is not None:
        partes.append("categoria = ?")
        valores.append(categoria)
    return " WHERE " + " AND ".join(partes), valores


def listar_movimientos(conexion, id_usuario, mes=None, categoria=None):
    """Devuelve los movimientos de la cuenta, del más reciente al más antiguo.

    `mes` ("AAAA-MM") y `categoria` son filtros opcionales: None = sin filtrar.
    """
    donde, valores = _condiciones(id_usuario, mes, categoria)
    # Bandit avisa de "posible inyección SQL" porque se pega texto a la consulta (marcado abajo).
    # Es falsa alarma: `donde` solo contiene texto fijo armado por _condiciones(), y los
    # datos de la persona van aparte, en `valores`, con "?".
    filas = conexion.execute(
        f"SELECT * FROM movimientos{donde} ORDER BY fecha DESC, id DESC",  # nosec B608
        valores,
    ).fetchall()
    return [dict(fila) for fila in filas]


def resumir(conexion, id_usuario, mes=None, categoria=None):
    """Totales de ingresos y gastos (con los mismos filtros que la lista)."""
    donde, valores = _condiciones(id_usuario, mes, categoria)
    # Bandit avisa de "posible inyección SQL" porque se pega texto a la consulta (marcado abajo).
    # Es falsa alarma: `donde` solo contiene texto fijo armado por _condiciones(), y los
    # datos de la persona van aparte, en `valores`, con "?".
    ingresos, gastos = conexion.execute(
        f"""
        SELECT
            COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto END), 0),
            COALESCE(SUM(CASE WHEN tipo = 'gasto'   THEN monto END), 0)
        FROM movimientos{donde}
        """,  # nosec B608
        valores,
    ).fetchone()
    return {"ingresos": ingresos, "gastos": gastos, "balance": ingresos - gastos}


def listar_categorias(conexion, id_usuario):
    """Las categorías que la cuenta ya usó, sin repetir y en orden alfabético."""
    filas = conexion.execute(
        "SELECT DISTINCT categoria FROM movimientos WHERE usuario_id = ? ORDER BY categoria",
        (id_usuario,),
    ).fetchall()
    return [fila[0] for fila in filas]


def calcular_saldo(conexion, id_usuario):
    """Devuelve el saldo total de la cuenta: suma de ingresos menos suma de gastos."""
    # COALESCE(..., 0) hace que sin movimientos el resultado sea 0 y no "nada".
    fila = conexion.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto ELSE -monto END), 0)
        FROM movimientos
        WHERE usuario_id = ?
        """,
        (id_usuario,),
    ).fetchone()
    return fila[0]


def obtener_movimiento(conexion, id_usuario, id_movimiento):
    """Devuelve un movimiento de la cuenta, o None si no existe o es de otra cuenta."""
    fila = conexion.execute(
        "SELECT * FROM movimientos WHERE id = ? AND usuario_id = ?", (id_movimiento, id_usuario)
    ).fetchone()
    return dict(fila) if fila else None


def actualizar_movimiento(conexion, id_usuario, id_movimiento, tipo, monto, fecha, categoria,
                          descripcion):
    """Cambia los datos de un movimiento. False si no existe o es de otra cuenta."""
    _validar(tipo, monto, fecha, categoria)
    cursor = conexion.execute(
        "UPDATE movimientos"
        " SET tipo = ?, monto = ?, fecha = ?, categoria = ?, descripcion = ?"
        " WHERE id = ? AND usuario_id = ?",
        (tipo, monto, fecha, categoria.strip(), descripcion.strip(), id_movimiento, id_usuario),
    )
    conexion.commit()
    # rowcount = cuántas filas cambió: 0 significa que no había ninguna con ese id.
    return cursor.rowcount == 1


def borrar_movimiento(conexion, id_usuario, id_movimiento):
    """Elimina un movimiento. False si no existe o es de otra cuenta."""
    cursor = conexion.execute(
        "DELETE FROM movimientos WHERE id = ? AND usuario_id = ?", (id_movimiento, id_usuario)
    )
    conexion.commit()
    return cursor.rowcount == 1


def gastos_por_categoria(conexion, id_usuario, mes=None, categoria=None):
    """Total gastado en cada categoría, de mayor a menor (para el gráfico).

    Usa los mismos filtros que la lista. Devuelve [{"categoria": ..., "total": ...}].
    """
    donde, valores = _condiciones(id_usuario, mes, categoria)
    donde += " AND tipo = 'gasto'"      # solo gastos, además de los otros filtros
    # Bandit avisa de "posible inyección SQL" porque se pega texto a la consulta (marcado abajo).
    # Es falsa alarma: `donde` solo contiene texto fijo armado por _condiciones(), y los
    # datos de la persona van aparte, en `valores`, con "?".
    filas = conexion.execute(
        f"""
        SELECT categoria, SUM(monto) AS total
        FROM movimientos{donde}
        GROUP BY categoria
        ORDER BY total DESC, categoria
        """,  # nosec B608
        valores,
    ).fetchall()
    return [dict(fila) for fila in filas]


# ---------- Presupuestos ----------

def guardar_presupuesto(conexion, id_usuario, categoria, monto):
    """Pone (o cambia, si ya existía) el presupuesto mensual de una categoría."""
    categoria = categoria.strip()
    if not categoria:
        raise ValueError("La categoría es obligatoria.")
    if type(monto) is not int or monto <= 0:
        raise ValueError("El presupuesto debe ser un número entero mayor que cero.")
    # ON CONFLICT: si la categoría ya tenía presupuesto, se actualiza el monto.
    conexion.execute(
        "INSERT INTO presupuestos (usuario_id, categoria, monto) VALUES (?, ?, ?)"
        " ON CONFLICT (usuario_id, categoria) DO UPDATE SET monto = excluded.monto",
        (id_usuario, categoria, monto),
    )
    conexion.commit()


def listar_presupuestos(conexion, id_usuario):
    """Los presupuestos de la cuenta, en orden alfabético de categoría."""
    filas = conexion.execute(
        "SELECT categoria, monto FROM presupuestos WHERE usuario_id = ? ORDER BY categoria",
        (id_usuario,),
    ).fetchall()
    return [dict(fila) for fila in filas]


def borrar_presupuesto(conexion, id_usuario, categoria):
    """Quita el presupuesto de una categoría de la cuenta. False si no existía."""
    cursor = conexion.execute(
        "DELETE FROM presupuestos WHERE categoria = ? AND usuario_id = ?", (categoria, id_usuario)
    )
    conexion.commit()
    return cursor.rowcount == 1


def presupuestos_con_gasto(conexion, id_usuario, mes, categoria=None):
    """Cada presupuesto junto con lo gastado en esa categoría durante `mes` (AAAA-MM).

    Devuelve [{"categoria", "presupuesto", "gastado"}] en orden alfabético.
    """
    if not es_mes_valido(mes):
        raise ValueError(f"Mes no válido: {mes!r}. Formato: AAAA-MM.")

    # LEFT JOIN: aparecen todos los presupuestos, aunque ese mes no haya gastos (gastado 0).
    consulta = """
        SELECT p.categoria,
               p.monto AS presupuesto,
               COALESCE(SUM(m.monto), 0) AS gastado
        FROM presupuestos p
        LEFT JOIN movimientos m
               ON m.usuario_id = p.usuario_id
              AND m.categoria = p.categoria
              AND m.tipo = 'gasto'
              AND substr(m.fecha, 1, 7) = ?
        WHERE p.usuario_id = ?
    """
    valores = [mes, id_usuario]
    if categoria is not None:
        consulta += " AND p.categoria = ?"
        valores.append(categoria)
    consulta += " GROUP BY p.categoria ORDER BY p.categoria"

    return [dict(fila) for fila in conexion.execute(consulta, valores).fetchall()]


# ---------- Movimientos fijos ----------

def _validar_fijo(nombre, tipo, categoria, monto, desde_mes):
    """Lanza ValueError con un mensaje claro si algún dato del fijo no es válido."""
    if not nombre.strip():
        raise ValueError("El nombre es obligatorio.")
    if tipo not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo no válido: {tipo!r}. Debe ser 'ingreso' o 'gasto'.")
    if not categoria.strip():
        raise ValueError("La categoría es obligatoria.")
    if type(monto) is not int or monto <= 0:
        raise ValueError("El monto debe ser un número entero mayor que cero.")
    if not es_mes_valido(desde_mes):
        raise ValueError(f"Mes no válido: {desde_mes!r}. Formato: AAAA-MM.")


def agregar_fijo(conexion, id_usuario, nombre, tipo, categoria, monto, desde_mes):
    """Guarda un movimiento fijo nuevo de la cuenta y devuelve su id."""
    _validar_fijo(nombre, tipo, categoria, monto, desde_mes)
    cursor = conexion.execute(
        "INSERT INTO fijos (usuario_id, nombre, tipo, categoria, monto, desde_mes)"
        " VALUES (?, ?, ?, ?, ?, ?)",
        (id_usuario, nombre.strip(), tipo, categoria.strip(), monto, desde_mes),
    )
    conexion.commit()
    return cursor.lastrowid


def listar_fijos(conexion, id_usuario):
    """Los movimientos fijos de la cuenta, por nombre."""
    filas = conexion.execute(
        "SELECT * FROM fijos WHERE usuario_id = ? ORDER BY nombre, id", (id_usuario,)
    ).fetchall()
    return [dict(fila) for fila in filas]


def obtener_fijo(conexion, id_usuario, id_fijo):
    """Un movimiento fijo de la cuenta, o None si no existe o es de otra cuenta."""
    fila = conexion.execute(
        "SELECT * FROM fijos WHERE id = ? AND usuario_id = ?", (id_fijo, id_usuario)
    ).fetchone()
    return dict(fila) if fila else None


def actualizar_fijo(conexion, id_usuario, id_fijo, nombre, tipo, categoria, monto, desde_mes):
    """Cambia un fijo (por ejemplo, un aumento de sueldo). False si no existe o es de otra cuenta."""
    _validar_fijo(nombre, tipo, categoria, monto, desde_mes)
    cursor = conexion.execute(
        "UPDATE fijos SET nombre = ?, tipo = ?, categoria = ?, monto = ?, desde_mes = ?"
        " WHERE id = ? AND usuario_id = ?",
        (nombre.strip(), tipo, categoria.strip(), monto, desde_mes, id_fijo, id_usuario),
    )
    conexion.commit()
    return cursor.rowcount == 1


def borrar_fijo(conexion, id_usuario, id_fijo):
    """Quita un fijo (los movimientos ya registrados se quedan). False si no existía."""
    cursor = conexion.execute(
        "DELETE FROM fijos WHERE id = ? AND usuario_id = ?", (id_fijo, id_usuario)
    )
    conexion.commit()
    return cursor.rowcount == 1


def meses_registrados(conexion, id_usuario, tipo, categoria):
    """Meses ("AAAA-MM") en los que hay al menos un movimiento de ese tipo y categoría.

    Así se sabe si el fijo de un mes ya se cobró o pagó.
    """
    filas = conexion.execute(
        "SELECT DISTINCT substr(fecha, 1, 7) FROM movimientos"
        " WHERE usuario_id = ? AND tipo = ? AND categoria = ?",
        (id_usuario, tipo, categoria),
    ).fetchall()
    return {fila[0] for fila in filas}


def totales_por_mes(conexion, id_usuario, desde, hasta):
    """Ingresos y gastos de cada mes entre `desde` y `hasta` ("AAAA-MM", incluidos).

    Devuelve {"2026-12": {"ingresos": ..., "gastos": ...}, ...}.
    Los meses sin movimientos no aparecen (quien la usa los completa con cero).
    """
    for mes in (desde, hasta):
        if not es_mes_valido(mes):
            raise ValueError(f"Mes no válido: {mes!r}. Formato: AAAA-MM.")
    filas = conexion.execute(
        """
        SELECT
            substr(fecha, 1, 7) AS mes,
            COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto END), 0) AS ingresos,
            COALESCE(SUM(CASE WHEN tipo = 'gasto'   THEN monto END), 0) AS gastos
        FROM movimientos
        WHERE usuario_id = ? AND substr(fecha, 1, 7) BETWEEN ? AND ?
        GROUP BY mes
        ORDER BY mes
        """,
        (id_usuario, desde, hasta),
    ).fetchall()
    return {fila["mes"]: {"ingresos": fila["ingresos"], "gastos": fila["gastos"]} for fila in filas}


# ---------- Usuarios ----------

def crear_usuario(conexion, correo, clave_hash):
    """Guarda una cuenta nueva y devuelve su id.

    Si el correo ya existe, SQLite lanza sqlite3.IntegrityError (lo impide el UNIQUE).
    """
    cursor = conexion.execute(
        "INSERT INTO usuarios (correo, clave_hash, creado) VALUES (?, ?, ?)",
        (correo, clave_hash, date.today().isoformat()),
    )
    id_usuario = cursor.lastrowid
    if conexion.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0] == 1:
        # Primera cuenta: se queda con los datos de antes de que existieran las cuentas.
        for adoptar in _ADOPTAR_DATOS_SIN_DUENO:
            conexion.execute(adoptar, (id_usuario,))
    conexion.commit()
    return id_usuario


_ADOPTAR_DATOS_SIN_DUENO = (
    "UPDATE movimientos SET usuario_id = ? WHERE usuario_id IS NULL",
    "UPDATE presupuestos SET usuario_id = ? WHERE usuario_id IS NULL",
    "UPDATE fijos SET usuario_id = ? WHERE usuario_id IS NULL",
)


def obtener_usuario(conexion, id_usuario):
    """La cuenta con ese id, o None si no existe."""
    fila = conexion.execute("SELECT * FROM usuarios WHERE id = ?", (id_usuario,)).fetchone()
    return dict(fila) if fila else None


def buscar_usuario_por_correo(conexion, correo):
    """La cuenta con ese correo (sin distinguir mayúsculas), o None."""
    fila = conexion.execute("SELECT * FROM usuarios WHERE correo = ?", (correo,)).fetchone()
    return dict(fila) if fila else None
