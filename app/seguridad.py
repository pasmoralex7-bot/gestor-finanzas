"""Seguridad de la app: la clave secreta y la protección de formularios (CSRF).

La clave secreta (SECRET_KEY) la usa Flask para firmar datos, por ejemplo el código
CSRF de cada formulario. Vive en el archivo .env (que nunca se sube a git).
"""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask import request
from flask_wtf.csrf import CSRFProtect
from werkzeug.middleware.proxy_fix import ProxyFix

# Protección CSRF: cada formulario POST debe traer su código de seguridad oculto
# (csrf_token). Así otra página web no puede enviar formularios a esta app.
csrf = CSRFProtect()


def clave_secreta(archivo_env):
    """Devuelve la clave secreta de la app, creándola la primera vez.

    1. Si ya está en el entorno (por ejemplo, la puso el servidor), se usa esa.
    2. Si está en el archivo .env, se usa esa.
    3. Si no está en ningún lado, se genera una al azar y se agrega al .env,
       para que sea la misma la próxima vez que arranque la app.
    """
    load_dotenv(archivo_env)  # no pisa variables que ya estén en el entorno
    clave = os.environ.get("SECRET_KEY")
    if clave:
        return clave

    clave = secrets.token_hex(32)  # 32 bytes al azar → 64 caracteres
    archivo = Path(archivo_env)
    anterior = archivo.read_text(encoding="utf-8") if archivo.exists() else ""
    salto = "\n" if anterior and not anterior.endswith("\n") else ""
    with archivo.open("a", encoding="utf-8") as f:
        f.write(f"{salto}# Clave secreta de Flask, generada automáticamente."
                f" No compartirla ni subirla a git.\nSECRET_KEY={clave}\n")
    os.environ["SECRET_KEY"] = clave
    return clave


# Política de contenido (CSP): de dónde puede cargar cosas la página.
# - Todo solo de la propia app ('self'): scripts, estilos, imágenes.
# - Ningún JavaScript escrito dentro del HTML (por eso los comportamientos van en .js).
# - Atributos style="..." sí (style-src-attr): solo cambian el aspecto, no ejecutan nada
#   (los usan el ancho de las barras y el orden de las animaciones).
# - Ninguna web puede mostrar la app dentro de un marco (frame-ancestors 'none') y los
#   formularios solo se envían a la propia app (form-action 'self').
POLITICA_DE_CONTENIDO = "; ".join([
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self'",
    "style-src-attr 'unsafe-inline'",
    "img-src 'self' data:",
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
])

CABECERAS_DE_SEGURIDAD = {
    "Content-Security-Policy": POLITICA_DE_CONTENIDO,
    # El navegador no "adivina" el tipo de un archivo (un .txt no se ejecuta como script).
    "X-Content-Type-Options": "nosniff",
    # Lo mismo que frame-ancestors, para navegadores antiguos.
    "X-Frame-Options": "DENY",
    # Al salir hacia otra web, no se le dice desde qué página de la app venías.
    "Referrer-Policy": "same-origin",
    # La app no usa cámara, micrófono ni ubicación: quedan bloqueados.
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}


# HSTS: "durante 2 años, entra a este sitio solo por HTTPS". Solo se envía en visitas
# por HTTPS (en la computadora, por http://127.0.0.1, no tiene sentido).
HSTS = "max-age=63072000; includeSubDomains"


def agregar_cabeceras(respuesta):
    """Se ejecuta después de cada respuesta (after_request) y le agrega las cabeceras."""
    for nombre, valor in CABECERAS_DE_SEGURIDAD.items():
        respuesta.headers.setdefault(nombre, valor)
    if request.is_secure:
        respuesta.headers.setdefault("Strict-Transport-Security", HSTS)
    return respuesta


FALTA_EN_EL_SERVIDOR = (
    "Falta {nombre} en las variables del servidor (en Vercel: Settings → Environment "
    "Variables). Sin eso la app no arranca, por seguridad."
)


def preparar_produccion(app):
    """Ajustes para el servidor de internet (Vercel), que atiende por HTTPS.

    - La clave secreta y el código de invitación vienen de las variables del servidor.
      Si faltan, la app no arranca: nunca se inventa una clave (cada arranque tendría
      otra y se cerrarían todas las sesiones) ni queda el registro abierto a cualquiera.
    - Las cookies solo viajan por HTTPS (Secure).
    - ProxyFix: Vercel recibe la visita por HTTPS y se la pasa a la app; con esto la app
      sabe que fue por HTTPS (lo necesitan HSTS y la protección CSRF).
    """
    for nombre in ("SECRET_KEY", "CODIGO_INVITACION"):
        if not app.config.get(nombre):
            app.config[nombre] = os.environ.get(nombre)
        if not app.config[nombre]:
            raise RuntimeError(FALTA_EN_EL_SERVIDOR.format(nombre=nombre))
    app.config["SESSION_COOKIE_SECURE"] = True
    app.config["REMEMBER_COOKIE_SECURE"] = True
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
