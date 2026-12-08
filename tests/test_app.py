from datetime import date

import pytest

from app import create_app
from tests.ayudas import ID_CUENTA_DE_PRUEBA, cliente_con_sesion

# Opciones de la app en los tests. La protección CSRF se apaga para no tener que
# copiar el código de seguridad en cada envío; los tests de "Seguridad" la encienden.
CONFIG_DE_PRUEBA = {"TESTING": True, "SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False}


@pytest.fixture
def cliente(base_de_datos):
    """Una app con una base de datos temporal (nunca toca tus datos reales).

    El "test client" simula un navegador sin abrir ninguno de verdad.
    """
    app = create_app({**CONFIG_DE_PRUEBA, "BASE_DE_DATOS": base_de_datos})
    return cliente_con_sesion(app)   # ya entró con una cuenta de prueba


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
    id_ = listar_movimientos(con, ID_CUENTA_DE_PRUEBA)[0]["id"]
    con.close()
    return id_


def test_la_lista_tiene_enlaces_de_editar_y_borrar(cliente):
    registrar(cliente)
    id_ = primer_id(cliente)

    html = cliente.get("/?mes=").get_data(as_text=True)  # todos los meses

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

    assert "Seguro" in cliente.get("/?mes=").get_data(as_text=True)


@pytest.mark.parametrize("metodo, ruta", [
    ("get", "/editar/999"),
    ("post", "/editar/999"),
    ("post", "/borrar/999"),
])
def test_movimiento_inexistente_da_404(cliente, metodo, ruta):
    datos = {"tipo": "gasto", "monto": "1.000", "fecha": "2026-12-07", "categoria": "Otros"}
    respuesta = getattr(cliente, metodo)(ruta, data=datos)
    assert respuesta.status_code == 404  # 404 = no encontrado


# --- filtros por mes y categoría (Versión 2) ---

def test_por_defecto_muestra_solo_el_mes_actual(cliente):
    registrar(cliente, fecha=date.today().isoformat(), descripcion="Este mes")
    registrar(cliente, fecha="2020-01-15", descripcion="Hace mucho")

    html = cliente.get("/").get_data(as_text=True)

    assert "Este mes" in html
    assert "Hace mucho" not in html


def test_filtrar_por_mes_en_la_direccion(cliente):
    registrar(cliente, fecha="2026-11-20", descripcion="De noviembre")
    registrar(cliente, fecha="2026-12-05", descripcion="De diciembre")

    html = cliente.get("/?mes=2026-11").get_data(as_text=True)

    assert "De noviembre" in html
    assert "De diciembre" not in html
    assert "noviembre de 2026" in html  # el título dice qué mes se está viendo


def test_mes_vacio_muestra_todos(cliente):
    registrar(cliente, fecha="2026-11-20", descripcion="De noviembre")
    registrar(cliente, fecha="2026-12-05", descripcion="De diciembre")

    html = cliente.get("/?mes=").get_data(as_text=True)

    assert "De noviembre" in html
    assert "De diciembre" in html


def test_filtrar_por_categoria(cliente):
    registrar(cliente, categoria="Comida", descripcion="Almuerzo")
    registrar(cliente, categoria="Transporte", descripcion="Colectivo")

    html = cliente.get("/?mes=&categoria=Transporte").get_data(as_text=True)

    assert "Colectivo" in html
    assert "Almuerzo" not in html


def test_resumen_de_lo_filtrado(cliente):
    registrar(cliente, tipo="ingreso", monto="1.000.000", fecha="2026-11-01", categoria="Sueldo")
    registrar(cliente, tipo="ingreso", monto="200.000", fecha="2026-12-01", categoria="Otros")
    registrar(cliente, tipo="gasto", monto="45.000", fecha="2026-12-02", categoria="Comida")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert "₲ 200.000" in html      # ingresos de diciembre
    assert "₲ 45.000" in html       # gastos de diciembre
    assert "₲ 155.000" in html      # balance de diciembre
    assert "₲ 1.155.000" in html    # el saldo total no depende del filtro


def test_mes_invalido_muestra_aviso_y_no_rompe(cliente):
    respuesta = cliente.get("/?mes=2026-13")

    assert respuesta.status_code == 200
    assert "Mes no válido" in respuesta.get_data(as_text=True)


def test_filtro_sin_resultados(cliente):
    registrar(cliente, fecha="2026-12-05")

    html = cliente.get("/?mes=2020-01").get_data(as_text=True)

    assert "No hay movimientos para este filtro" in html


def test_desplegable_tiene_las_categorias_usadas(cliente):
    registrar(cliente, categoria="Mascotas")

    html = cliente.get("/").get_data(as_text=True)

    assert '<option value="Mascotas"' in html


def test_tras_registrar_se_ve_el_mes_del_movimiento(cliente):
    respuesta = registrar(cliente, fecha="2020-01-15", descripcion="Gasto antiguo")

    assert "Gasto antiguo" in respuesta.get_data(as_text=True)


def test_tras_editar_se_ve_el_mes_del_movimiento(cliente):
    registrar(cliente, fecha="2026-12-05", descripcion="Para mover")
    id_ = primer_id(cliente)

    respuesta = cliente.post(
        f"/editar/{id_}",
        data={"tipo": "gasto", "monto": "1.000", "fecha": "2020-01-15",
              "categoria": "Otros", "descripcion": "Para mover"},
        follow_redirects=True,
    )

    assert "Para mover" in respuesta.get_data(as_text=True)


# --- gráfico de gastos por categoría (Versión 2) ---

def datos_del_grafico(html):
    """Extrae los datos que la página le pasa al gráfico (o None si no hay gráfico)."""
    import json
    import re

    encontrado = re.search(
        r'<script type="application/json" id="datos-grafico">(.*?)</script>', html, re.S
    )
    return json.loads(encontrado.group(1)) if encontrado else None


def test_grafico_recibe_gastos_por_categoria_ya_formateados(cliente):
    registrar(cliente, monto="45.000", fecha="2026-12-02", categoria="Comida")
    registrar(cliente, monto="120.000", fecha="2026-12-03", categoria="Supermercado")
    registrar(cliente, tipo="ingreso", monto="5.000.000", fecha="2026-12-01", categoria="Sueldo")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert datos_del_grafico(html) == [
        {"categoria": "Supermercado", "total": 120000, "texto": "₲ 120.000"},
        {"categoria": "Comida", "total": 45000, "texto": "₲ 45.000"},
    ]
    assert "vendor/chart.umd.min.js" in html


def test_sin_gastos_no_hay_grafico(cliente):
    registrar(cliente, tipo="ingreso", monto="5.000.000", categoria="Sueldo")

    html = cliente.get("/?mes=").get_data(as_text=True)

    assert datos_del_grafico(html) is None
    assert "chart.umd.min.js" not in html  # ni siquiera se carga la librería


def test_la_libreria_chartjs_esta_en_el_proyecto(cliente):
    # Se sirve desde app/static/vendor/: la app funciona sin internet.
    respuesta = cliente.get("/static/vendor/chart.umd.min.js")
    assert respuesta.status_code == 200
    respuesta.close()


# --- presupuestos (Versión 2) ---

def guardar_presupuesto_web(cliente, categoria, monto):
    return cliente.post(
        "/presupuestos", data={"categoria": categoria, "monto": monto}, follow_redirects=True
    )


def test_pagina_presupuestos_responde(cliente):
    respuesta = cliente.get("/presupuestos")

    assert respuesta.status_code == 200
    assert "Todavía no hay presupuestos" in respuesta.get_data(as_text=True)


def test_la_pagina_principal_enlaza_a_presupuestos(cliente):
    assert "/presupuestos" in cliente.get("/").get_data(as_text=True)


def test_guardar_presupuesto_desde_la_web(cliente):
    html = guardar_presupuesto_web(cliente, "Comida", "800.000").get_data(as_text=True)

    assert "Comida" in html
    assert 'value="800.000"' in html  # el monto queda en el campo para poder cambiarlo


def test_guardar_presupuesto_invalido_muestra_error(cliente):
    respuesta = cliente.post("/presupuestos", data={"categoria": "Comida", "monto": "abc"})

    assert respuesta.status_code == 400
    assert "Importe no válido" in respuesta.get_data(as_text=True)


def test_borrar_presupuesto_desde_la_web(cliente):
    guardar_presupuesto_web(cliente, "Comida", "800.000")

    respuesta = cliente.post(
        "/presupuestos/borrar", data={"categoria": "Comida"}, follow_redirects=True
    )

    assert "Todavía no hay presupuestos" in respuesta.get_data(as_text=True)


def test_borrar_presupuesto_inexistente_da_404(cliente):
    respuesta = cliente.post("/presupuestos/borrar", data={"categoria": "Nada"})
    assert respuesta.status_code == 404


def test_inicio_muestra_estado_de_presupuestos_del_mes(cliente):
    guardar_presupuesto_web(cliente, "Comida", "100.000")
    registrar(cliente, monto="45.000", fecha="2026-12-02", categoria="Comida")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert "Presupuestos del mes" in html
    assert "Te quedan ₲ 55.000" in html


def test_presupuesto_superado_muestra_aviso(cliente):
    guardar_presupuesto_web(cliente, "Comida", "100.000")
    registrar(cliente, monto="145.000", fecha="2026-12-02", categoria="Comida")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert "Te pasaste por ₲ 45.000" in html
    assert "Superaste el presupuesto de Comida" in html  # aviso arriba de todo


def test_presupuesto_cerca_del_limite(cliente):
    guardar_presupuesto_web(cliente, "Ocio", "100.000")
    registrar(cliente, monto="85.000", fecha="2026-12-02", categoria="Ocio")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert "Cerca del límite" in html
    assert "Superaste" not in html


def test_con_todos_los_meses_no_hay_bloque_de_presupuestos(cliente):
    guardar_presupuesto_web(cliente, "Comida", "100.000")
    registrar(cliente, monto="145.000", fecha="2026-12-02", categoria="Comida")

    html = cliente.get("/?mes=").get_data(as_text=True)

    assert "Presupuestos del mes" not in html
    assert "Superaste" not in html


# --- exportar a CSV (Versión 2) ---

def test_exportar_csv_del_mes(cliente):
    registrar(cliente, fecha="2026-12-02", descripcion="De diciembre")
    registrar(cliente, fecha="2026-11-20", descripcion="De noviembre")

    respuesta = cliente.get("/exportar.csv?mes=2026-12")

    texto = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert respuesta.mimetype == "text/csv"
    assert "movimientos-2026-12.csv" in respuesta.headers["Content-Disposition"]
    assert "attachment" in respuesta.headers["Content-Disposition"]  # se descarga, no se abre
    assert "De diciembre" in texto
    assert "De noviembre" not in texto


def test_exportar_todos_los_meses(cliente):
    registrar(cliente, fecha="2026-12-02", descripcion="De diciembre")
    registrar(cliente, fecha="2026-11-20", descripcion="De noviembre")

    respuesta = cliente.get("/exportar.csv?mes=")

    texto = respuesta.get_data(as_text=True)
    assert "movimientos-todos.csv" in respuesta.headers["Content-Disposition"]
    assert "De diciembre" in texto and "De noviembre" in texto


def test_exportar_respeta_la_categoria(cliente):
    registrar(cliente, categoria="Comida", descripcion="Almuerzo")
    registrar(cliente, categoria="Transporte", descripcion="Colectivo")

    texto = cliente.get("/exportar.csv?mes=&categoria=Transporte").get_data(as_text=True)

    assert "Colectivo" in texto
    assert "Almuerzo" not in texto


def test_el_boton_de_descarga_lleva_los_filtros_actuales(cliente):
    registrar(cliente, categoria="Comida")

    html = cliente.get("/?mes=2026-12&categoria=Comida").get_data(as_text=True)

    assert "/exportar.csv?mes=2026-12&amp;categoria=Comida" in html


def test_el_boton_de_descarga_con_todos_los_meses(cliente):
    html = cliente.get("/?mes=").get_data(as_text=True)

    assert "/exportar.csv?mes=" in html


# --- movimientos fijos (sueldo) ---

@pytest.fixture
def cliente_el_dia(base_de_datos):
    """Crea un cliente como si hoy fuera `hoy` (así los tests no dependen de la fecha real)."""
    def crear(hoy):
        app = create_app({**CONFIG_DE_PRUEBA, "BASE_DE_DATOS": base_de_datos, "HOY": hoy})
        return cliente_con_sesion(app)
    return crear


def crear_fijo_web(cliente, **cambios):
    datos = {
        "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo", "monto": "3.000.000",
        "desde_mes": "2026-12",
    }
    datos.update(cambios)
    return cliente.post("/fijos", data=datos, follow_redirects=True)


def id_del_primer_fijo(cliente):
    from app.db import conectar, listar_fijos

    con = conectar(cliente.application.config["BASE_DE_DATOS"])
    id_ = listar_fijos(con, ID_CUENTA_DE_PRUEBA)[0]["id"]
    con.close()
    return id_


def test_pagina_fijos_responde_y_esta_en_el_menu(cliente):
    respuesta = cliente.get("/fijos")

    assert respuesta.status_code == 200
    assert "Todavía no hay movimientos fijos" in respuesta.get_data(as_text=True)
    assert "/fijos" in cliente.get("/").get_data(as_text=True)


def test_crear_fijo_desde_la_web(cliente):
    html = crear_fijo_web(cliente).get_data(as_text=True)

    assert "Sueldo" in html
    assert "₲ 3.000.000" in html
    assert "dia_desde" not in html   # ya no se piden los días habituales


@pytest.mark.parametrize(
    "cambio, mensaje",
    [
        ({"monto": "abc"}, "Importe no válido"),
        ({"nombre": " "}, "El nombre es obligatorio"),
    ],
)
def test_crear_fijo_invalido_muestra_error(cliente, cambio, mensaje):
    respuesta = crear_fijo_web(cliente, **cambio)

    assert mensaje in respuesta.get_data(as_text=True)
    assert "Todavía no hay movimientos fijos" in respuesta.get_data(as_text=True)


def test_editar_fijo_por_un_aumento(cliente):
    crear_fijo_web(cliente)
    id_ = id_del_primer_fijo(cliente)

    assert 'value="3.000.000"' in cliente.get(f"/fijos/{id_}").get_data(as_text=True)

    datos = {"nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo", "monto": "3.000.000",
             "desde_mes": "2026-12"}
    html = cliente.post(f"/fijos/{id_}", data=datos, follow_redirects=True).get_data(as_text=True)

    assert "₲ 3.000.000" in html


def test_quitar_fijo(cliente):
    crear_fijo_web(cliente)
    id_ = id_del_primer_fijo(cliente)

    html = cliente.post(f"/fijos/{id_}/borrar", follow_redirects=True).get_data(as_text=True)

    assert "Todavía no hay movimientos fijos" in html


# --- Botón "Cobrar" en el panel del saldo ---

def cobrar(cliente, fecha, **opciones):
    """Envía el formulario del botón "Cobrar" del primer fijo con la fecha elegida."""
    id_ = id_del_primer_fijo(cliente)
    return cliente.post(f"/fijos/{id_}/registrar", data={"fecha": fecha}, **opciones)


def cantidad_de_movimientos(cliente):
    from app.db import conectar, listar_movimientos

    con = conectar(cliente.application.config["BASE_DE_DATOS"])
    cantidad = len(listar_movimientos(con, ID_CUENTA_DE_PRUEBA))
    con.close()
    return cantidad


def test_boton_cobrar_abre_un_formulario_con_la_fecha(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)

    html = cliente.get("/").get_data(as_text=True)

    # El botón solo abre el formulario (<details>): tocarlo no suma nada.
    assert "<summary" in html and "Cobrar sueldo · ₲ 3.000.000" in html
    assert 'name="fecha"' in html
    assert 'value="2026-12-07"' in html      # propuesta: hoy
    assert 'max="2026-12-07"' in html        # nada en el futuro
    assert 'min="2026-12-01"' in html        # nada antes de que empiece el fijo
    assert "Confirmar cobro" in html


def test_el_boton_se_ve_aunque_se_mire_otro_mes(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)

    assert "Cobrar sueldo" in cliente.get("/?mes=").get_data(as_text=True)


def test_un_gasto_fijo_dice_pagar(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente, nombre="Alquiler", tipo="gasto", categoria="Vivienda", monto="1.500.000")

    html = cliente.get("/").get_data(as_text=True)

    assert "Pagar alquiler · -₲ 1.500.000" in html
    assert "Confirmar pago" in html


def test_cobrar_con_la_fecha_elegida(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)

    html = cobrar(cliente, "2026-12-03", follow_redirects=True).get_data(as_text=True)

    assert "2026-12-03" in html                        # en la lista, con la fecha elegida
    assert "₲ 3.000.000" in html                       # suma al saldo
    assert "Sueldo de diciembre cobrado ✓" in html     # todo al día: el botón cambia
    assert "Cobrar sueldo" not in html


def test_cobrar_dos_veces_el_mismo_mes_no_duplica(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)

    cobrar(cliente, "2026-12-03")
    respuesta = cobrar(cliente, "2026-12-05")

    assert respuesta.status_code == 400
    assert "Sueldo de diciembre de 2026 ya está registrado." in respuesta.get_data(as_text=True)
    assert cantidad_de_movimientos(cliente) == 1


@pytest.mark.parametrize(
    "fecha, mensaje",
    [
        ("2026-12-08", "La fecha no puede ser posterior a hoy."),
        ("2026-11-30", "La fecha no puede ser anterior a diciembre de 2026"),
        ("", "Fecha no válida"),
        ("2026-02-30", "Fecha no válida"),
    ],
)
def test_cobrar_con_fecha_invalida_muestra_error(cliente_el_dia, fecha, mensaje):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)

    respuesta = cobrar(cliente, fecha)

    assert respuesta.status_code == 400
    html = respuesta.get_data(as_text=True)
    assert mensaje in html
    assert "<details class=\"cobrar\" open>" in html   # el formulario queda abierto
    assert cantidad_de_movimientos(cliente) == 0


def test_mes_olvidado_propone_una_fecha_de_ese_mes(cliente_el_dia):
    cliente = cliente_el_dia(date(2027, 1, 10))
    crear_fijo_web(cliente)                    # desde diciembre de 2026
    cobrar(cliente, "2027-01-03")              # enero cobrado, diciembre olvidado

    html = cliente.get("/").get_data(as_text=True)

    assert "Falta registrar Sueldo" in html
    assert "Cobrar sueldo" in html             # el botón sigue, para el mes olvidado
    assert 'value="2026-12-01"' in html        # fecha propuesta dentro de diciembre

    html = cobrar(cliente, "2026-12-01", follow_redirects=True).get_data(as_text=True)
    html = cliente.get("/").get_data(as_text=True)
    assert "Falta registrar" not in html
    assert "Sueldo de enero cobrado ✓" in html


def test_el_mes_siguiente_se_puede_cobrar_otra_vez(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente)
    cobrar(cliente, "2026-12-07")

    cliente = cliente_el_dia(date(2027, 1, 3))  # misma base de datos, otro día
    html = cliente.get("/").get_data(as_text=True)

    assert "Cobrar sueldo" in html
    assert 'value="2027-01-03"' in html


def test_cobrar_fijo_inexistente_da_404(cliente):
    assert cliente.post("/fijos/999/registrar", data={"fecha": "2026-12-01"}).status_code == 404


def test_sin_boton_antes_del_inicio_del_fijo(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 11, 20))
    crear_fijo_web(cliente)  # desde diciembre de 2026

    assert "Cobrar sueldo" not in cliente.get("/").get_data(as_text=True)


def test_aviso_de_meses_sin_registrar(cliente_el_dia):
    cliente = cliente_el_dia(date(2027, 2, 10))
    crear_fijo_web(cliente)  # desde diciembre de 2026
    registrar(cliente, tipo="ingreso", monto="3.000.000", fecha="2027-01-03", categoria="Sueldo")

    html = cliente.get("/?mes=2027-01").get_data(as_text=True)  # aunque mire enero

    assert "Falta registrar Sueldo" in html
    assert "diciembre de 2026" in html
    assert "/?mes=2026-12" in html     # enlace al mes que falta
    assert "febrero de 2027" not in html.split("Falta registrar")[1].split("</p>")[0]  # el mes actual no


def test_el_mes_actual_por_defecto_usa_hoy(cliente_el_dia):
    cliente = cliente_el_dia(date(2027, 1, 15))

    assert "Movimientos de enero de 2027" in cliente.get("/").get_data(as_text=True)


# ---------- Evolución (comparar meses) ----------

def test_evolucion_muestra_los_ultimos_6_meses(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    registrar(cliente, tipo="ingreso", monto="3.000.000", categoria="Sueldo", fecha="2026-12-03")
    registrar(cliente, monto="1.000.000", fecha="2026-12-05")

    html = cliente.get("/evolucion").get_data(as_text=True)

    assert "julio de 2026" in html
    assert "diciembre de 2026" in html
    assert "junio de 2026" not in html       # 7 meses atrás: fuera
    assert "₲ 3.000.000" in html
    assert "₲ 2.000.000" in html             # balance de diciembre
    assert "66 %" in html                    # % de ahorro
    assert 'id="datos-evolucion"' in html    # datos del gráfico


def test_evolucion_12_meses(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    html = cliente.get("/evolucion?meses=12").get_data(as_text=True)

    assert "enero de 2026" in html
    assert "diciembre de 2025" not in html


def test_evolucion_cantidad_invalida_usa_6(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    respuesta = cliente.get("/evolucion?meses=abc")

    assert respuesta.status_code == 200
    html = respuesta.get_data(as_text=True)
    assert "julio de 2026" in html
    assert "junio de 2026" not in html


def test_evolucion_cada_mes_enlaza_a_sus_movimientos(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    html = cliente.get("/evolucion").get_data(as_text=True)

    assert 'href="/?mes=2026-12"' in html


def test_evolucion_promedio_ignora_meses_vacios(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    registrar(cliente, monto="100.000", fecha="2026-11-10")
    registrar(cliente, monto="300.000", fecha="2026-12-10")

    html = cliente.get("/evolucion").get_data(as_text=True)

    assert "Promedio" in html
    assert "₲ 200.000" in html               # (100.000 + 300.000) / 2 meses con datos


def test_evolucion_sin_movimientos_avisa(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    html = cliente.get("/evolucion").get_data(as_text=True)

    assert "Todavía no hay movimientos" in html
    assert 'id="datos-evolucion"' not in html


def test_menu_enlaza_a_evolucion(cliente):
    html = cliente.get("/").get_data(as_text=True)

    assert 'href="/evolucion"' in html


def test_evolucion_colorea_el_balance_segun_su_signo(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    registrar(cliente, monto="100.000", fecha="2026-11-10")      # noviembre: balance negativo
    registrar(cliente, tipo="ingreso", monto="500.000", categoria="Sueldo", fecha="2026-12-03")

    html = cliente.get("/evolucion").get_data(as_text=True)

    assert '<td class="monto gasto">-₲ 100.000</td>' in html
    assert '<td class="monto ingreso">₲ 500.000</td>' in html
    assert '<td class="monto ">₲ 0</td>' in html                # mes vacío: sin color


# ---------- Icono de la pestaña ----------

def test_las_paginas_enlazan_el_icono(cliente):
    html = cliente.get("/").get_data(as_text=True)

    assert '<link rel="icon" href="/static/icono.svg" type="image/svg+xml">' in html


def test_el_icono_existe(cliente):
    respuesta = cliente.get("/static/icono.svg")

    assert respuesta.status_code == 200
    assert "<svg" in respuesta.get_data(as_text=True)
    respuesta.close()


# ---------- Primera vez: "Registrar salario" ----------

def test_primera_vez_muestra_registrar_salario(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    html = cliente.get("/").get_data(as_text=True)

    assert "Registrar salario" in html
    assert 'action="/salario"' in html
    assert "Guardar salario" in html
    assert "Cobrar" not in html


def test_registrar_salario_lo_deja_fijo_y_aparece_cobrar(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))

    html = cliente.post("/salario", data={"monto": "3.000.000"}, follow_redirects=True
                        ).get_data(as_text=True)

    assert "Registrar salario" not in html
    assert "Cobrar sueldo · ₲ 3.000.000" in html
    assert "₲ 0" in html                     # registrar el salario no lo cobra todavía

    from app.db import conectar, listar_fijos
    con = conectar(cliente.application.config["BASE_DE_DATOS"])
    assert listar_fijos(con, ID_CUENTA_DE_PRUEBA) == [{
        "id": 1, "nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo",
        "monto": 3000000, "desde_mes": "2026-12",   # cuenta desde el mes actual
        "usuario_id": ID_CUENTA_DE_PRUEBA,
    }]
    con.close()


@pytest.mark.parametrize(
    "monto, mensaje",
    [("", "Importe no válido"), ("abc", "Importe no válido"), ("0", "mayor que cero")],
)
def test_registrar_salario_invalido_muestra_error(cliente_el_dia, monto, mensaje):
    cliente = cliente_el_dia(date(2026, 12, 7))

    respuesta = cliente.post("/salario", data={"monto": monto})

    assert respuesta.status_code == 400
    html = respuesta.get_data(as_text=True)
    assert mensaje in html
    assert '<details class="cobrar" open>' in html   # el formulario queda abierto
    assert "Registrar salario" in html


def test_registrar_salario_dos_veces_no_crea_otro(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    cliente.post("/salario", data={"monto": "3.000.000"})

    cliente.post("/salario", data={"monto": "5.000.000"})

    html = cliente.get("/").get_data(as_text=True)
    assert "Cobrar sueldo · ₲ 3.000.000" in html
    assert "5.000.000" not in html


def test_un_gasto_fijo_no_cuenta_como_salario(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    crear_fijo_web(cliente, nombre="Alquiler", tipo="gasto", categoria="Vivienda", monto="1.500.000")

    html = cliente.get("/").get_data(as_text=True)

    assert "Registrar salario" in html
    assert "Pagar alquiler" in html


def test_cambiar_monto_lleva_a_editar_el_fijo(cliente_el_dia):
    cliente = cliente_el_dia(date(2026, 12, 7))
    cliente.post("/salario", data={"monto": "3.000.000"})
    id_ = id_del_primer_fijo(cliente)

    html = cliente.get("/").get_data(as_text=True)
    assert f'href="/fijos/{id_}">Cambiar monto</a>' in html

    cobrar(cliente, "2026-12-03")                      # también cuando ya está cobrado
    html = cliente.get("/").get_data(as_text=True)
    assert "Sueldo de diciembre cobrado ✓" in html
    assert f'href="/fijos/{id_}">Cambiar monto</a>' in html


# ---------- Diseño: celular ----------

def test_hay_estilos_para_celular(cliente):
    # Revisado a ojo en un navegador de 390 px de ancho: nada más ancho que la pantalla.
    respuesta = cliente.get("/static/estilos.css")
    css = respuesta.get_data(as_text=True)
    respuesta.close()
    celular = css.split("@media (max-width: 600px)")[1]

    assert "label.ancho { grid-column: 1 / -1; }" in celular   # sin una 2.ª columna forzada
    assert ".saldo { flex-direction: column;" in celular        # el monto debajo del texto
    assert "table { display: block; overflow-x: auto; }" in celular
    assert ".descripcion { display: none; }" in celular


def test_la_descripcion_de_la_tabla_se_puede_ocultar_en_el_celular(cliente):
    cliente.post("/nuevo", data={"tipo": "gasto", "monto": "1.000", "fecha": "2026-12-01",
                                 "categoria": "Comida", "descripcion": "Almuerzo"})
    html = cliente.get("/").get_data(as_text=True)

    assert '<th class="descripcion">Descripción</th>' in html
    assert '<td class="descripcion">Almuerzo</td>' in html


# ---------- Instalarla en el celular (PWA) ----------

def test_las_paginas_enlazan_el_manifiesto_y_el_icono_del_iphone(cliente):
    html = cliente.get("/").get_data(as_text=True)

    assert '<link rel="manifest" href="/static/manifest.webmanifest">' in html
    assert '<link rel="apple-touch-icon" href="/static/icono-180.png">' in html


def test_el_manifiesto_describe_la_app(base_de_datos):
    import json
    # Sin sesión: el celular lo pide antes de que la persona entre.
    cliente = create_app({**CONFIG_DE_PRUEBA, "BASE_DE_DATOS": base_de_datos}).test_client()
    respuesta = cliente.get("/static/manifest.webmanifest")
    manifiesto = json.loads(respuesta.get_data(as_text=True))
    respuesta.close()

    assert respuesta.status_code == 200
    assert respuesta.mimetype == "application/manifest+json"
    assert manifiesto["name"] == "Gestor de finanzas"
    assert manifiesto["start_url"] == "/" and manifiesto["display"] == "standalone"
    assert {i["sizes"] for i in manifiesto["icons"]} == {"192x192", "512x512"}


@pytest.mark.parametrize("lado", [180, 192, 512])
def test_los_iconos_son_png_del_tamano_justo(lado):
    import struct
    from app import CARPETA_ESTATICA
    datos = (CARPETA_ESTATICA / f"icono-{lado}.png").read_bytes()

    assert datos[1:4] == b"PNG"                                 # es un PNG de verdad
    assert struct.unpack(">II", datos[16:24]) == (lado, lado)     # ancho y alto


# ---------- Diseño: acento azul ----------

def test_el_acento_es_azul(cliente):
    respuesta = cliente.get("/static/estilos.css")
    css = respuesta.get_data(as_text=True)
    respuesta.close()

    assert "--acento: #316be8;" in css
    assert "#e4f222" not in css            # ya no queda el amarillo


def test_el_icono_es_azul(cliente):
    respuesta = cliente.get("/static/icono.svg")
    svg = respuesta.get_data(as_text=True)
    respuesta.close()

    assert 'fill="#316be8"' in svg


# ---------- Diseño: modo oscuro ----------

@pytest.mark.parametrize("pagina", ["/", "/fijos", "/evolucion", "/presupuestos"])
def test_todas_las_paginas_tienen_el_boton_de_modo_oscuro(cliente, pagina):
    html = cliente.get(pagina).get_data(as_text=True)

    assert 'id="cambiar-tema"' in html
    assert "/static/tema.js" in html


def test_el_modo_se_aplica_antes_de_dibujar_la_pagina(cliente):
    """tema-inicial.js va en <head>, antes de los estilos: así no hay parpadeo."""
    html = cliente.get("/").get_data(as_text=True)
    cabeza = html.split("</head>")[0]

    assert cabeza.index("/static/tema-inicial.js") < cabeza.index("estilos.css")

    respuesta = cliente.get("/static/tema-inicial.js")
    js = respuesta.get_data(as_text=True)
    respuesta.close()
    assert 'localStorage.getItem("tema")' in js
    assert "prefers-color-scheme: dark" in js
    assert "data-tema" in js


def test_los_estilos_tienen_colores_para_el_modo_oscuro(cliente):
    respuesta = cliente.get("/static/estilos.css")
    css = respuesta.get_data(as_text=True)
    respuesta.close()

    assert ':root[data-tema="oscuro"]' in css
    assert "color-scheme: dark" in css     # calendarios y listas del navegador también oscuros


def test_el_script_del_modo_existe(cliente):
    respuesta = cliente.get("/static/tema.js")
    js = respuesta.get_data(as_text=True)
    respuesta.close()

    assert respuesta.status_code == 200
    assert 'localStorage.setItem("tema"' in js
    assert "tema-cambiado" in js            # aviso para que los gráficos se redibujen


# ---------- Diseño: animaciones ----------

def test_estilos_con_animaciones_y_opcion_sin_movimiento(cliente):
    respuesta = cliente.get("/static/estilos.css")
    css = respuesta.get_data(as_text=True)
    respuesta.close()

    for animacion in ("@keyframes aparecer", "@keyframes llenar", "@keyframes desplegar"):
        assert animacion in css
    # Quien pide "reducir movimiento" en su sistema no ve animaciones.
    assert "@media (prefers-reduced-motion: reduce)" in css


def test_el_saldo_y_el_resumen_llevan_su_valor_para_el_contador(cliente):
    registrar(cliente, tipo="ingreso", monto="3.000.000", categoria="Sueldo", fecha="2026-12-03")
    registrar(cliente, monto="45.000", fecha="2026-12-05")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert 'data-contar="2955000">₲ 2.955.000</strong>' in html   # saldo
    assert 'data-contar="45000">₲ 45.000</dd>' in html             # gastos del mes
    assert "/static/animaciones.js" in html


def test_las_filas_de_la_lista_llevan_su_posicion(cliente):
    registrar(cliente, fecha="2026-12-01")
    registrar(cliente, fecha="2026-12-02")

    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    assert 'style="--i: 0"' in html and 'style="--i: 1"' in html   # para aparecer en cascada


def test_el_script_de_animaciones_respeta_sin_movimiento(cliente):
    respuesta = cliente.get("/static/animaciones.js")
    js = respuesta.get_data(as_text=True)
    respuesta.close()

    assert respuesta.status_code == 200
    assert "prefers-reduced-motion: reduce" in js


def test_el_modo_oscuro_es_un_interruptor(cliente):
    html = cliente.get("/").get_data(as_text=True)

    # role="switch": los lectores de pantalla lo anuncian como interruptor (activado/desactivado).
    assert 'role="switch"' in html
    assert 'class="interruptor-pista"' in html


# ---------- Fijos: casos de error (encontrados al medir la cobertura) ----------

def test_editar_fijo_inexistente_da_404(cliente):
    assert cliente.get("/fijos/999").status_code == 404


def test_editar_fijo_con_datos_invalidos_muestra_error_y_no_cambia(cliente):
    crear_fijo_web(cliente)
    id_ = id_del_primer_fijo(cliente)
    datos = {"nombre": "Sueldo", "tipo": "ingreso", "categoria": "Sueldo", "monto": "abc",
             "desde_mes": "2026-12"}

    respuesta = cliente.post(f"/fijos/{id_}", data=datos)

    assert respuesta.status_code == 400
    assert "Importe no válido" in respuesta.get_data(as_text=True)
    assert "₲ 3.000.000" in cliente.get("/fijos").get_data(as_text=True)  # sigue igual


def test_borrar_fijo_inexistente_da_404(cliente):
    assert cliente.post("/fijos/999/borrar").status_code == 404


# ---------- Seguridad: CSRF y ajustes de producción ----------

import re


@pytest.fixture
def cliente_con_csrf(base_de_datos):
    """Una app con la protección CSRF encendida, como la real."""
    config = {**CONFIG_DE_PRUEBA, "WTF_CSRF_ENABLED": True, "BASE_DE_DATOS": base_de_datos}
    return cliente_con_sesion(create_app(config))


def codigo_csrf(html):
    """El código de seguridad oculto que la página puso en sus formularios."""
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def test_un_envio_sin_codigo_csrf_se_rechaza(cliente_con_csrf):
    respuesta = cliente_con_csrf.post("/nuevo", data={
        "tipo": "gasto", "monto": "45.000", "fecha": "2026-12-07", "categoria": "Comida",
    })

    assert respuesta.status_code == 400
    assert "Todavía no hay movimientos" in cliente_con_csrf.get("/?mes=").get_data(as_text=True)


def test_un_envio_con_el_codigo_csrf_funciona(cliente_con_csrf):
    codigo = codigo_csrf(cliente_con_csrf.get("/").get_data(as_text=True))

    respuesta = cliente_con_csrf.post("/nuevo", data={
        "csrf_token": codigo, "tipo": "gasto", "monto": "45.000", "fecha": "2026-12-07",
        "categoria": "Comida", "descripcion": "",
    })

    assert respuesta.status_code == 302              # guardado: redirige a la lista


def test_todos_los_formularios_post_llevan_el_codigo_csrf(cliente_con_csrf):
    # Datos para que aparezcan todos los formularios (editar, borrar, cobrar, presupuestos...).
    app = cliente_con_csrf.application
    from app.db import agregar_fijo, agregar_movimiento, conectar, guardar_presupuesto
    con = conectar(app.config["BASE_DE_DATOS"])
    id_mov = agregar_movimiento(con, ID_CUENTA_DE_PRUEBA, "gasto", 45000, "2026-12-07", "Comida", "")
    id_fijo = agregar_fijo(con, ID_CUENTA_DE_PRUEBA, "Alquiler", "gasto", "Vivienda", 1500000, "2026-12")
    guardar_presupuesto(con, ID_CUENTA_DE_PRUEBA, "Comida", 800000)
    con.close()

    paginas = ["/?mes=2026-12", "/fijos", "/presupuestos", f"/editar/{id_mov}", f"/fijos/{id_fijo}"]
    total = 0
    for pagina in paginas:
        html = cliente_con_csrf.get(pagina).get_data(as_text=True)
        formularios = re.findall(r'<form[^>]*method="post"[^>]*>(.*?)</form>', html, re.S)
        assert formularios, pagina
        for formulario in formularios:
            assert 'name="csrf_token"' in formulario, pagina
        total += len(formularios)
    assert total >= 10


def test_la_app_rechaza_envios_demasiado_grandes(cliente):
    respuesta = cliente.post("/nuevo", data={"descripcion": "x" * (2 * 1024 * 1024)})

    assert respuesta.status_code == 413              # "demasiado grande"


def test_ajustes_de_produccion(cliente):
    config = cliente.application.config

    assert config["MAX_CONTENT_LENGTH"] == 1024 * 1024
    assert config["SESSION_COOKIE_HTTPONLY"] is True     # el JavaScript no puede leer la cookie
    assert config["SESSION_COOKIE_SAMESITE"] == "Lax"    # otras webs no la envían en formularios
    assert cliente.application.debug is False


# ---------- Seguridad: cabeceras ----------

def test_cabeceras_de_seguridad_en_todas_las_respuestas(cliente):
    for direccion in ["/", "/evolucion", "/static/estilos.css", "/exportar.csv?mes="]:
        respuesta = cliente.get(direccion)
        cabeceras = respuesta.headers
        respuesta.close()

        politica = cabeceras["Content-Security-Policy"]
        assert "default-src 'self'" in politica
        assert "script-src 'self'" in politica          # solo scripts de la propia app
        assert "frame-ancestors 'none'" in politica     # ninguna web puede meterla en un marco
        assert "form-action 'self'" in politica         # los formularios solo se envían a la app
        assert "'unsafe-inline'" not in politica.split("script-src")[1].split(";")[0]
        assert cabeceras["X-Content-Type-Options"] == "nosniff"
        assert cabeceras["X-Frame-Options"] == "DENY"
        assert cabeceras["Referrer-Policy"] == "same-origin"


def test_no_queda_javascript_dentro_del_html(cliente):
    """La política de seguridad bloquea el JavaScript escrito dentro del HTML: no debe haber."""
    from app.db import agregar_fijo, agregar_movimiento, conectar, guardar_presupuesto
    con = conectar(cliente.application.config["BASE_DE_DATOS"])
    agregar_movimiento(con, ID_CUENTA_DE_PRUEBA, "gasto", 45000, "2026-12-07", "Comida", "")
    agregar_fijo(con, ID_CUENTA_DE_PRUEBA, "Alquiler", "gasto", "Vivienda", 1500000, "2026-12")
    guardar_presupuesto(con, ID_CUENTA_DE_PRUEBA, "Comida", 800000)
    con.close()

    for pagina in ["/?mes=2026-12", "/fijos", "/presupuestos", "/evolucion", "/editar/1", "/fijos/1"]:
        html = cliente.get(pagina).get_data(as_text=True)
        assert not re.search(r"\son[a-z]+=", html), pagina           # onclick=, onsubmit=...
        for script in re.findall(r"<script([^>]*)>", html):
            assert "src=" in script or 'type="application/json"' in script, (pagina, script)


def test_las_confirmaciones_siguen_estando(cliente):
    registrar(cliente)
    html = cliente.get("/?mes=2026-12").get_data(as_text=True)

    # El texto de la pregunta va en el HTML; formularios.js la muestra antes de enviar.
    assert 'data-confirmar="¿Borrar este movimiento? No se puede deshacer."' in html
    assert "/static/formularios.js" in html


# ---------- Pool de conexiones (la app real reutiliza conexiones) ----------

def test_sin_modo_de_pruebas_la_app_usa_un_pool_de_conexiones(base_de_datos):
    app = create_app({"SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False,
                      "BASE_DE_DATOS": base_de_datos})
    pool = app.extensions["pool"]
    try:
        cliente = cliente_con_sesion(app)
        for _ in range(5):
            assert cliente.get("/").status_code == 200

        estado = pool.get_stats()
        assert estado["requests_num"] >= 5                 # cada visita pidió una conexión al pool...
        assert estado["connections_num"] <= 2             # ...pero casi no se abrieron conexiones nuevas
        assert estado["pool_available"] == estado["pool_size"]   # y todas volvieron al pool
    finally:
        pool.close()


def test_en_modo_de_pruebas_no_hay_pool(cliente):
    assert "pool" not in cliente.application.extensions
