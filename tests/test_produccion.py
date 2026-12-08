"""Ajustes del servidor de internet (Vercel): PRODUCCION=True. Datos inventados."""

import importlib

import pytest

from app import create_app
from app.db import conectar
from tests.ayudas import CLAVE_DE_PRUEBA, CORREO_DE_PRUEBA, codigo_csrf

CODIGO = "codigo-de-prueba"


@pytest.fixture
def sin_variables(monkeypatch, tmp_path):
    """Sin claves en el entorno ni en el .env (se usa uno vacío temporal)."""
    for nombre in ("SECRET_KEY", "CODIGO_INVITACION"):
        monkeypatch.setenv(nombre, "temporal")
        monkeypatch.delenv(nombre)
    monkeypatch.setattr("app.ARCHIVO_ENV", tmp_path / ".env")
    return tmp_path / ".env"


def app_de_produccion(base_de_datos, **extra):
    return create_app({"PRODUCCION": True, "TESTING": True, "BASE_DE_DATOS": base_de_datos,
                       "SECRET_KEY": "clave-de-pruebas", "CODIGO_INVITACION": CODIGO, **extra})


def test_sin_secret_key_no_arranca_ni_inventa_una(base_de_datos, sin_variables):
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        create_app({"PRODUCCION": True, "BASE_DE_DATOS": base_de_datos,
                    "CODIGO_INVITACION": CODIGO})
    assert not sin_variables.exists()        # no escribió ningún .env


def test_sin_codigo_de_invitacion_no_arranca(base_de_datos, sin_variables):
    with pytest.raises(RuntimeError, match="CODIGO_INVITACION"):
        create_app({"PRODUCCION": True, "BASE_DE_DATOS": base_de_datos,
                    "SECRET_KEY": "clave-de-pruebas"})


def test_toma_las_claves_de_las_variables_del_servidor(base_de_datos, sin_variables,
                                                       monkeypatch):
    monkeypatch.setenv("SECRET_KEY", "clave-del-servidor")
    monkeypatch.setenv("CODIGO_INVITACION", "codigo-del-servidor")

    app = create_app({"PRODUCCION": True, "BASE_DE_DATOS": base_de_datos})

    assert app.config["SECRET_KEY"] == "clave-del-servidor"
    assert app.config["CODIGO_INVITACION"] == "codigo-del-servidor"


def test_no_crea_tablas_ni_usa_pool(base_de_datos, monkeypatch):
    def no_deberia_llamarse(conexion):
        raise AssertionError("en producción no se crean tablas al arrancar")
    monkeypatch.setattr("app.crear_tablas", no_deberia_llamarse)

    app = create_app({"PRODUCCION": True, "BASE_DE_DATOS": base_de_datos,
                      "SECRET_KEY": "clave-de-pruebas", "CODIGO_INVITACION": CODIGO})

    assert "pool" not in app.extensions


def test_las_cookies_solo_viajan_por_https(base_de_datos):
    app = app_de_produccion(base_de_datos)

    assert app.config["SESSION_COOKIE_SECURE"] is True
    assert app.config["REMEMBER_COOKIE_SECURE"] is True


def test_detras_de_vercel_se_puede_crear_cuenta_y_entrar(base_de_datos):
    # Vercel recibe la visita por HTTPS y se la pasa a la app con X-Forwarded-Proto.
    # Prueba de punta a punta: la protección CSRF (que en HTTPS exige que la página de
    # origen sea la misma app) deja pasar el formulario, y la cookie sale con Secure.
    app = app_de_produccion(base_de_datos)
    cliente = app.test_client()
    por_https = {"X-Forwarded-Proto": "https"}

    pagina = cliente.get("/registrarse", headers=por_https)
    assert pagina.headers["Strict-Transport-Security"].startswith("max-age=")
    respuesta = cliente.post("/registrarse", headers={
        **por_https, "Referer": "https://localhost/registrarse"}, data={
        "correo": CORREO_DE_PRUEBA, "clave": CLAVE_DE_PRUEBA, "repetir": CLAVE_DE_PRUEBA,
        "invitacion": CODIGO, "csrf_token": codigo_csrf(pagina.get_data(as_text=True))})

    assert respuesta.status_code == 302
    assert "Secure" in respuesta.headers["Set-Cookie"]


def test_sin_https_no_se_envia_hsts(base_de_datos):
    # La app de la computadora (sin PRODUCCION) ignora X-Forwarded-Proto: nadie de
    # afuera puede "fingir" HTTPS, y por http:// no se envía HSTS.
    app = create_app({"TESTING": True, "BASE_DE_DATOS": base_de_datos,
                      "SECRET_KEY": "clave-de-pruebas"})
    cliente = app.test_client()

    assert "Strict-Transport-Security" not in cliente.get("/entrar").headers
    assert "Strict-Transport-Security" not in cliente.get(
        "/entrar", headers={"X-Forwarded-Proto": "https"}).headers
    assert "Strict-Transport-Security" in cliente.get(
        "/entrar", base_url="https://localhost").headers


def test_wsgi_crea_la_app_de_produccion(base_de_datos, monkeypatch):
    # Así arranca en Vercel: todo sale de las variables del servidor.
    monkeypatch.setenv("DATABASE_URL", base_de_datos)
    monkeypatch.setenv("SECRET_KEY", "clave-del-servidor")
    monkeypatch.setenv("CODIGO_INVITACION", CODIGO)

    wsgi = importlib.reload(importlib.import_module("wsgi"))

    assert wsgi.app.config["PRODUCCION"] is True
    assert wsgi.app.config["BASE_DE_DATOS"] == base_de_datos


def test_las_conexiones_no_preparan_consultas(base_de_datos):
    # El "transaction pooler" de Supabase (el que usa Vercel) no admite consultas preparadas.
    with conectar(base_de_datos) as con:
        assert con.prepare_threshold is None


def test_los_archivos_de_diseno_estan_en_public(base_de_datos):
    # Vercel sirve public/ directamente: /static/estilos.css sale de public/static/.
    from app import CARPETA_ESTATICA
    assert CARPETA_ESTATICA.parts[-2:] == ("public", "static")
    assert (CARPETA_ESTATICA / "estilos.css").is_file()
