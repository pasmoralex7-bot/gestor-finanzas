import pytest

from app import create_app


@pytest.fixture
def cliente(tmp_path):
    """Una app con una base de datos temporal (nunca toca tus datos reales).

    El "test client" simula un navegador sin abrir ninguno de verdad.
    """
    app = create_app({"TESTING": True, "BASE_DE_DATOS": tmp_path / "prueba.sqlite"})
    return app.test_client()


def registrar(cliente, **cambios):
    """Envía el formulario con datos válidos; `cambios` reemplaza alguno."""
    datos = {
        "tipo": "gasto",
        "monto": "45.000",
        "fecha": "2026-12-07",
        "categoria": "Comida",
        "descripcion": "Almuerzo",
    }
    datos.update(cambios)
    return cliente.post("/nuevo", data=datos, follow_redirects=True)


def test_pagina_inicio_responde(cliente):
    respuesta = cliente.get("/")

    assert respuesta.status_code == 200  # 200 = la página cargó bien
    html = respuesta.get_data(as_text=True)
    assert "Gestor de finanzas" in html
    assert "₲ 0" in html                     # saldo inicial
    assert "Todavía no hay movimientos" in html


def test_registrar_un_gasto_aparece_en_la_lista(cliente):
    respuesta = registrar(cliente)

    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert "Almuerzo" in html
    assert "Comida" in html
    assert "2026-12-07" in html
    assert "-₲ 45.000" in html               # el saldo queda en negativo


def test_saldo_tras_ingreso_y_gasto(cliente):
    registrar(cliente, tipo="ingreso", monto="5.000.000", categoria="Sueldo", descripcion="")
    respuesta = registrar(cliente, tipo="gasto", monto="300.000")

    html = respuesta.get_data(as_text=True)
    assert "₲ 4.700.000" in html


@pytest.mark.parametrize(
    "cambio, mensaje",
    [
        ({"monto": "abc"}, "Importe no válido"),
        ({"monto": "0"}, "mayor que cero"),
        ({"fecha": ""}, "Fecha no válida"),
        ({"categoria": "   "}, "La categoría es obligatoria"),
        ({"tipo": "regalo"}, "Tipo no válido"),
    ],
)
def test_formulario_invalido_muestra_error_y_no_guarda(cliente, cambio, mensaje):
    respuesta = registrar(cliente, **cambio)

    html = respuesta.get_data(as_text=True)
    assert mensaje in html
    assert "Todavía no hay movimientos" in html


def test_formulario_invalido_conserva_lo_escrito(cliente):
    # Si hay un error, el usuario no debería tener que escribir todo de nuevo.
    respuesta = registrar(cliente, monto="abc", descripcion="Cena con amigos")

    assert "Cena con amigos" in respuesta.get_data(as_text=True)
