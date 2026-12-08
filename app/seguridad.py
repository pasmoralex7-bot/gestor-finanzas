"""Seguridad de la app: la clave secreta y la protección de formularios (CSRF).

La clave secreta (SECRET_KEY) la usa Flask para firmar datos, por ejemplo el código
CSRF de cada formulario. Vive en el archivo .env (que nunca se sube a git).
"""

import os
import secrets
from pathlib import Path

from dotenv import load_dotenv
from flask_wtf.csrf import CSRFProtect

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
