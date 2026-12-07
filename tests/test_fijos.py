from datetime import date

import pytest

from app.fijos import estado_del_mes, fecha_sugerida, meses_entre, meses_faltantes

SUELDO = {
    "id": 1,
    "nombre": "Sueldo",
    "tipo": "ingreso",
    "categoria": "Sueldo",
    "monto": 3000000,
    "dia_desde": 2,
    "dia_hasta": 5,
    "desde_mes": "2026-12",
}


def test_meses_entre_incluye_ambos_extremos_y_cruza_de_anio():
    assert meses_entre("2026-11", "2027-02") == ["2026-11", "2026-12", "2027-01", "2027-02"]


def test_meses_entre_un_solo_mes():
    assert meses_entre("2026-12", "2026-12") == ["2026-12"]


def test_meses_entre_al_reves_da_lista_vacia():
    assert meses_entre("2027-01", "2026-12") == []


@pytest.mark.parametrize(
    "mes, hoy, esperado",
    [
        ("2026-12", date(2026, 12, 1), "proximo"),   # antes del día 2
        ("2026-12", date(2026, 12, 2), "toca"),      # del 2 al 5
        ("2026-12", date(2026, 12, 5), "toca"),
        ("2026-12", date(2026, 12, 6), "atrasado"),  # después del 5
        ("2026-11", date(2026, 12, 1), "atrasado"),  # un mes pasado sin registrar
        ("2027-01", date(2026, 12, 20), "proximo"),  # un mes futuro
    ],
)
def test_estado_del_mes(mes, hoy, esperado):
    assert estado_del_mes(SUELDO, mes, hoy) == esperado


def test_fecha_sugerida_en_el_mes_actual_es_hoy():
    assert fecha_sugerida(SUELDO, "2026-12", date(2026, 12, 7)) == "2026-12-07"


def test_fecha_sugerida_en_otro_mes_es_el_primer_dia_habitual():
    assert fecha_sugerida(SUELDO, "2027-01", date(2026, 12, 7)) == "2027-01-02"


def test_fecha_sugerida_no_se_sale_del_mes():
    # Un fijo "el 31" en febrero → último día de febrero.
    fin_de_mes = dict(SUELDO, dia_desde=31, dia_hasta=31)
    assert fecha_sugerida(fin_de_mes, "2027-02", date(2026, 12, 7)) == "2027-02-28"


def test_meses_faltantes_cuenta_meses_pasados_sin_registrar():
    hoy = date(2027, 3, 10)  # marzo, ya pasado el día 5
    registrados = {"2027-01"}

    assert meses_faltantes(SUELDO, registrados, hoy) == ["2026-12", "2027-02", "2027-03"]


def test_el_mes_actual_no_falta_todavia_si_no_paso_el_dia_5():
    hoy = date(2027, 3, 4)
    registrados = {"2026-12", "2027-01", "2027-02"}

    assert meses_faltantes(SUELDO, registrados, hoy) == []


def test_no_reclama_meses_anteriores_al_inicio_del_fijo():
    hoy = date(2026, 12, 3)
    assert meses_faltantes(SUELDO, set(), hoy) == []
