# Gestor de finanzas personales

Aplicación web local para registrar ingresos y gastos personales en guaraníes (₲).

- Requisitos: [docs/requisitos.md](docs/requisitos.md)
- Bitácora (decisiones, avances y errores): [docs/bitacora.md](docs/bitacora.md)
- Estado: desarrollo de la Versión 1.

## Tecnología
Python 3.14, Flask, SQLite y pytest. Las dependencias se gestionan con [uv](https://docs.astral.sh/uv/).

## Uso
```
uv run flask --app app run --debug
```
Luego abrir http://127.0.0.1:5000 en el navegador.

## Tests
```
uv run pytest
```
