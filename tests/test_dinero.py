import pytest

from app.dinero import formatear_monto, leer_monto, separar_miles


# --- leer_monto: convierte lo que escribe el usuario en un número entero ---

@pytest.mark.parametrize(
    "texto, esperado",
    [
        ("150000", 150000),
        ("150.000", 150000),        # punto de miles, como se escribe en Paraguay
        ("1.250.000", 1250000),
        ("  75.500 ", 75500),       # espacios alrededor
        ("₲ 20.000", 20000),        # con el símbolo de la moneda
        ("Gs. 20.000", 20000),      # abreviatura habitual
    ],
)
def test_leer_monto_valido(texto, esperado):
    assert leer_monto(texto) == esperado


@pytest.mark.parametrize(
    "texto",
    [
        "",           # vacío
        "abc",        # no es un número
        "150,50",     # los guaraníes no tienen decimales
        "-5000",      # negativo: si es gasto se elige "gasto", no se pone el signo
        "0",          # un movimiento de 0 no tiene sentido
        "1.50.000",   # puntos de miles mal puestos
    ],
)
def test_leer_monto_invalido(texto):
    with pytest.raises(ValueError):
        leer_monto(texto)


# --- formatear_monto: convierte el entero en texto para mostrar ---

@pytest.mark.parametrize(
    "monto, esperado",
    [
        (0, "₲ 0"),
        (500, "₲ 500"),
        (150000, "₲ 150.000"),
        (1250000, "₲ 1.250.000"),
        (-75500, "-₲ 75.500"),     # el saldo puede ser negativo
    ],
)
def test_formatear_monto(monto, esperado):
    assert formatear_monto(monto) == esperado


# --- separar_miles: el número con puntos, sin símbolo (para rellenar formularios) ---

@pytest.mark.parametrize(
    "monto, esperado",
    [(500, "500"), (45000, "45.000"), (1250000, "1.250.000")],
)
def test_separar_miles(monto, esperado):
    assert separar_miles(monto) == esperado
    assert leer_monto(esperado) == monto  # lo que se muestra se puede volver a leer
