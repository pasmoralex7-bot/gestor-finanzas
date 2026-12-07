# Gestor de finanzas personales

Aplicación web local para registrar ingresos y gastos personales en guaraníes (₲).

- Requisitos: [docs/requisitos.md](docs/requisitos.md)
- Bitácora (decisiones, avances y errores): [docs/bitacora.md](docs/bitacora.md)
- Estado: Versión 1 completa (registrar, listar, editar y borrar movimientos; saldo total).
  Versión 2 en curso: ya hay filtros por mes y categoría con resumen de ingresos, gastos y balance,
  un gráfico de gastos por categoría y presupuestos mensuales con aviso al superarlos.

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
