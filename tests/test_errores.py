"""Páginas de error: con el diseño de la app, en español y sin detalles internos."""

import pytest

from app import create_app
from tests.ayudas import cliente_con_sesion

CONFIG = {"TESTING": True, "SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False}


@pytest.fixture
def cliente(tmp_path):
    app = create_app({**CONFIG, "BASE_DE_DATOS": tmp_path / "prueba.sqlite"})
    return cliente_con_sesion(app)


def es_pagina_de_error_propia(respuesta, codigo, frase):
    """La respuesta tiene el código correcto, el diseño de la app y una salida a Inicio."""
    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == codigo
    assert frase in html
    assert "estilos.css" in html                  # usa el diseño de la app
    assert 'href="/"' in html                     # enlace para volver al inicio
    assert "Werkzeug" not in html                 # sin la página genérica en inglés
    assert "Content-Security-Policy" in respuesta.headers
    return html


def test_direccion_inexistente_da_404_propio(cliente):
    es_pagina_de_error_propia(cliente.get("/no-existe"), 404, "Página no encontrada")


def test_movimiento_inexistente_da_404_propio(cliente):
    es_pagina_de_error_propia(cliente.get("/editar/999"), 404, "Página no encontrada")


def test_metodo_no_permitido_da_405_propio(cliente):
    # /nuevo solo acepta formularios enviados (POST), no visitas (GET).
    es_pagina_de_error_propia(cliente.get("/nuevo"), 405, "Esta acción no se puede hacer así")


def test_envio_demasiado_grande_da_413_propio(cliente):
    respuesta = cliente.post("/nuevo", data={"descripcion": "x" * (1024 * 1024 + 1)})
    es_pagina_de_error_propia(respuesta, 413, "demasiado grande")


def test_formulario_sin_codigo_de_seguridad_da_400_propio(tmp_path):
    app = create_app({"TESTING": True, "SECRET_KEY": "clave-de-pruebas",
                      "BASE_DE_DATOS": tmp_path / "prueba.sqlite"})
    respuesta = cliente_con_sesion(app).post("/nuevo", data={"monto": "1.000"})
    html = es_pagina_de_error_propia(respuesta, 400, "El formulario caducó")
    assert "CSRF token" not in html               # sin el motivo técnico en inglés


def test_error_inesperado_da_500_sin_detalles(tmp_path):
    # Fuera del modo de pruebas el error no se "propaga": la app muestra su página 500.
    app = create_app({"SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False,
                      "BASE_DE_DATOS": tmp_path / "prueba.sqlite"})

    def falla():
        raise RuntimeError("detalle interno secreto")

    app.add_url_rule("/falla", "falla", falla)
    html = es_pagina_de_error_propia(cliente_con_sesion(app).get("/falla"), 500, "Algo salió mal")
    assert "detalle interno secreto" not in html
    assert "RuntimeError" not in html
