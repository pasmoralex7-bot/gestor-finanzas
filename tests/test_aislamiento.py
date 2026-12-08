"""Aislamiento entre cuentas, probado desde las páginas (como lo usaría una persona).

Ana y Beto usan la misma app. Ana guarda sus cosas; Beto intenta verlas, cambiarlas,
borrarlas o cobrarlas escribiendo las direcciones a mano. Nada de eso debe funcionar,
y los datos de Ana deben quedar exactamente igual. (Todos los datos son inventados.)
"""

from contextlib import closing
from datetime import date

import pytest

from app import create_app
from app.db import conectar, listar_fijos, listar_movimientos, listar_presupuestos
from tests.ayudas import cliente_con_sesion

CONFIG = {"TESTING": True, "SECRET_KEY": "clave-de-pruebas", "WTF_CSRF_ENABLED": False,
          "HOY": date(2026, 12, 15)}

# Textos y montos que solo usa Ana: si aparecen en una página de Beto, hay una fuga.
MARCA_DE_ANA = "Secreto-de-Ana"
MONTO_DE_ANA = "777.777"


@pytest.fixture
def app(tmp_path):
    return create_app({**CONFIG, "BASE_DE_DATOS": tmp_path / "prueba.sqlite"})


@pytest.fixture
def ana(app):
    """Ana entra (cuenta 1) y guarda un movimiento, un fijo, un sueldo y un presupuesto."""
    cliente = cliente_con_sesion(app, correo="ana@ejemplo.com")
    cliente.post("/nuevo", data={"tipo": "gasto", "monto": MONTO_DE_ANA, "fecha": "2026-12-05",
                                 "categoria": MARCA_DE_ANA, "descripcion": MARCA_DE_ANA})
    cliente.post("/fijos", data={"nombre": MARCA_DE_ANA, "tipo": "gasto", "categoria": MARCA_DE_ANA,
                                 "monto": MONTO_DE_ANA, "desde_mes": "2026-11"})
    cliente.post("/salario", data={"monto": MONTO_DE_ANA})
    cliente.post("/presupuestos", data={"categoria": MARCA_DE_ANA, "monto": MONTO_DE_ANA})
    return cliente


@pytest.fixture
def beto(app, ana):
    """Beto entra con su propia cuenta (cuenta 2), después de que Ana guardó todo."""
    return cliente_con_sesion(app, correo="beto@ejemplo.com")


def datos_de_ana(app):
    """Todo lo que Ana tiene guardado, para comprobar que nada cambió."""
    with closing(conectar(app.config["BASE_DE_DATOS"])) as con:
        return {
            "movimientos": listar_movimientos(con, 1),
            "fijos": listar_fijos(con, 1),
            "presupuestos": listar_presupuestos(con, 1),
        }


def ids_de_ana(app):
    datos = datos_de_ana(app)
    return datos["movimientos"][0]["id"], datos["fijos"][0]["id"]


def test_ana_tiene_sus_datos(app, ana):
    datos = datos_de_ana(app)

    assert len(datos["movimientos"]) == 1
    assert {f["nombre"] for f in datos["fijos"]} == {MARCA_DE_ANA, "Sueldo"}
    assert datos["presupuestos"] == [{"categoria": MARCA_DE_ANA, "monto": 777777}]


# ---------- Beto no ve nada de Ana ----------

@pytest.mark.parametrize("direccion", [
    "/", "/?mes=2026-12",
    "/fijos", "/presupuestos", "/evolucion", "/evolucion?meses=12", "/exportar.csv",
])
def test_beto_no_ve_nada_de_ana(beto, direccion):
    respuesta = beto.get(direccion)

    texto = respuesta.get_data(as_text=True)
    assert respuesta.status_code == 200
    assert MARCA_DE_ANA not in texto           # ni su categoría, ni su descripción, ni su fijo
    assert MONTO_DE_ANA not in texto           # ni sus montos (saldo, resumen, gráficos...)


def test_beto_filtrando_por_la_categoria_de_ana_no_encuentra_nada(beto):
    # El título repite lo que Beto escribió en el filtro (es su propio texto), pero ni un dato de Ana.
    html = beto.get(f"/?mes=2026-12&categoria={MARCA_DE_ANA}").get_data(as_text=True)

    assert MONTO_DE_ANA not in html
    assert "<tbody>" not in html                 # ninguna tabla de movimientos


def test_beto_empieza_sin_salario_aunque_ana_tenga(beto):
    html = beto.get("/").get_data(as_text=True)

    assert "Registrar salario" in html
    assert "Cobrar sueldo" not in html


# ---------- Beto no puede tocar nada de Ana (escribiendo las direcciones a mano) ----------

def intentos_de_beto(id_movimiento, id_fijo):
    """(método, dirección, datos del formulario) de cada cosa que Beto intenta hacer."""
    movimiento = {"tipo": "ingreso", "monto": "1", "fecha": "2026-12-05",
                  "categoria": "Cambiado", "descripcion": "Cambiado"}
    fijo = {"nombre": "Cambiado", "tipo": "ingreso", "categoria": "Cambiado",
            "monto": "1", "desde_mes": "2026-11"}
    return [
        ("get", f"/editar/{id_movimiento}", None),
        ("post", f"/editar/{id_movimiento}", movimiento),
        ("post", f"/borrar/{id_movimiento}", {}),
        ("get", f"/fijos/{id_fijo}", None),
        ("post", f"/fijos/{id_fijo}", fijo),
        ("post", f"/fijos/{id_fijo}/borrar", {}),
        ("post", f"/fijos/{id_fijo}/registrar", {"fecha": "2026-12-01"}),
        ("post", "/presupuestos/borrar", {"categoria": MARCA_DE_ANA}),
    ]


def test_beto_no_puede_ver_cambiar_borrar_ni_cobrar_lo_de_ana(app, beto):
    antes = datos_de_ana(app)
    id_movimiento, id_fijo = ids_de_ana(app)

    for metodo, direccion, datos in intentos_de_beto(id_movimiento, id_fijo):
        respuesta = getattr(beto, metodo)(direccion, data=datos)
        # 404 = "no encontrada": para Beto, lo de Ana es como si no existiera.
        assert respuesta.status_code == 404, (metodo, direccion)
        assert MARCA_DE_ANA not in respuesta.get_data(as_text=True), (metodo, direccion)

    assert datos_de_ana(app) == antes          # nada de Ana cambió
    with closing(conectar(app.config["BASE_DE_DATOS"])) as con:
        assert listar_movimientos(con, 2) == []   # cobrar el fijo de Ana no le sumó nada a Beto


def test_lo_que_guarda_beto_no_le_llega_a_ana(app, ana, beto):
    beto.post("/nuevo", data={"tipo": "gasto", "monto": "1.000", "fecha": "2026-12-05",
                              "categoria": "Cosas-de-Beto", "descripcion": ""})
    beto.post("/presupuestos", data={"categoria": MARCA_DE_ANA, "monto": "5.000"})

    html = ana.get("/?mes=2026-12").get_data(as_text=True)
    assert "Cosas-de-Beto" not in html
    assert datos_de_ana(app)["presupuestos"] == [{"categoria": MARCA_DE_ANA, "monto": 777777}]


def test_salir_y_entrar_con_otra_cuenta_no_deja_restos(app, ana):
    # Mismo navegador: Ana sale y entra Beto. No debe quedar nada de Ana a la vista.
    ana.post("/salir")
    beto = cliente_con_sesion(app, correo="beto@ejemplo.com")

    assert MARCA_DE_ANA not in beto.get("/").get_data(as_text=True)


# ---------- Ninguna página con id queda sin probar ----------

def test_toda_pagina_con_id_esta_en_los_intentos_de_beto(app):
    # Si alguien agrega una página nueva como /algo/<id>, este test falla hasta que se
    # agregue a intentos_de_beto. Así nadie se olvida de probar que esté aislada.
    probadas = {(metodo.upper(), direccion.replace("/7", "/<id>"))
                for metodo, direccion, _ in intentos_de_beto(7, 7)}
    existentes = set()
    for regla in app.url_map.iter_rules():
        if regla.arguments - {"filename"}:              # páginas con un id en la dirección
            ruta = regla.rule.replace("<int:id_movimiento>", "<id>").replace("<int:id_fijo>", "<id>")
            for metodo in regla.methods - {"HEAD", "OPTIONS"}:
                existentes.add((metodo, ruta))

    assert existentes <= probadas, existentes - probadas
