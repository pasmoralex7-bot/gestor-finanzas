from datetime import date

from app.fijos import meses_entre, meses_faltantes

SUELDO = {
    "id": 1,
    "nombre": "Sueldo",
    "tipo": "ingreso",
    "categoria": "Sueldo",
    "monto": 3000000,
    "desde_mes": "2026-12",
}


def test_meses_entre_incluye_ambos_extremos_y_cruza_de_anio():
    assert meses_entre("2026-11", "2027-02") == ["2026-11", "2026-12", "2027-01", "2027-02"]


def test_meses_entre_un_solo_mes():
    assert meses_entre("2026-12", "2026-12") == ["2026-12"]


def test_meses_entre_al_reves_da_lista_vacia():
    assert meses_entre("2027-01", "2026-12") == []


def test_meses_faltantes_cuenta_meses_pasados_sin_registrar():
    hoy = date(2027, 3, 10)
    registrados = {"2027-01"}

    # Marzo (el mes actual) no cuenta: todavía hay tiempo de pulsar "Cobrar".
    assert meses_faltantes(SUELDO, registrados, hoy) == ["2026-12", "2027-02"]


def test_el_mes_actual_nunca_falta_aunque_sea_fin_de_mes():
    hoy = date(2027, 1, 31)
    assert meses_faltantes(SUELDO, {"2026-12"}, hoy) == []


def test_no_reclama_meses_anteriores_al_inicio_del_fijo():
    assert meses_faltantes(SUELDO, set(), date(2026, 12, 3)) == []
