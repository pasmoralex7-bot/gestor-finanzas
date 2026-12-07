"""Reglas de los presupuestos: ¿voy bien, estoy cerca del límite o me pasé?

Lógica pura (sin base de datos), así se prueba fácil. Solo enteros: nada de floats.
"""

# A partir de este porcentaje del presupuesto se avisa "Cerca del límite".
UMBRAL_CERCA = 80


def evaluar(categoria, presupuesto, gastado):
    """Compara lo gastado con el presupuesto de una categoría.

    Devuelve un diccionario con:
    - restante: lo que queda (negativo = cuánto te pasaste)
    - porcentaje: cuánto del presupuesto se gastó (entero, redondeado hacia abajo)
    - estado: "bien", "cerca" o "superado"
    """
    # // es la división entera: 639999 * 100 // 800000 = 79 (sin decimales).
    porcentaje = gastado * 100 // presupuesto

    if gastado > presupuesto:
        estado = "superado"
    elif porcentaje >= UMBRAL_CERCA:
        estado = "cerca"
    else:
        estado = "bien"

    return {
        "categoria": categoria,
        "presupuesto": presupuesto,
        "gastado": gastado,
        "restante": presupuesto - gastado,
        "porcentaje": porcentaje,
        "estado": estado,
    }
