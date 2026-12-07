"""Las páginas de la aplicación (qué pasa al visitar cada dirección)."""

from datetime import date

from flask import abort, current_app, g, redirect, render_template, request, url_for

from app.db import (
    actualizar_movimiento,
    agregar_movimiento,
    borrar_movimiento,
    calcular_saldo,
    conectar,
    listar_movimientos,
    obtener_movimiento,
)
from app.dinero import leer_monto, separar_miles

# Sugerencias para el campo "categoría" (se puede escribir cualquier otra).
CATEGORIAS_SUGERIDAS = [
    "Sueldo", "Comida", "Supermercado", "Transporte", "Vivienda",
    "Servicios", "Salud", "Educación", "Ocio", "Otros",
]


def obtener_conexion():
    """Abre la base de datos una vez por visita y la reutiliza durante esa visita."""
    if "conexion" not in g:
        g.conexion = conectar(current_app.config["BASE_DE_DATOS"])
    return g.conexion


def cerrar_conexion(error=None):
    """Flask llama a esta función al terminar cada visita."""
    conexion = g.pop("conexion", None)
    if conexion is not None:
        conexion.close()


def leer_formulario(datos):
    """Saca del formulario los datos de un movimiento.

    Devuelve (tipo, monto, fecha, categoria, descripcion).
    Lanza ValueError si el monto no es válido; el resto lo valida db.py.
    """
    return (
        datos.get("tipo", ""),
        leer_monto(datos.get("monto", "")),
        datos.get("fecha", ""),
        datos.get("categoria", ""),
        datos.get("descripcion", ""),
    )


def mostrar_inicio(formulario=None, error=None, codigo=200):
    """Dibuja la página principal: saldo, formulario y lista de movimientos."""
    conexion = obtener_conexion()
    if formulario is None:
        # Valores iniciales del formulario: un gasto con fecha de hoy.
        formulario = {"tipo": "gasto", "fecha": date.today().isoformat()}
    html = render_template(
        "inicio.html",
        movimientos=listar_movimientos(conexion),
        saldo=calcular_saldo(conexion),
        formulario=formulario,
        error=error,
        categorias=CATEGORIAS_SUGERIDAS,
    )
    return html, codigo


def mostrar_edicion(id_movimiento, formulario, error=None, codigo=200):
    """Dibuja la página para editar un movimiento."""
    html = render_template(
        "editar.html",
        id_movimiento=id_movimiento,
        formulario=formulario,
        error=error,
        categorias=CATEGORIAS_SUGERIDAS,
    )
    return html, codigo


def registrar_rutas(app):
    app.teardown_appcontext(cerrar_conexion)

    @app.route("/")
    def inicio():
        return mostrar_inicio()

    @app.route("/nuevo", methods=["POST"])
    def nuevo():
        try:
            agregar_movimiento(obtener_conexion(), *leer_formulario(request.form))
        except ValueError as error:
            # Volver a mostrar la página con el mensaje y lo que el usuario escribió.
            return mostrar_inicio(formulario=request.form, error=str(error), codigo=400)

        # Redirigir tras guardar evita que al recargar la página (F5)
        # se envíe el formulario otra vez y se duplique el movimiento.
        return redirect(url_for("inicio"))

    @app.route("/editar/<int:id_movimiento>", methods=["GET", "POST"])
    def editar(id_movimiento):
        conexion = obtener_conexion()
        movimiento = obtener_movimiento(conexion, id_movimiento)
        if movimiento is None:
            abort(404)  # 404 = "no encontrado"

        if request.method == "GET":
            # Rellenar el formulario con los datos actuales.
            formulario = dict(movimiento, monto=separar_miles(movimiento["monto"]))
            return mostrar_edicion(id_movimiento, formulario)

        try:
            actualizar_movimiento(conexion, id_movimiento, *leer_formulario(request.form))
        except ValueError as error:
            return mostrar_edicion(id_movimiento, request.form, str(error), codigo=400)
        return redirect(url_for("inicio"))

    # Solo POST: borrar únicamente con el botón, nunca al visitar un enlace.
    @app.route("/borrar/<int:id_movimiento>", methods=["POST"])
    def borrar(id_movimiento):
        if not borrar_movimiento(obtener_conexion(), id_movimiento):
            abort(404)
        return redirect(url_for("inicio"))
