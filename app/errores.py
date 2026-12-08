"""Páginas de error propias: en español, con el diseño de la app y sin detalles internos.

Las páginas que trae Flask están en inglés y, en algunos casos, muestran el motivo
técnico del error. Aquí cada código tiene un título y una explicación sencilla; el
detalle real solo queda en el registro del servidor (la ventana negra), nunca en la página.
"""

from flask import render_template
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

# Código → (título, explicación para la persona que usa la app).
MENSAJES = {
    400: ("Solicitud no válida", "Los datos enviados no se pudieron entender."),
    404: ("Página no encontrada", "La dirección no existe o lo que buscabas ya fue borrado."),
    405: ("Esta acción no se puede hacer así", "Usa los botones de la página en lugar de escribir la dirección."),
    413: ("Envío demasiado grande", "Lo que se envió supera el límite permitido."),
    500: ("Algo salió mal", "Ocurrió un error inesperado. Tus datos no se tocaron; prueba de nuevo en un momento."),
}

# El formulario sin el código de seguridad (CSRF) suele ser una página abierta hace mucho.
MENSAJE_CSRF = ("El formulario caducó", "Vuelve a la página, recárgala e intenta de nuevo.")


def pagina_de_error(error):
    """Muestra la página de error que corresponde al código (404, 500...)."""
    codigo = getattr(error, "code", None) or 500
    if isinstance(error, CSRFError):
        titulo, explicacion = MENSAJE_CSRF
    else:
        titulo, explicacion = MENSAJES.get(codigo, MENSAJES[500])
    html = render_template("error.html", codigo=codigo, titulo=titulo, explicacion=explicacion)
    return html, codigo


def registrar_errores(app):
    # HTTPException cubre todos los códigos (400, 404, 405, 413...); 500 cubre además
    # cualquier fallo inesperado del código (Flask lo convierte en un error 500).
    app.register_error_handler(HTTPException, pagina_de_error)
    app.register_error_handler(500, pagina_de_error)
