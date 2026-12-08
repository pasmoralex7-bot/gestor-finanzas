"""Punto de arranque de la aplicación web."""

from pathlib import Path

from flask import Flask

from app.cuentas import registrar_cuentas
from app.db import conectar, crear_tablas
from app.dinero import formatear_monto
from app.errores import registrar_errores
from app.rutas import registrar_rutas
from app.seguridad import agregar_cabeceras, clave_secreta, csrf

RAIZ = Path(__file__).resolve().parent.parent

# Archivo de datos real: carpeta datos/ en la raíz del proyecto (ignorada por git).
BASE_DE_DATOS_REAL = RAIZ / "datos" / "finanzas.sqlite"

# Archivo con la clave secreta (ignorado por git). Se crea solo si no existe.
ARCHIVO_ENV = RAIZ / ".env"


def create_app(config=None):
    """Crea y devuelve la aplicación Flask.

    `config` permite a los tests cambiar opciones, por ejemplo usar una
    base de datos temporal en vez de la real.
    """
    app = Flask(__name__)
    app.config["BASE_DE_DATOS"] = BASE_DE_DATOS_REAL
    # Ajustes de seguridad (valen en producción y al programar):
    # - Nada de lo que se envía en un formulario puede pasar de 1 MB.
    # - La cookie de la app no viaja en formularios enviados desde otras webs (Lax).
    #   (Que el JavaScript no pueda leerla, SESSION_COOKIE_HTTPONLY, ya viene activado.)
    app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    if config:
        app.config.update(config)
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = clave_secreta(ARCHIVO_ENV)
    csrf.init_app(app)
    app.after_request(agregar_cabeceras)

    # Crear la carpeta y la tabla si todavía no existen.
    ruta = Path(app.config["BASE_DE_DATOS"])
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion = conectar(ruta)
    crear_tablas(conexion)
    conexion.close()

    # En el HTML se podrá escribir {{ 150000 | guaranies }} → "₲ 150.000".
    app.add_template_filter(formatear_monto, "guaranies")

    registrar_rutas(app)
    registrar_cuentas(app)
    registrar_errores(app)
    return app
