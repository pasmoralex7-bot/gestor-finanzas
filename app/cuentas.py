"""Cuentas de usuario: crear una, entrar y salir.

- Flask-Login recuerda quién entró (guarda su id en la cookie firmada de la sesión).
- Las contraseñas se guardan cifradas con `generate_password_hash` (scrypt, viene con
  Flask): ni quien tenga el archivo de la base de datos puede leerlas.
- Sin sesión iniciada solo se ven "Entrar", "Crear cuenta" y los archivos de diseño.
  Se comprueba antes de CADA visita (`exigir_sesion`), así una página nueva queda
  protegida aunque alguien se olvide de marcarla.
- Con CODIGO_INVITACION configurado (en el servidor de la beta), crear una cuenta pide
  ese código: solo se registra quien lo recibió.
"""

import hmac
import re
from datetime import timedelta

import psycopg
from flask import current_app, redirect, render_template, request, session, url_for
from flask_login import LoginManager, UserMixin, current_user, login_user, logout_user
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import buscar_usuario_por_correo, crear_usuario, obtener_usuario
from app.rutas import obtener_conexion

LARGO_MINIMO_CLAVE = 8
LARGO_MAXIMO_CLAVE = 128

# Algo@algo.algo, sin espacios. No comprueba que el correo exista: solo evita errores de tipeo.
_FORMATO_CORREO = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")

# Páginas que se ven sin haber entrado ("static" = estilos, scripts e icono).
PAGINAS_PUBLICAS = {"entrar", "registrarse", "static"}

login_manager = LoginManager()


class Usuario(UserMixin):
    """La persona que entró. UserMixin aporta lo que Flask-Login necesita (is_authenticated...)."""

    def __init__(self, fila):
        self.id = fila["id"]
        self.correo = fila["correo"]


@login_manager.user_loader
def cargar_usuario(id_usuario):
    """En cada visita, Flask-Login pasa el id guardado en la sesión y pide la cuenta."""
    fila = obtener_usuario(obtener_conexion(), int(id_usuario))
    return Usuario(fila) if fila else None


def exigir_sesion():
    """Antes de cada visita: sin sesión iniciada, todo lleva a "Entrar"."""
    if request.endpoint in PAGINAS_PUBLICAS or current_user.is_authenticated:
        return None
    return redirect(url_for("entrar"))


def iniciar_sesion(fila, recordar=False):
    # Se vacía la sesión anterior antes de entrar, para empezar con una cookie limpia.
    session.clear()
    login_user(Usuario(fila), remember=recordar)


def validar_registro(correo, clave, repetir):
    """Devuelve el mensaje de error, o None si los datos están bien."""
    if len(correo) > 254 or not _FORMATO_CORREO.fullmatch(correo):
        return "Escribe un correo válido (por ejemplo nombre@ejemplo.com)."
    if len(clave) < LARGO_MINIMO_CLAVE:
        return f"La contraseña debe tener al menos {LARGO_MINIMO_CLAVE} caracteres."
    if len(clave) > LARGO_MAXIMO_CLAVE:
        return f"La contraseña puede tener como máximo {LARGO_MAXIMO_CLAVE} caracteres."
    if clave != repetir:
        return "Las contraseñas no coinciden."
    return None


def invitacion_correcta(escrito):
    """Sin código configurado, cualquiera puede registrarse; con código, hay que escribirlo.

    compare_digest compara sin dar pistas por el tiempo que tarda (así no se puede
    adivinar el código letra por letra).
    """
    codigo = current_app.config.get("CODIGO_INVITACION")
    return not codigo or hmac.compare_digest(escrito.strip().encode(), codigo.encode())


def pagina_registro(correo, error):
    pide_invitacion = bool(current_app.config.get("CODIGO_INVITACION"))
    return render_template("registrarse.html", correo=correo, error=error,
                           pide_invitacion=pide_invitacion)


def registrar_cuentas(app):
    login_manager.init_app(app)
    # "Mantener la sesión iniciada": cookie de 30 días que JavaScript no puede leer
    # y que no viaja en formularios enviados desde otras webs.
    app.config.setdefault("REMEMBER_COOKIE_DURATION", timedelta(days=30))
    app.config.setdefault("REMEMBER_COOKIE_SAMESITE", "Lax")
    app.before_request(exigir_sesion)

    @app.route("/registrarse", methods=["GET", "POST"])
    def registrarse():
        if current_user.is_authenticated:
            return redirect(url_for("inicio"))
        if request.method == "GET":
            return pagina_registro("", None)

        correo = request.form.get("correo", "").strip().lower()
        clave = request.form.get("clave", "")
        error = validar_registro(correo, clave, request.form.get("repetir", ""))
        if error is None and not invitacion_correcta(request.form.get("invitacion", "")):
            error = "El código de invitación no es correcto."
        if error is None:
            conexion = obtener_conexion()
            try:
                id_usuario = crear_usuario(conexion, correo, generate_password_hash(clave))
            except psycopg.errors.UniqueViolation:
                error = "Ya existe una cuenta con ese correo."
            else:
                iniciar_sesion(obtener_usuario(conexion, id_usuario))
                return redirect(url_for("inicio"))
        # La contraseña nunca se vuelve a poner en la página; el correo sí, para no reescribirlo.
        return pagina_registro(correo, error), 400

    @app.route("/entrar", methods=["GET", "POST"])
    def entrar():
        if current_user.is_authenticated:
            return redirect(url_for("inicio"))
        if request.method == "GET":
            return render_template("entrar.html", correo="", error=None)

        correo = request.form.get("correo", "").strip().lower()
        fila = buscar_usuario_por_correo(obtener_conexion(), correo)
        if fila and check_password_hash(fila["clave_hash"], request.form.get("clave", "")):
            iniciar_sesion(fila, recordar=bool(request.form.get("recordar")))
            return redirect(url_for("inicio"))
        # Mismo mensaje si el correo no existe o si la contraseña está mal.
        error = "Correo o contraseña incorrectos."
        return render_template("entrar.html", correo=correo, error=error), 400

    @app.route("/salir", methods=["POST"])
    def salir():
        logout_user()
        session.clear()
        return redirect(url_for("entrar"))
