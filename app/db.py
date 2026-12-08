"""Base de datos PostgreSQL (en Supabase): guardar y leer los datos de cada cuenta.

La dirección de la base viene de la configuración (DATABASE_URL en `.env`): la real
apunta a Supabase; la de los tests, a un PostgreSQL instalado en la computadora.

Reglas que se cumplen en TODAS las consultas:
- Los valores van aparte, con `%s`: PostgreSQL los trata como datos y nunca como
  código (así se evitan los ataques de "inyección SQL").
- Siempre se filtra por la cuenta (`usuario_id`): cada persona solo ve y toca lo suyo.
"""

import re
from datetime import date

import psycopg
from psycopg import sql
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool

TIPOS_VALIDOS = ("ingreso", "gasto")

# Un mes en formato AAAA-MM, con el mes entre 01 y 12.
_FORMATO_MES = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


# Opciones de cada conexión:
# - row_factory=dict_row: cada fila llega como diccionario, fila["monto"] en vez de fila[2].
# - prepare_threshold=None: psycopg no "prepara" consultas por su cuenta. En Vercel la app se
#   conecta por el "transaction pooler" de Supabase, que no admite consultas preparadas.
OPCIONES_DE_CONEXION = {"row_factory": dict_row, "prepare_threshold": None}


def conectar(direccion):
    """Abre una conexión a la base de datos de esa dirección (postgresql://...)."""
    return psycopg.connect(direccion, **OPCIONES_DE_CONEXION)


def crear_pool(direccion):
    """Un "pool": unas pocas conexiones que quedan abiertas y se reutilizan.

    Conectarse a Supabase cuesta unos 300 ms; con el pool solo se paga una vez, no en cada
    página. check_connection comprueba que la conexión siga viva antes de prestarla
    (Supabase puede cortar las que pasan mucho tiempo sin uso).
    """
    return ConnectionPool(
        direccion,
        kwargs=OPCIONES_DE_CONEXION,
        min_size=1,
        max_size=4,
        check=ConnectionPool.check_connection,
        open=True,
    )


# Montos en BIGINT: números enteros (los guaraníes no tienen céntimos), hasta
# 9 trillones; nunca decimales. Fechas en texto ISO (AAAA-MM-DD).
# Cada movimiento, presupuesto y fijo es de una cuenta (usuario_id, obligatorio).
_TABLAS = (
    # Cuentas de usuario. La contraseña nunca se guarda: solo su "huella" cifrada
    # (clave_hash), de la que no se puede volver a la contraseña.
    """
    CREATE TABLE IF NOT EXISTS usuarios (
        id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        correo     TEXT NOT NULL,
        clave_hash TEXT NOT NULL,
        creado     TEXT NOT NULL
    )
    """,
    # "Ana@x.com" y "ana@x.com" cuentan como el mismo correo.
    "CREATE UNIQUE INDEX IF NOT EXISTS usuarios_correo_unico ON usuarios (lower(correo))",
    """
    CREATE TABLE IF NOT EXISTS movimientos (
        id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        usuario_id  BIGINT NOT NULL REFERENCES usuarios (id),
        tipo        TEXT   NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
        monto       BIGINT NOT NULL CHECK (monto > 0),
        fecha       TEXT   NOT NULL,
        categoria   TEXT   NOT NULL,
        descripcion TEXT   NOT NULL DEFAULT ''
    )
    """,
    # Presupuesto mensual por categoría: el mismo para todos los meses.
    # UNIQUE: como mucho un presupuesto por categoría en cada cuenta.
    """
    CREATE TABLE IF NOT EXISTS presupuestos (
        id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        usuario_id BIGINT NOT NULL REFERENCES usuarios (id),
        categoria  TEXT   NOT NULL,
        monto      BIGINT NOT NULL CHECK (monto > 0),
        UNIQUE (usuario_id, categoria)
    )
    """,
    # Movimientos fijos (por ejemplo el sueldo): el "molde" del botón "Cobrar".
    """
    CREATE TABLE IF NOT EXISTS fijos (
        id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
        usuario_id BIGINT NOT NULL REFERENCES usuarios (id),
        nombre     TEXT   NOT NULL,
        tipo       TEXT   NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
        categoria  TEXT   NOT NULL,
        monto      BIGINT NOT NULL CHECK (monto > 0),
        desde_mes  TEXT   NOT NULL
    )
    """,
)


NOMBRES_DE_TABLAS = ("usuarios", "movimientos", "presupuestos", "fijos")

# Roles con los que entra la API pública de Supabase (con la clave "anon" que cualquiera
# puede ver en una web). Esta app no usa esa API: habla con la base directamente.
ROLES_DE_LA_API = ("anon", "authenticated")


def crear_tablas(conexion):
    """Crea las tablas si todavía no existen (no borra nada) y las protege."""
    for sentencia in _TABLAS:
        conexion.execute(sentencia)
    _cerrar_la_api_publica(conexion)
    conexion.commit()


def _cerrar_la_api_publica(conexion):
    """Que nadie pueda leer ni cambiar las tablas por la API pública de Supabase.

    Supabase publica cada tabla nueva por esa API. Dos barreras, como recomienda su
    documentación:
    1. Seguridad por filas (RLS) activada y sin reglas: la API no ve ninguna fila.
       La app no se ve afectada: entra como dueña de las tablas.
    2. Se quitan a los roles de la API los permisos sobre las tablas y sus contadores de id.
    (En un PostgreSQL que no es Supabase esos roles no existen y el paso 2 no hace nada.)
    """
    for tabla in NOMBRES_DE_TABLAS:
        conexion.execute(sql.SQL("ALTER TABLE {} ENABLE ROW LEVEL SECURITY")
                         .format(sql.Identifier(tabla)))
    roles = conexion.execute(
        "SELECT rolname FROM pg_roles WHERE rolname = ANY(%s)", (list(ROLES_DE_LA_API),)
    ).fetchall()
    for fila in roles:
        rol = sql.Identifier(fila["rolname"])
        tablas = sql.SQL(", ").join(sql.Identifier(tabla) for tabla in NOMBRES_DE_TABLAS)
        conexion.execute(sql.SQL("REVOKE ALL ON {} FROM {}").format(tablas, rol))
        conexion.execute(sql.SQL("REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM {}").format(rol))


# ---------- Movimientos ----------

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
    fila = conexion.execute(
        "INSERT INTO movimientos (usuario_id, tipo, monto, fecha, categoria, descripcion)"
        " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (id_usuario, tipo, monto, fecha, categoria.strip(), descripcion.strip()),
    ).fetchone()
    conexion.commit()
    return fila["id"]


def es_mes_valido(mes):
    """True si `mes` tiene el formato AAAA-MM (por ejemplo "2026-12")."""
    return bool(_FORMATO_MES.fullmatch(mes))


def _condiciones(id_usuario, mes, categoria):
    """Arma la parte WHERE de la consulta: siempre la cuenta, y los filtros que se usen.

    Devuelve (texto_sql, valores). El texto solo tiene partes fijas escritas aquí;
    los valores van aparte, con %s.
    """
    partes, valores = ["usuario_id = %s"], [id_usuario]
    if mes is not None:
        if not es_mes_valido(mes):
            raise ValueError(f"Mes no válido: {mes!r}. Formato: AAAA-MM.")
        # Las fechas son "AAAA-MM-DD": sus 7 primeros caracteres son el mes.
        partes.append("substr(fecha, 1, 7) = %s")
        valores.append(mes)
    if categoria is not None:
        partes.append("categoria = %s")
        valores.append(categoria)
    return " WHERE " + " AND ".join(partes), valores


# En PostgreSQL, SUM de enteros devuelve un número "numeric" (que Python lee como
# decimal). ::bigint lo vuelve a convertir en entero, como manda la regla del dinero.

def listar_movimientos(conexion, id_usuario, mes=None, categoria=None):
    """Devuelve los movimientos de la cuenta, del más reciente al más antiguo.

    `mes` ("AAAA-MM") y `categoria` son filtros opcionales: None = sin filtrar.
    """
    donde, valores = _condiciones(id_usuario, mes, categoria)
    # Bandit avisa de "posible inyección SQL" porque se pega texto a la consulta (marcado abajo).
    # Es falsa alarma: `donde` solo contiene texto fijo armado por _condiciones(), y los
    # datos de la persona van aparte, en `valores`, con "%s".
    return conexion.execute(
        f"SELECT * FROM movimientos{donde} ORDER BY fecha DESC, id DESC",  # nosec B608
        valores,
    ).fetchall()


def resumir(conexion, id_usuario, mes=None, categoria=None):
    """Totales de ingresos y gastos (con los mismos filtros que la lista)."""
    donde, valores = _condiciones(id_usuario, mes, categoria)
    # Bandit avisa de "posible inyección SQL" porque se pega texto a la consulta (marcado abajo).
    # Es falsa alarma: `donde` solo contiene texto fijo armado por _condiciones(), y los
    # datos de la persona van aparte, en `valores`, con "%s".
    fila = conexion.execute(
        f"""
        SELECT
            COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto END), 0)::bigint AS ingresos,
            COALESCE(SUM(CASE WHEN tipo = 'gasto'   THEN monto END), 0)::bigint AS gastos
        FROM movimientos{donde}
        """,  # nosec B608
        valores,
    ).fetchone()
    return {**fila, "balance": fila["ingresos"] - fila["gastos"]}


def listar_categorias(conexion, id_usuario):
    """Las categorías que la cuenta ya usó, sin repetir y en orden alfabético."""
    filas = conexion.execute(
        "SELECT DISTINCT categoria FROM movimientos WHERE usuario_id = %s ORDER BY categoria",
        (id_usuario,),
    ).fetchall()
    return [fila["categoria"] for fila in filas]


def calcular_saldo(conexion, id_usuario):
    """Devuelve el saldo total de la cuenta: suma de ingresos menos suma de gastos."""
    # COALESCE(..., 0) hace que sin movimientos el resultado sea 0 y no "nada".
    fila = conexion.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto ELSE -monto END), 0)::bigint
               AS saldo
        FROM movimientos
        WHERE usuario_id = %s
        """,
        (id_usuario,),
    ).fetchone()
    return fila["saldo"]


def obtener_movimiento(conexion, id_usuario, id_movimiento):
    """Devuelve un movimiento de la cuenta, o None si no existe o es de otra cuenta."""
    return conexion.execute(
        "SELECT * FROM movimientos WHERE id = %s AND usuario_id = %s", (id_movimiento, id_usuario)
    ).fetchone()


def actualizar_movimiento(conexion, id_usuario, id_movimiento, tipo, monto, fecha, categoria,
                          descripcion):
    """Cambia los datos de un movimiento. False si no existe o es de otra cuenta."""
    _validar(tipo, monto, fecha, categoria)
    cursor = conexion.execute(
        "UPDATE movimientos"
        " SET tipo = %s, monto = %s, fecha = %s, categoria = %s, descripcion = %s"
        " WHERE id = %s AND usuario_id = %s",
        (tipo, monto, fecha, categoria.strip(), descripcion.strip(), id_movimiento, id_usuario),
    )
    conexion.commit()
    # rowcount = cuántas filas cambió: 0 significa que no había ninguna con ese id.
    return cursor.rowcount == 1


def borrar_movimiento(conexion, id_usuario, id_movimiento):
    """Elimina un movimiento. False si no existe o es de otra cuenta."""
    cursor = conexion.execute(
        "DELETE FROM movimientos WHERE id = %s AND usuario_id = %s", (id_movimiento, id_usuario)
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
    # datos de la persona van aparte, en `valores`, con "%s".
    return conexion.execute(
        f"""
        SELECT categoria, SUM(monto)::bigint AS total
        FROM movimientos{donde}
        GROUP BY categoria
        ORDER BY total DESC, categoria
        """,  # nosec B608
        valores,
    ).fetchall()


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
        "INSERT INTO presupuestos (usuario_id, categoria, monto) VALUES (%s, %s, %s)"
        " ON CONFLICT (usuario_id, categoria) DO UPDATE SET monto = excluded.monto",
        (id_usuario, categoria, monto),
    )
    conexion.commit()


def listar_presupuestos(conexion, id_usuario):
    """Los presupuestos de la cuenta, en orden alfabético de categoría."""
    return conexion.execute(
        "SELECT categoria, monto FROM presupuestos WHERE usuario_id = %s ORDER BY categoria",
        (id_usuario,),
    ).fetchall()


def borrar_presupuesto(conexion, id_usuario, categoria):
    """Quita el presupuesto de una categoría de la cuenta. False si no existía."""
    cursor = conexion.execute(
        "DELETE FROM presupuestos WHERE categoria = %s AND usuario_id = %s", (categoria, id_usuario)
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
               COALESCE(SUM(m.monto), 0)::bigint AS gastado
        FROM presupuestos p
        LEFT JOIN movimientos m
               ON m.usuario_id = p.usuario_id
              AND m.categoria = p.categoria
              AND m.tipo = 'gasto'
              AND substr(m.fecha, 1, 7) = %s
        WHERE p.usuario_id = %s
    """
    valores = [mes, id_usuario]
    if categoria is not None:
        consulta += " AND p.categoria = %s"
        valores.append(categoria)
    consulta += " GROUP BY p.id ORDER BY p.categoria"

    return conexion.execute(consulta, valores).fetchall()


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
    fila = conexion.execute(
        "INSERT INTO fijos (usuario_id, nombre, tipo, categoria, monto, desde_mes)"
        " VALUES (%s, %s, %s, %s, %s, %s) RETURNING id",
        (id_usuario, nombre.strip(), tipo, categoria.strip(), monto, desde_mes),
    ).fetchone()
    conexion.commit()
    return fila["id"]


def listar_fijos(conexion, id_usuario):
    """Los movimientos fijos de la cuenta, por nombre."""
    return conexion.execute(
        "SELECT * FROM fijos WHERE usuario_id = %s ORDER BY nombre, id", (id_usuario,)
    ).fetchall()


def obtener_fijo(conexion, id_usuario, id_fijo):
    """Un movimiento fijo de la cuenta, o None si no existe o es de otra cuenta."""
    return conexion.execute(
        "SELECT * FROM fijos WHERE id = %s AND usuario_id = %s", (id_fijo, id_usuario)
    ).fetchone()


def actualizar_fijo(conexion, id_usuario, id_fijo, nombre, tipo, categoria, monto, desde_mes):
    """Cambia un fijo (por ejemplo, un aumento de sueldo). False si no existe o es de otra cuenta."""
    _validar_fijo(nombre, tipo, categoria, monto, desde_mes)
    cursor = conexion.execute(
        "UPDATE fijos SET nombre = %s, tipo = %s, categoria = %s, monto = %s, desde_mes = %s"
        " WHERE id = %s AND usuario_id = %s",
        (nombre.strip(), tipo, categoria.strip(), monto, desde_mes, id_fijo, id_usuario),
    )
    conexion.commit()
    return cursor.rowcount == 1


def borrar_fijo(conexion, id_usuario, id_fijo):
    """Quita un fijo (los movimientos ya registrados se quedan). False si no existía."""
    cursor = conexion.execute(
        "DELETE FROM fijos WHERE id = %s AND usuario_id = %s", (id_fijo, id_usuario)
    )
    conexion.commit()
    return cursor.rowcount == 1


def meses_registrados(conexion, id_usuario, tipo, categoria):
    """Meses ("AAAA-MM") en los que hay al menos un movimiento de ese tipo y categoría.

    Así se sabe si el fijo de un mes ya se cobró o pagó.
    """
    filas = conexion.execute(
        "SELECT DISTINCT substr(fecha, 1, 7) AS mes FROM movimientos"
        " WHERE usuario_id = %s AND tipo = %s AND categoria = %s",
        (id_usuario, tipo, categoria),
    ).fetchall()
    return {fila["mes"] for fila in filas}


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
            COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto END), 0)::bigint AS ingresos,
            COALESCE(SUM(CASE WHEN tipo = 'gasto'   THEN monto END), 0)::bigint AS gastos
        FROM movimientos
        WHERE usuario_id = %s AND substr(fecha, 1, 7) BETWEEN %s AND %s
        GROUP BY mes
        ORDER BY mes
        """,
        (id_usuario, desde, hasta),
    ).fetchall()
    return {fila["mes"]: {"ingresos": fila["ingresos"], "gastos": fila["gastos"]} for fila in filas}


# ---------- Usuarios ----------

def crear_usuario(conexion, correo, clave_hash):
    """Guarda una cuenta nueva y devuelve su id.

    Si el correo ya existe, lanza psycopg.errors.UniqueViolation (lo impide el índice único).
    """
    try:
        fila = conexion.execute(
            "INSERT INTO usuarios (correo, clave_hash, creado) VALUES (%s, %s, %s) RETURNING id",
            (correo, clave_hash, date.today().isoformat()),
        ).fetchone()
    except psycopg.errors.UniqueViolation:
        # Tras un error, PostgreSQL no acepta más consultas en esa transacción hasta
        # deshacerla: se deshace aquí para que la conexión se pueda seguir usando.
        conexion.rollback()
        raise
    conexion.commit()
    return fila["id"]


def obtener_usuario(conexion, id_usuario):
    """La cuenta con ese id, o None si no existe."""
    return conexion.execute("SELECT * FROM usuarios WHERE id = %s", (id_usuario,)).fetchone()


def buscar_usuario_por_correo(conexion, correo):
    """La cuenta con ese correo (sin distinguir mayúsculas), o None."""
    return conexion.execute(
        "SELECT * FROM usuarios WHERE lower(correo) = lower(%s)", (correo,)
    ).fetchone()
