"""Exportar movimientos a un archivo CSV que Excel abre directamente.

Usa el módulo `csv`, que viene incluido en Python (nada que instalar).
"""

import csv
import io

COLUMNAS = ["Fecha", "Tipo", "Categoría", "Descripción", "Monto"]

# Si un texto empieza por uno de estos caracteres, Excel puede tomarlo como fórmula
# (por ejemplo "=SUMA(...)"). Es lo que se llama "inyección CSV".
_INICIO_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def proteger(texto):
    """Antepone un apóstrofo a textos que Excel tomaría como fórmula.

    El apóstrofo le dice a Excel "esto es texto": no se ejecuta nada.
    """
    if texto.startswith(_INICIO_DE_FORMULA):
        return "'" + texto
    return texto


def generar_csv(movimientos):
    """Convierte una lista de movimientos en el texto de un archivo CSV.

    - Separador ";": Excel en español usa la coma para los decimales.
    - Monto como entero con signo (gastos en negativo), sin "₲" ni puntos:
      así Excel lo trata como número y se puede sumar.
    - Empieza con la marca BOM ("\\ufeff") para que Excel reconozca UTF-8
      y muestre bien las tildes, la ñ y el ₲.
    """
    salida = io.StringIO()  # un "archivo" en memoria
    escritor = csv.writer(salida, delimiter=";", lineterminator="\r\n")

    escritor.writerow(COLUMNAS)
    for m in movimientos:
        monto = m["monto"] if m["tipo"] == "ingreso" else -m["monto"]
        escritor.writerow([
            m["fecha"],
            m["tipo"],
            proteger(m["categoria"]),
            proteger(m["descripcion"]),
            monto,
        ])

    return "﻿" + salida.getvalue()
