from app.exportar import generar_csv


def movimiento(**cambios):
    datos = {
        "id": 1,
        "tipo": "gasto",
        "monto": 45000,
        "fecha": "2026-12-02",
        "categoria": "Comida",
        "descripcion": "Almuerzo",
    }
    datos.update(cambios)
    return datos


def lineas(texto):
    """Quita la marca BOM del principio y separa las líneas."""
    return texto.removeprefix("﻿").split("\r\n")


def test_empieza_con_bom_para_que_excel_lea_bien_las_tildes():
    assert generar_csv([]).startswith("﻿")


def test_sin_movimientos_solo_tiene_la_cabecera():
    assert lineas(generar_csv([])) == ["Fecha;Tipo;Categoría;Descripción;Monto", ""]


def test_gastos_en_negativo_e_ingresos_en_positivo():
    texto = generar_csv([
        movimiento(),
        movimiento(tipo="ingreso", monto=5000000, categoria="Sueldo", descripcion="Diciembre"),
    ])

    assert lineas(texto)[1:] == [
        "2026-12-02;gasto;Comida;Almuerzo;-45000",
        "2026-12-02;ingreso;Sueldo;Diciembre;5000000",
        "",
    ]


def test_conserva_tildes_y_enie():
    texto = generar_csv([movimiento(categoria="Educación", descripcion="Cuaderno de año")])

    assert "Educación;Cuaderno de año" in texto


def test_un_punto_y_coma_en_el_texto_no_rompe_las_columnas():
    texto = generar_csv([movimiento(descripcion="Pan; leche")])

    # El módulo csv lo pone entre comillas: Excel lo lee como un solo campo.
    assert lineas(texto)[1] == '2026-12-02;gasto;Comida;"Pan; leche";-45000'


def test_protege_textos_que_excel_tomaria_como_formulas():
    texto = generar_csv([
        movimiento(descripcion="=SUMA(A1:A9)"),
        movimiento(descripcion="+595 981 000"),
        movimiento(descripcion="-descuento"),
        movimiento(descripcion="@alguien"),
        movimiento(categoria="=Comida"),
    ])

    filas = lineas(texto)
    assert filas[1].endswith(";'=SUMA(A1:A9);-45000")
    assert ";'+595 981 000;" in filas[2]
    assert ";'-descuento;" in filas[3]
    assert ";'@alguien;" in filas[4]
    assert ";'=Comida;" in filas[5]
