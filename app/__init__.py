"""Punto de arranque de la aplicación web."""

from pathlib import Path

from flask import Flask

from app.db import conectar, crear_tablas
from app.dinero import formatear_monto
from app.rutas import registrar_rutas

# Archivo de datos real: carpeta datos/ en la raíz del proyecto (ignorada por git).
BASE_DE_DATOS_REAL = Path(__file__).resolve().parent.parent / "datos" / "finanzas.sqlite"


def create_app(config=None):
    """Crea y devuelve la aplicación Flask.

    `config` permite a los tests cambiar opciones, por ejemplo usar una
    base de datos temporal en vez de la real.
    """
    app = Flask(__name__)
    app.config["BASE_DE_DATOS"] = BASE_DE_DATOS_REAL
    if config:
        app.config.update(config)

    # Crear la carpeta y la tabla si todavía no existen.
    ruta = Path(app.config["BASE_DE_DATOS"])
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = conectar(ruta)
    crear_tablas(conexion)
    conexion.close()

    # En el HTML se podrá escribir {{ 150000 | guaranies }} → "₲ 150.000".
    app.add_template_filter(formatear_monto, "guaranies")

    registrar_rutas(app)
    return app
