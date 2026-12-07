"""Reglas de los movimientos fijos (por ejemplo, el sueldo de cada mes).

Lógica pura, sin base de datos: recibe "hoy" como dato para poder probarla
con cualquier fecha.

Un fijo es un diccionario con: nombre, tipo, categoria, monto,
dia_desde y dia_hasta (los días habituales, por ejemplo del 2 al 5)
y desde_mes ("AAAA-MM": a partir de qué mes se tiene en cuenta).
"""

import calendar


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


def estado_del_mes(fijo, mes, hoy):
    """¿Cómo está un fijo NO registrado en `mes`, mirado desde el día `hoy`?

    - "proximo":  todavía no es su momento (mes futuro, o antes del día habitual)
    - "toca":     estamos dentro de los días habituales
    - "atrasado": ya pasaron los días habituales (o es un mes pasado)
    """
    mes_actual = _mes_de(hoy)
    if mes > mes_actual:
        return "proximo"
    if mes < mes_actual:
        return "atrasado"
    if hoy.day < fijo["dia_desde"]:
        return "proximo"
    if hoy.day <= fijo["dia_hasta"]:
        return "toca"
    return "atrasado"


def fecha_sugerida(fijo, mes, hoy):
    """Fecha que se propone al registrar (el usuario puede cambiarla).

    En el mes actual: hoy. En otro mes: el primer día habitual de ese mes,
    sin pasarse del último día (un "31" en febrero se convierte en el 28 o 29).
    """
    if mes == _mes_de(hoy):
        return hoy.isoformat()
    anio, numero = map(int, mes.split("-"))
    ultimo_dia = calendar.monthrange(anio, numero)[1]
    dia = min(fijo["dia_desde"], ultimo_dia)
    return f"{mes}-{dia:02d}"


def meses_faltantes(fijo, meses_registrados, hoy):
    """Meses (desde el inicio del fijo hasta hoy) en los que falta registrarlo.

    `meses_registrados` es el conjunto de meses "AAAA-MM" en los que ya está.
    El mes actual solo cuenta como faltante si ya pasaron los días habituales.
    """
    faltan = []
    for mes in meses_entre(fijo["desde_mes"], _mes_de(hoy)):
        if mes in meses_registrados:
            continue
        if estado_del_mes(fijo, mes, hoy) == "atrasado":
            faltan.append(mes)
    return faltan
