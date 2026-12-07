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


# --- editar y borrar ---

def primer_id(cliente):
    """Id del movimiento más reciente, leído de la base de datos de la app."""
    from app.db import conectar, listar_movimientos

    con = conectar(cliente.application.config["BASE_DE_DATOS"])
    id_ = listar_movimientos(con)[0]["id"]
    con.close()
    return id_


def test_la_lista_tiene_enlaces_de_editar_y_borrar(cliente):
    registrar(cliente)
    id_ = primer_id(cliente)

    html = cliente.get("/").get_data(as_text=True)

    assert f"/editar/{id_}" in html
    assert f"/borrar/{id_}" in html


def test_pagina_editar_muestra_los_datos_actuales(cliente):
    registrar(cliente, monto="45.000", descripcion="Almuerzo")
    id_ = primer_id(cliente)

    respuesta = cliente.get(f"/editar/{id_}")

    html = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert 'value="45.000"' in html
    assert 'value="Almuerzo"' in html


def test_editar_guarda_los_cambios(cliente):
    registrar(cliente, monto="45.000", descripcion="Almuerzo")
    id_ = primer_id(cliente)

    respuesta = cliente.post(
        f"/editar/{id_}",
        data={
            "tipo": "gasto",
            "monto": "50.000",
            "fecha": "2026-12-07",
            "categoria": "Comida",
            "descripcion": "Almuerzo y postre",
        },
        follow_redirects=True,
    )

    html = respuesta.get_data(as_text=True)
    assert "Almuerzo y postre" in html
    assert "-₲ 50.000" in html


def test_editar_con_error_muestra_mensaje_y_no_cambia(cliente):
    registrar(cliente, monto="45.000", descripcion="Almuerzo")
    id_ = primer_id(cliente)

    respuesta = cliente.post(
        f"/editar/{id_}",
        data={"tipo": "gasto", "monto": "abc", "fecha": "2026-12-07",
              "categoria": "Comida", "descripcion": "Almuerzo"},
    )

    assert respuesta.status_code == 400
    assert "Importe no válido" in respuesta.get_data(as_text=True)
    assert "-₲ 45.000" in cliente.get("/").get_data(as_text=True)


def test_borrar_elimina_el_movimiento(cliente):
    registrar(cliente, descripcion="Para borrar")
    id_ = primer_id(cliente)

    respuesta = cliente.post(f"/borrar/{id_}", follow_redirects=True)

    html = respuesta.get_data(as_text=True)
    assert "Para borrar" not in html
    assert "Todavía no hay movimientos" in html
    assert "₲ 0" in html


def test_borrar_no_funciona_visitando_un_enlace(cliente):
    # Borrar solo con el botón (POST): visitar la dirección no debe borrar nada.
    registrar(cliente, descripcion="Seguro")
    id_ = primer_id(cliente)

    cliente.get(f"/borrar/{id_}")

    assert "Seguro" in cliente.get("/").get_data(as_text=True)


@pytest.mark.parametrize("metodo, ruta", [
    ("get", "/editar/999"),
    ("post", "/editar/999"),
    ("post", "/borrar/999"),
])
def test_movimiento_inexistente_da_404(cliente, metodo, ruta):
    datos = {"tipo": "gasto", "monto": "1.000", "fecha": "2026-12-07", "categoria": "Otros"}
    respuesta = getattr(cliente, metodo)(ruta, data=datos)
    assert respuesta.status_code == 404  # 404 = no encontrado
