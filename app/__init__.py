"""Punto de arranque de la aplicación web."""

import os
from pathlib import Path

from dotenv import dotenv_values
from flask import Flask

from app.cuentas import registrar_cuentas
from app.db import conectar, crear_pool, crear_tablas
from app.dinero import formatear_monto
from app.errores import registrar_errores
from app.rutas import registrar_rutas
from app.seguridad import agregar_cabeceras, clave_secreta, csrf

RAIZ = Path(__file__).resolve().parent.parent

# Archivo con la clave secreta y la dirección de la base de datos (ignorado por git).
ARCHIVO_ENV = RAIZ / ".env"

FALTA_LA_BASE = (
    "Falta DATABASE_URL: la dirección de la base de datos de Supabase. Agregarla al archivo "
    ".env (ver la sección Instalación del README)."
)


def direccion_de_la_base():
    """La dirección de la base de datos real: del entorno o, si no, del archivo .env."""
    return os.environ.get("DATABASE_URL") or dotenv_values(ARCHIVO_ENV).get("DATABASE_URL")


def create_app(config=None):
    """Crea y devuelve la aplicación Flask.

    `config` permite a los tests cambiar opciones, por ejemplo usar la base de
    datos de pruebas en vez de la real (opción BASE_DE_DATOS).
    """
    app = Flask(__name__)
    # Ajustes de seguridad (valen en producción y al programar):
    # - Nada de lo que se envía en un formulario puede pasar de 1 MB.
    # - La cookie de la app no viaja en formularios enviados desde otras webs (Lax).
    #   (Que el JavaScript no pueda leerla, SESSION_COOKIE_HTTPONLY, ya viene activado.)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if config:
        app.config.update(config)
    if not app.config.get("BASE_DE_DATOS"):
        app.config["BASE_DE_DATOS"] = direccion_de_la_base()
    if not app.config["BASE_DE_DATOS"]:
        raise RuntimeError(FALTA_LA_BASE)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = clave_secreta(ARCHIVO_ENV)
    csrf.init_app(app)
    app.after_request(agregar_cabeceras)

    # Crear las tablas si todavía no existen.
    with conectar(app.config["BASE_DE_DATOS"]) as conexion:
        crear_tablas(conexion)
    # Pool de conexiones (ver crear_pool). En los tests no: cada test crea su propia app
    # y cientos de pools abiertos agotarían las conexiones de PostgreSQL.
    if app.config.get("USAR_POOL", not app.testing):
        app.extensions["pool"] = crear_pool(app.config["BASE_DE_DATOS"])

    # En el HTML se podrá escribir {{ 150000 | guaranies }} → "₲ 150.000".
    app.add_template_filter(formatear_monto, "guaranies")

    registrar_rutas(app)
    registrar_cuentas(app)
    registrar_errores(app)
    return app
