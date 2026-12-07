"""Base de datos SQLite: guardar y leer movimientos (ingresos y gastos).

SQLite guarda todo en un solo archivo, así los datos siguen ahí al cerrar la app.
"""

import sqlite3
from datetime import date

TIPOS_VALIDOS = ("ingreso", "gasto")


def conectar(ruta):
    """Abre (o crea, si no existe) el archivo de base de datos."""
    conexion = sqlite3.connect(ruta)
    # Permite leer las columnas por nombre: fila["monto"] en vez de fila[2].
    conexion.row_factory = sqlite3.Row
    return conexion


def crear_tablas(conexion):
    """Crea la tabla de movimientos si todavía no existe (no borra nada)."""
    # STRICT hace que SQLite rechace, por ejemplo, un float en una columna INTEGER.
    # Los CHECK son una segunda barrera por si algún dato inválido se cuela.
    conexion.execute(
        """
        CREATE TABLE IF NOT EXISTS movimientos (
            id          INTEGER PRIMARY KEY,
            tipo        TEXT    NOT NULL CHECK (tipo IN ('ingreso', 'gasto')),
            monto       INTEGER NOT NULL CHECK (monto > 0),
            fecha       TEXT    NOT NULL,
            categoria   TEXT    NOT NULL,
            descripcion TEXT    NOT NULL DEFAULT ''
        ) STRICT
        """
    )
    conexion.commit()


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


def agregar_movimiento(conexion, tipo, monto, fecha, categoria, descripcion):
    """Guarda un movimiento nuevo y devuelve su id."""
    _validar(tipo, monto, fecha, categoria)
    cursor = conexion.execute(
        "INSERT INTO movimientos (tipo, monto, fecha, categoria, descripcion)"
        " VALUES (?, ?, ?, ?, ?)",
        (tipo, monto, fecha, categoria.strip(), descripcion.strip()),
    )
    conexion.commit()
    return cursor.lastrowid


def listar_movimientos(conexion):
    """Devuelve todos los movimientos, del más reciente al más antiguo."""
    filas = conexion.execute(
        "SELECT * FROM movimientos ORDER BY fecha DESC, id DESC"
    ).fetchall()
    return [dict(fila) for fila in filas]


def calcular_saldo(conexion):
    """Devuelve el saldo total: suma de ingresos menos suma de gastos."""
    # COALESCE(..., 0) hace que con la tabla vacía el resultado sea 0 y no "nada".
    fila = conexion.execute(
        """
        SELECT COALESCE(SUM(CASE WHEN tipo = 'ingreso' THEN monto ELSE -monto END), 0)
        FROM movimientos
        """
    ).fetchone()
    return fila[0]


def obtener_movimiento(conexion, id_movimiento):
    """Devuelve un movimiento por su id, o None si no existe."""
    fila = conexion.execute(
        "SELECT * FROM movimientos WHERE id = ?", (id_movimiento,)
    ).fetchone()
    return dict(fila) if fila else None


def actualizar_movimiento(conexion, id_movimiento, tipo, monto, fecha, categoria, descripcion):
    """Cambia los datos de un movimiento. Devuelve False si el id no existe."""
    _validar(tipo, monto, fecha, categoria)
    cursor = conexion.execute(
        "UPDATE movimientos"
        " SET tipo = ?, monto = ?, fecha = ?, categoria = ?, descripcion = ?"
        " WHERE id = ?",
        (tipo, monto, fecha, categoria.strip(), descripcion.strip(), id_movimiento),
    )
    conexion.commit()
    # rowcount = cuántas filas cambió: 0 significa que no había ninguna con ese id.
    return cursor.rowcount == 1


def borrar_movimiento(conexion, id_movimiento):
    """Elimina un movimiento. Devuelve False si el id no existe."""
    cursor = conexion.execute("DELETE FROM movimientos WHERE id = ?", (id_movimiento,))
    conexion.commit()
    return cursor.rowcount == 1
