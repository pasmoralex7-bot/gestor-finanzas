import pytest

from app.presupuestos import evaluar


@pytest.mark.parametrize(
    "gastado, estado, porcentaje, restante",
    [
        (0, "bien", 0, 800000),
        (400000, "bien", 50, 400000),
        (639999, "bien", 79, 160001),
        (640000, "cerca", 80, 160000),      # 80 % justo: ya es "cerca"
        (800000, "cerca", 100, 0),          # gastar exactamente el límite no es pasarse
        (845000, "superado", 105, -45000),  # restante negativo = cuánto te pasaste
    ],
)
def test_evaluar(gastado, estado, porcentaje, restante):
    resultado = evaluar("Comida", presupuesto=800000, gastado=gastado)

    assert resultado == {
        "categoria": "Comida",
        "presupuesto": 800000,
        "gastado": gastado,
        "restante": restante,
        "porcentaje": porcentaje,
        "estado": estado,
    }


def test_evaluar_usa_solo_enteros():
    # Regla del proyecto: nada de floats con dinero (ni siquiera en el porcentaje).
    resultado = evaluar("Ocio", presupuesto=300000, gastado=100000)

    assert resultado["porcentaje"] == 33
    assert all(type(v) is int for k, v in resultado.items() if k not in ("categoria", "estado"))
