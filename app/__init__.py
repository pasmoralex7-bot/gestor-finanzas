"""Punto de arranque de la aplicación web."""

from flask import Flask


def create_app():
    """Crea y devuelve la aplicación Flask.

    Usamos una función (en vez de crear la app directamente) porque así
    los tests pueden crear su propia copia de la app por separado.
    """
    app = Flask(__name__)

    @app.route("/")
    def inicio():
        return "<h1>Gestor de finanzas</h1><p>¡La aplicación funciona!</p>"

    return app
