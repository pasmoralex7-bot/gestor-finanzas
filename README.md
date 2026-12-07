# Gestor de finanzas personales

Aplicación web local para registrar ingresos y gastos personales en guaraníes (₲).

- Requisitos: [docs/requisitos.md](docs/requisitos.md)
- Bitácora (decisiones, avances y errores): [docs/bitacora.md](docs/bitacora.md)
- Estado: Versiones 1 y 2 completas.
  - V1: registrar, listar, editar y borrar movimientos; saldo total.
  - V2: filtros por mes y categoría con resumen de ingresos, gastos y balance,
  un gráfico de gastos por categoría y presupuestos mensuales con aviso al superarlos
    y exportación a CSV (se abre con Excel).
  - V3 (en curso): movimientos fijos, como el sueldo, con un botón "Cobrar" para registrarlos cada mes,
    y página Evolución para comparar meses.

## Tecnología
Python 3.14, Flask, SQLite y pytest. Gráficos con Chart.js (incluido en `app/static/vendor/`). Las dependencias se gestionan con [uv](https://docs.astral.sh/uv/).

## Uso
```
uv run flask --app app run --debug
```
Luego abrir http://127.0.0.1:5000 en el navegador.

## Tests
```
uv run pytest
```
