"""Copia única de los datos de la época SQLite (datos/finanzas.sqlite) a PostgreSQL (Supabase).

Uso (una sola vez):  uv run python -m app.migrar_sqlite [ruta del archivo .sqlite]

- El archivo SQLite solo se lee (se abre en modo "solo lectura"): queda como respaldo.
- Todo se copia en una sola transacción: si algo falla o al final los totales no
  coinciden, se deshace y en Supabase no queda nada a medias.
- Se niega a copiar si el destino ya tiene cuentas (así no se duplica nada).
- Nunca muestra montos: solo cuántas filas se copiaron.
"""

import sqlite3
import sys
from pathlib import Path

from app.db import conectar, crear_tablas


class MigracionImposible(Exception):
    """La copia no se puede hacer (el mensaje explica por qué)."""


TABLAS_CON_DUENO = ("movimientos", "presupuestos", "fijos")

# Por tabla: (columnas a copiar, sin id ni usuario_id). Los id los pone PostgreSQL.
COLUMNAS = {
    "movimientos": ("tipo", "monto", "fecha", "categoria", "descripcion"),
    "presupuestos": ("categoria", "monto"),
    "fijos": ("nombre", "tipo", "categoria", "monto", "desde_mes"),
}

# Consultas fijas (sin datos de nadie) para leer el SQLite y comprobar el resultado.
_LEER = {
    "movimientos": "SELECT usuario_id, tipo, monto, fecha, categoria, descripcion FROM movimientos",
    "presupuestos": "SELECT usuario_id, categoria, monto FROM presupuestos",
    "fijos": "SELECT usuario_id, nombre, tipo, categoria, monto, desde_mes FROM fijos",
}
_ESCRIBIR = {
    "movimientos": "INSERT INTO movimientos (usuario_id, tipo, monto, fecha, categoria, descripcion)"
                   " VALUES (%s, %s, %s, %s, %s, %s)",
    "presupuestos": "INSERT INTO presupuestos (usuario_id, categoria, monto) VALUES (%s, %s, %s)",
    "fijos": "INSERT INTO fijos (usuario_id, nombre, tipo, categoria, monto, desde_mes)"
             " VALUES (%s, %s, %s, %s, %s, %s)",
}
# Para comprobar: cantidad de filas y suma de montos de cada cuenta (por correo).
# Bandit avisa de "posible inyección SQL" por el nombre de tabla pegado al texto (marcado
# abajo). Es falsa alarma: `tabla` sale de TABLAS_CON_DUENO, una lista fija de este archivo.
_TOTALES = {
    tabla: f"SELECT u.correo AS correo, COUNT(*) AS filas, SUM(t.monto) AS suma"  # nosec B608
           f" FROM {tabla} t JOIN usuarios u ON u.id = t.usuario_id GROUP BY u.correo"
    for tabla in TABLAS_CON_DUENO
}


def _abrir_solo_lectura(ruta):
    ruta = Path(ruta)
    if not ruta.is_file():
        raise MigracionImposible(f"No existe el archivo {ruta}.")
    con = sqlite3.connect(ruta.resolve().as_uri() + "?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def _totales(con, tabla):
    """{correo: (filas, suma de montos)} de una tabla, en SQLite o en PostgreSQL."""
    filas = con.execute(_TOTALES[tabla]).fetchall()
    return {fila["correo"].lower(): (fila["filas"], int(fila["suma"])) for fila in filas}


def pasar_a_postgres(ruta_sqlite, destino):
    """Copia cuentas y datos del archivo SQLite a la conexión PostgreSQL `destino`.

    Devuelve cuántas filas de cada tabla se copiaron.
    """
    origen = _abrir_solo_lectura(ruta_sqlite)
    try:
        crear_tablas(destino)
        if destino.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"]:
            raise MigracionImposible("El destino ya tiene cuentas: la copia ya se hizo antes.")
        for tabla in TABLAS_CON_DUENO:
            sin_dueno = origen.execute(
                f"SELECT COUNT(*) FROM {tabla} WHERE usuario_id IS NULL").fetchone()[0]  # nosec B608
            if sin_dueno:
                raise MigracionImposible(f"Hay {sin_dueno} fila(s) sin dueño en {tabla}: "
                                         "crear antes una cuenta en la app con SQLite.")
        try:
            resumen = _copiar(origen, destino)
            for tabla in TABLAS_CON_DUENO:
                if _totales(origen, tabla) != _totales(destino, tabla):
                    raise MigracionImposible(f"Los totales de {tabla} no coinciden: no se copió nada.")
        except Exception:
            destino.rollback()
            raise
        destino.commit()
        return resumen
    finally:
        origen.close()


def _copiar(origen, destino):
    """Copia todas las filas (dentro de la transacción abierta en `destino`)."""
    nuevo_id = {}   # id de la cuenta en SQLite → id en PostgreSQL
    usuarios = origen.execute("SELECT id, correo, clave_hash, creado FROM usuarios").fetchall()
    for usuario in usuarios:
        fila = destino.execute(
            "INSERT INTO usuarios (correo, clave_hash, creado) VALUES (%s, %s, %s) RETURNING id",
            (usuario["correo"], usuario["clave_hash"], usuario["creado"]),
        ).fetchone()
        nuevo_id[usuario["id"]] = fila["id"]

    resumen = {"usuarios": len(usuarios)}
    for tabla in TABLAS_CON_DUENO:
        filas = origen.execute(_LEER[tabla]).fetchall()
        for fila in filas:
            valores = [nuevo_id[fila["usuario_id"]]] + [fila[columna] for columna in COLUMNAS[tabla]]
            destino.execute(_ESCRIBIR[tabla], valores)
        resumen[tabla] = len(filas)
    return resumen


def main(argumentos=None):
    """Copia datos/finanzas.sqlite (o el archivo indicado) a la base de DATABASE_URL."""
    from app import RAIZ, direccion_de_la_base

    argumentos = sys.argv[1:] if argumentos is None else argumentos
    origen = Path(argumentos[0]) if argumentos else RAIZ / "datos" / "finanzas.sqlite"
    direccion = direccion_de_la_base()
    if not direccion:
        raise MigracionImposible("Falta DATABASE_URL en .env.")
    with conectar(direccion) as destino:
        resumen = pasar_a_postgres(origen, destino)
    print("Copia terminada y verificada (filas y totales coinciden):")
    for tabla, cantidad in resumen.items():
        print(f"  {tabla}: {cantidad}")
    return resumen


if __name__ == "__main__":  # pragma: no cover (se prueba main() directamente)
    main()
