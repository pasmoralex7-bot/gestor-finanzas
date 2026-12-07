"""Reglas de los movimientos fijos (por ejemplo, el sueldo de cada mes).

Lógica pura, sin base de datos: recibe "hoy" como dato para poder probarla
con cualquier fecha.

Un fijo es un diccionario con: nombre, tipo, categoria, monto
y desde_mes ("AAAA-MM": a partir de qué mes se tiene en cuenta).
Cada mes se registra con el botón "Cobrar" (o "Pagar") de la página principal.
"""


def _mes_de(fecha):
    """date(2026, 12, 7) → "2026-12" """
    return fecha.strftime("%Y-%m")


def meses_entre(desde, hasta):
    """Lista de meses "AAAA-MM" desde `desde` hasta `hasta`, ambos incluidos."""
    anio, mes = map(int, desde.split("-"))
    meses = []
    while f"{anio:04d}-{mes:02d}" <= hasta:  # los textos AAAA-MM se ordenan bien
        meses.append(f"{anio:04d}-{mes:02d}")
        mes += 1
        if mes == 13:
            anio, mes = anio + 1, 1
    return meses


def mes_anterior(mes):
    """ "2027-01" → "2026-12" """
    anio, numero = map(int, mes.split("-"))
    if numero == 1:
        return f"{anio - 1:04d}-12"
    return f"{anio:04d}-{numero - 1:02d}"


def meses_faltantes(fijo, meses_registrados, hoy):
    """Meses ya terminados (desde el inicio del fijo) en los que no se registró.

    `meses_registrados` es el conjunto de meses "AAAA-MM" en los que ya está.
    El mes actual nunca falta: todavía se puede pulsar el botón "Cobrar".
    """
    meses = meses_entre(fijo["desde_mes"], mes_anterior(_mes_de(hoy)))
    return [mes for mes in meses if mes not in meses_registrados]
