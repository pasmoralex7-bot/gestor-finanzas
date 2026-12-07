"""Evolución: comparar los ingresos, gastos y ahorro de varios meses.

Lógica pura, sin base de datos (los totales llegan ya calculados),
así se puede probar con cualquier dato y cualquier fecha.
"""


def ultimos_meses(hoy, cantidad):
    """Los últimos `cantidad` meses ("AAAA-MM") terminando en el de `hoy`, del más viejo al actual."""
    anio, mes = hoy.year, hoy.month
    meses = []
    for _ in range(cantidad):
        meses.append(f"{anio:04d}-{mes:02d}")
        mes -= 1
        if mes == 0:
            anio, mes = anio - 1, 12
    return list(reversed(meses))


def porcentaje_ahorro(ingresos, balance):
    """Qué parte de lo que entró quedó sin gastar, en % entero (sin decimales).

    Sin ingresos devuelve None: no se puede calcular (sería dividir por cero).
    Se corta hacia cero, así 33,3 % y -33,3 % quedan como 33 y -33.
    """
    if ingresos == 0:
        return None
    porcentaje = abs(balance) * 100 // ingresos
    return porcentaje if balance >= 0 else -porcentaje


def armar_filas(totales, meses):
    """Una fila por mes (en el orden de `meses`), con cero en los meses sin datos."""
    filas = []
    for mes in meses:
        datos = totales.get(mes, {"ingresos": 0, "gastos": 0})
        balance = datos["ingresos"] - datos["gastos"]
        filas.append({
            "mes": mes,
            "ingresos": datos["ingresos"],
            "gastos": datos["gastos"],
            "balance": balance,
            "ahorro": porcentaje_ahorro(datos["ingresos"], balance),
            "con_datos": mes in totales,
        })
    return filas


def promedio(filas):
    """Promedio mensual, contando solo los meses con movimientos.

    Los meses vacíos (por ejemplo, antes de empezar a usar la app) bajarían
    el promedio sin motivo. Sin ningún mes con datos devuelve None.
    """
    con_datos = [fila for fila in filas if fila["con_datos"]]
    if not con_datos:
        return None
    cantidad = len(con_datos)
    # División entera (//): los guaraníes no tienen decimales.
    ingresos = sum(fila["ingresos"] for fila in con_datos) // cantidad
    gastos = sum(fila["gastos"] for fila in con_datos) // cantidad
    balance = ingresos - gastos
    return {
        "ingresos": ingresos,
        "gastos": gastos,
        "balance": balance,
        "ahorro": porcentaje_ahorro(ingresos, balance),
    }
