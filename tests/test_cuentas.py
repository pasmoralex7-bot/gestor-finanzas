"""Cuentas: crear una, entrar, salir, y que nada se vea sin haber entrado."""

import re
from contextlib import closing

import pytest

from app import create_app
from app.db import buscar_usuario_por_correo, conectar
from tests.ayudas import (
    CLAVE_DE_PRUEBA,
    CORREO_DE_PRUEBA,
    cliente_con_sesion,
    entrar,
    registrarse,
)

CONFIG = {"TESTING": True, "SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False}


@pytest.fixture
def app(base_de_datos):
    return create_app({**CONFIG, "BASE_DE_DATOS": base_de_datos})


@pytest.fixture
def cliente(app):
    """Un navegador simulado SIN sesión iniciada."""
    return app.test_client()


def va_a_entrar(respuesta):
    """La respuesta manda a la página "Entrar" (302 = redirección)."""
    return respuesta.status_code == 302 and respuesta.headers["Location"].endswith("/entrar")


# ---------- Sin sesión no se ve nada ----------

@pytest.mark.parametrize("direccion", [
    "/", "/fijos", "/evolucion", "/presupuestos", "/exportar.csv", "/editar/1", "/no-existe",
])
def test_sin_sesion_toda_pagina_manda_a_entrar(cliente, direccion):
    assert va_a_entrar(cliente.get(direccion))


def test_sin_sesion_no_se_puede_guardar_nada(cliente, app):
    respuesta = cliente.post("/nuevo", data={
        "tipo": "gasto", "monto": "45.000", "fecha": "2026-12-07", "categoria": "Comida",
    })

    assert va_a_entrar(respuesta)
    with closing(conectar(app.config["BASE_DE_DATOS"])) as conexion:
        assert conexion.execute("SELECT COUNT(*) AS total FROM movimientos").fetchone()["total"] == 0


def test_sin_sesion_se_ven_entrar_registrarse_y_los_estilos(cliente):
    assert cliente.get("/entrar").status_code == 200
    assert cliente.get("/registrarse").status_code == 200
    assert cliente.get("/static/estilos.css").status_code == 200


def test_sin_sesion_el_menu_no_aparece(cliente):
    html = cliente.get("/entrar").get_data(as_text=True)

    assert "Presupuestos" not in html
    assert "Salir" not in html


# ---------- Crear cuenta ----------

def test_crear_cuenta_entra_directo_al_inicio(cliente):
    respuesta = registrarse(cliente)

    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "Todavía no hay movimientos" in html
    assert CORREO_DE_PRUEBA in html          # el menú muestra con qué cuenta se entró
    assert "Salir" in html


def test_la_contrasena_se_guarda_cifrada(cliente, app):
    registrarse(cliente)

    with closing(conectar(app.config["BASE_DE_DATOS"])) as conexion:
        usuario = buscar_usuario_por_correo(conexion, CORREO_DE_PRUEBA)
    assert CLAVE_DE_PRUEBA not in usuario["clave_hash"]
    assert usuario["clave_hash"].startswith("scrypt:")


def test_el_correo_se_guarda_sin_espacios_y_en_minusculas(cliente, app):
    registrarse(cliente, correo="  Persona@Ejemplo.COM ")

    with closing(conectar(app.config["BASE_DE_DATOS"])) as conexion:
        assert buscar_usuario_por_correo(conexion, "persona@ejemplo.com") is not None


@pytest.mark.parametrize("cambios, mensaje", [
    ({"correo": "sin-arroba"}, "Escribe un correo válido"),
    ({"correo": "dos palabras@ejemplo.com"}, "Escribe un correo válido"),
    ({"clave": "corta", "repetir": "corta"}, "al menos 8 caracteres"),
    ({"clave": "x" * 129, "repetir": "x" * 129}, "como máximo 128 caracteres"),
    ({"repetir": "otra-clave-distinta"}, "Las contraseñas no coinciden"),
])
def test_crear_cuenta_con_datos_invalidos_muestra_el_error(cliente, cambios, mensaje):
    respuesta = registrarse(cliente, **cambios)

    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 400
    assert mensaje in html
    assert va_a_entrar(cliente.get("/"))      # no quedó ninguna sesión iniciada


def test_no_se_puede_repetir_un_correo(app):
    cliente_con_sesion(app)
    otro = app.test_client()

    respuesta = registrarse(otro, correo=CORREO_DE_PRUEBA.upper())

    assert respuesta.status_code == 400
    assert "Ya existe una cuenta con ese correo" in respuesta.get_data(as_text=True)


def test_un_error_conserva_el_correo_pero_nunca_la_contrasena(cliente):
    html = registrarse(cliente, repetir="otra-clave-distinta").get_data(as_text=True)

    assert CORREO_DE_PRUEBA in html
    assert CLAVE_DE_PRUEBA not in html


# ---------- Entrar y salir ----------

def test_entrar_con_la_contrasena_correcta(app):
    cliente_con_sesion(app).post("/salir")
    cliente = app.test_client()

    respuesta = entrar(cliente)

    assert respuesta.status_code == 200
    assert "Todavía no hay movimientos" in respuesta.get_data(as_text=True)


@pytest.mark.parametrize("correo, clave", [
    (CORREO_DE_PRUEBA, "contrasena-equivocada"),
    ("nadie@ejemplo.com", CLAVE_DE_PRUEBA),
])
def test_entrar_con_datos_equivocados_da_el_mismo_mensaje(app, correo, clave):
    # El mismo mensaje en los dos casos: así no se puede averiguar qué correos tienen cuenta.
    cliente_con_sesion(app).post("/salir")
    cliente = app.test_client()

    respuesta = entrar(cliente, correo=correo, clave=clave)

    assert respuesta.status_code == 400
    assert "Correo o contraseña incorrectos." in respuesta.get_data(as_text=True)
    assert va_a_entrar(cliente.get("/"))


def test_salir_cierra_la_sesion(app):
    cliente = cliente_con_sesion(app)

    respuesta = cliente.post("/salir")

    assert va_a_entrar(respuesta)
    assert va_a_entrar(cliente.get("/"))


def test_salir_solo_funciona_con_el_boton(app):
    # Un enlace o una imagen de otra web no puede cerrar la sesión (solo POST).
    cliente = cliente_con_sesion(app)

    assert cliente.get("/salir").status_code == 405
    assert cliente.get("/").status_code == 200


def test_con_sesion_entrar_y_registrarse_llevan_al_inicio(app):
    cliente = cliente_con_sesion(app)

    for direccion in ("/entrar", "/registrarse"):
        respuesta = cliente.get(direccion)
        assert respuesta.status_code == 302
        assert respuesta.headers["Location"].endswith("/")


def test_mantener_la_sesion_solo_si_se_pide(app):
    cliente_con_sesion(app).post("/salir")

    sin_marcar = app.test_client()
    entrar(sin_marcar)
    marcado = app.test_client()
    entrar(marcado, recordar="si")

    assert sin_marcar.get_cookie("remember_token") is None
    assert marcado.get_cookie("remember_token") is not None


# ---------- Botón "Mostrar" contraseña ----------

@pytest.mark.parametrize("pagina, cantidad", [("/entrar", 1), ("/registrarse", 2)])
def test_cada_contrasena_tiene_su_boton_mostrar(cliente, pagina, cantidad):
    html = cliente.get(pagina).get_data(as_text=True)

    botones = re.findall(r'<button type="button" class="ver-clave" aria-controls="([^"]+)"', html)
    assert len(botones) == cantidad
    for id_campo in botones:                       # cada botón apunta a un campo de contraseña
        assert re.search(rf'<input type="password" id="{id_campo}"', html)


def test_el_boton_mostrar_lo_maneja_un_archivo_aparte(cliente):
    # Sin JavaScript dentro del HTML (CSP): lo maneja formularios.js, que carga en todas las páginas.
    js = cliente.get("/static/formularios.js").get_data(as_text=True)

    assert "ver-clave" in js
    assert 'type = mostrar ? "text" : "password"' in js


# ---------- Código de invitación (beta) ----------

@pytest.fixture
def con_invitacion(base_de_datos):
    app = create_app({**CONFIG, "BASE_DE_DATOS": base_de_datos,
                      "CODIGO_INVITACION": "codigo-de-prueba"})
    return app.test_client(), base_de_datos


def cuentas_creadas(base_de_datos):
    with closing(conectar(base_de_datos)) as con:
        return con.execute("SELECT COUNT(*) AS n FROM usuarios").fetchone()["n"]


def test_sin_codigo_configurado_no_se_pide(cliente):
    assert 'name="invitacion"' not in cliente.get("/registrarse").get_data(as_text=True)


def test_con_codigo_configurado_se_pide(con_invitacion):
    cliente, _ = con_invitacion
    assert 'name="invitacion"' in cliente.get("/registrarse").get_data(as_text=True)


@pytest.mark.parametrize("escrito", ["", "otro-codigo", "codigo-de-prueb"])
def test_con_codigo_incorrecto_no_se_crea_la_cuenta(con_invitacion, escrito):
    cliente, base = con_invitacion

    respuesta = registrarse(cliente, invitacion=escrito)

    assert respuesta.status_code == 400
    assert "El código de invitación no es correcto." in respuesta.get_data(as_text=True)
    assert cuentas_creadas(base) == 0


def test_con_el_codigo_correcto_se_crea_la_cuenta(con_invitacion):
    cliente, base = con_invitacion

    respuesta = registrarse(cliente, invitacion=" codigo-de-prueba ")   # espacios de más: vale

    assert respuesta.status_code == 200
    assert cuentas_creadas(base) == 1
    assert CORREO_DE_PRUEBA in respuesta.get_data(as_text=True)          # ya entró
