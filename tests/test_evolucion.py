from datetime import date

import pytest

from app.evolucion import armar_filas, porcentaje_ahorro, promedio, ultimos_meses


def test_ultimos_meses_termina_en_el_mes_actual():
    assert ultimos_meses(date(2026, 12, 7), 3) == ["2026-10", "2026-11", "2026-12"]


def test_ultimos_meses_cruza_el_anio():
    assert ultimos_meses(date(2027, 2, 1), 4) == ["2026-11", "2026-12", "2027-01", "2027-02"]


def test_ultimos_meses_doce():
    meses = ultimos_meses(date(2026, 12, 31), 12)
    assert len(meses) == 12
    assert meses[0] == "2026-01"
    assert meses[-1] == "2026-12"


@pytest.mark.parametrize(
    "ingresos, balance, esperado",
    [
        (1_000_000, 250_000, 25),
        (3, 1, 33),           # se redondea hacia abajo, sin decimales
        (1_000_000, -150_000, -15),
        (3, -1, -33),         # negativo: hacia cero, igual que el positivo
        (0, -50_000, None),   # sin ingresos no hay porcentaje que calcular
    ],
)
def test_porcentaje_ahorro(ingresos, balance, esperado):
    assert porcentaje_ahorro(ingresos, balance) == esperado


def test_armar_filas_completa_los_meses_sin_datos_con_cero():
    totales = {"2026-12": {"ingresos": 3_000_000, "gastos": 1_000_000}}

    filas = armar_filas(totales, ["2026-11", "2026-12"])

    assert filas == [
        {"mes": "2026-11", "ingresos": 0, "gastos": 0, "balance": 0,
         "ahorro": None, "con_datos": False},
        {"mes": "2026-12", "ingresos": 3_000_000, "gastos": 1_000_000, "balance": 2_000_000,
         "ahorro": 66, "con_datos": True},
    ]


def test_promedio_solo_cuenta_los_meses_con_movimientos():
    filas = armar_filas(
        {
            "2026-10": {"ingresos": 1_000_000, "gastos": 600_000},
            "2026-12": {"ingresos": 2_000_000, "gastos": 1_000_000},
        },
        ["2026-10", "2026-11", "2026-12"],  # noviembre vacío: no cuenta
    )

    assert promedio(filas) == {
        "ingresos": 1_500_000, "gastos": 800_000, "balance": 700_000, "ahorro": 46,
    }


def test_promedio_sin_movimientos_es_none():
    assert promedio(armar_filas({}, ["2026-12"])) is None


def test_promedio_usa_enteros():
    filas = armar_filas(
        {"2026-11": {"ingresos": 0, "gastos": 1}, "2026-12": {"ingresos": 0, "gastos": 2}},
        ["2026-11", "2026-12"],
    )
    resultado = promedio(filas)
    assert resultado["gastos"] == 1          # 3 // 2, nunca 1.5
    assert isinstance(resultado["gastos"], int)
