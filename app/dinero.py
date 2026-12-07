"""Manejo de importes en guaraníes.

Los guaraníes no tienen céntimos, así que todo importe es un número ENTERO
(150000 = ₲ 150.000). Nunca se usan floats: pueden dar errores de redondeo.
"""

import re

# Un número sin puntos ("150000") o con puntos de miles bien puestos ("1.250.000").
_FORMATO_VALIDO = re.compile(r"\d+|\d{1,3}(\.\d{3})+")


def leer_monto(texto):
    """Convierte lo que escribe el usuario ("₲ 150.000") en un entero (150000).

    Lanza ValueError si el texto no es un importe válido mayor que cero.
    """
    limpio = texto.strip()

    # Quitar el símbolo o la abreviatura de la moneda, si están.
    for prefijo in ("₲", "Gs.", "Gs"):
        if limpio.startswith(prefijo):
            limpio = limpio[len(prefijo):].strip()
            break

    if not _FORMATO_VALIDO.fullmatch(limpio):
        raise ValueError(f"Importe no válido: {texto!r}. Ejemplo correcto: 150.000")

    monto = int(limpio.replace(".", ""))
    if monto <= 0:
        raise ValueError("El importe debe ser mayor que cero.")
    return monto


def separar_miles(monto):
    """Pone puntos de miles a un entero, sin símbolo: 150000 → "150.000"."""
    # f"{n:,}" pone comas de miles (150,000); las cambiamos por puntos.
    return f"{monto:,}".replace(",", ".")


def formatear_monto(monto):
    """Convierte un entero (150000) en texto para mostrar ("₲ 150.000")."""
    signo = "-" if monto < 0 else ""
    return f"{signo}₲ {separar_miles(abs(monto))}"
