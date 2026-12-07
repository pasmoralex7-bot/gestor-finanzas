"""Las páginas de la aplicación (qué pasa al visitar cada dirección)."""

from datetime import date

from flask import current_app, g, redirect, render_template, request, url_for

from app.db import agregar_movimiento, calcular_saldo, conectar, listar_movimientos
from app.dinero import leer_monto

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


def registrar_rutas(app):
    app.teardown_appcontext(cerrar_conexion)

    @app.route("/")
    def inicio():
        return mostrar_inicio()

    @app.route("/nuevo", methods=["POST"])
    def nuevo():
        datos = request.form
        try:
            monto = leer_monto(datos.get("monto", ""))
            agregar_movimiento(
                obtener_conexion(),
                datos.get("tipo", ""),
                monto,
                datos.get("fecha", ""),
                datos.get("categoria", ""),
                datos.get("descripcion", ""),
            )
        except ValueError as error:
            # Volver a mostrar la página con el mensaje y lo que el usuario escribió.
            return mostrar_inicio(formulario=datos, error=str(error), codigo=400)

        # Redirigir tras guardar evita que al recargar la página (F5)
        # se envíe el formulario otra vez y se duplique el movimiento.
        return redirect(url_for("inicio"))
