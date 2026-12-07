from app import create_app


def test_pagina_inicio_responde():
    # El "test client" simula un navegador sin abrir ninguno de verdad.
    cliente = create_app().test_client()

    respuesta = cliente.get("/")

    assert respuesta.status_code == 200  # 200 = la página cargó bien
    assert "Gestor de finanzas" in respuesta.get_data(as_text=True)
