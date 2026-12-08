"""Ayudas compartidas por los tests: crear una cuenta de prueba y entrar con ella."""

import re

# Datos inventados, solo para los tests.
CORREO_DE_PRUEBA = "persona@ejemplo.com"
CLAVE_DE_PRUEBA = "clave-de-prueba-123"
# En una base nueva, la primera cuenta creada (la de cliente_con_sesion) tiene el id 1.
ID_CUENTA_DE_PRUEBA = 1


def codigo_csrf(html):
    """El código de seguridad oculto que la página puso en sus formularios."""
    encontrado = re.search(r'name="csrf_token" value="([^"]+)"', html)
    return encontrado.group(1) if encontrado else ""


def registrarse(cliente, correo=CORREO_DE_PRUEBA, clave=CLAVE_DE_PRUEBA, repetir=None, **extra):
    """Llena y envía el formulario "Crear cuenta" (sirve con o sin protección CSRF)."""
    html = cliente.get("/registrarse").get_data(as_text=True)
    datos = {"correo": correo, "clave": clave, "repetir": clave if repetir is None else repetir,
             "csrf_token": codigo_csrf(html), **extra}
    return cliente.post("/registrarse", data=datos, follow_redirects=True)


def entrar(cliente, correo=CORREO_DE_PRUEBA, clave=CLAVE_DE_PRUEBA, **extra):
    """Llena y envía el formulario "Entrar"."""
    html = cliente.get("/entrar").get_data(as_text=True)
    datos = {"correo": correo, "clave": clave, "csrf_token": codigo_csrf(html), **extra}
    return cliente.post("/entrar", data=datos, follow_redirects=True)


def cliente_con_sesion(app, correo=CORREO_DE_PRUEBA):
    """Un navegador simulado que ya creó su cuenta y entró con ella."""
    cliente = app.test_client()
    respuesta = registrarse(cliente, correo=correo)
    if respuesta.status_code == 400:      # la cuenta ya existía en esa base de datos
        entrar(cliente, correo=correo)
    return cliente
