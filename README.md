# Gestor de finanzas personales

Aplicación web local para registrar ingresos y gastos personales en guaraníes (₲).
Funciona en tu computadora: tus datos se guardan en un archivo propio (`datos/`) y nunca salen de ella.

## Qué hace
- Registrar, editar y borrar ingresos y gastos; saldo total.
- Filtros por mes y categoría, con resumen de ingresos, gastos y balance.
- Gráfico de gastos por categoría y presupuestos mensuales con aviso al superarlos.
- Exportación a CSV (se abre con Excel).
- Salario fijo: la primera vez se registra el monto ("Registrar salario"); después, cada mes,
  el botón "Cobrar sueldo" lo suma con la fecha elegida (una vez por mes, con confirmación).
- Página Evolución: ingresos, gastos y % de ahorro de los últimos 6 o 12 meses.

Más detalle: [requisitos](docs/requisitos.md) · [bitácora de desarrollo](docs/bitacora.md)
(decisiones, avances y errores, paso a paso).

## Tecnología
Python 3.14, Flask, SQLite y pytest. Gráficos con Chart.js (incluido en `app/static/vendor/`).
Las dependencias se gestionan con [uv](https://docs.astral.sh/uv/).

## Instalación
1. Instalar [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Descargar el proyecto:
   ```
   git clone https://github.com/pasmoralex7-bot/gestor-finanzas.git
   cd gestor-finanzas
   ```
   La primera vez que se ejecuta, uv instala Python y las dependencias automáticamente.

## Uso
- **Windows:** doble clic en `iniciar.bat`. Enciende la app y abre http://127.0.0.1:5000
  en el navegador. Para apagarla, cerrar la ventana negra.
- **Cualquier sistema:**
  ```
  uv run flask --app app run
  ```
  y abrir http://127.0.0.1:5000.

La primera vez, crear una cuenta en "Crear cuenta" (correo y contraseña). Las contraseñas
se guardan cifradas.

Para programar (recarga sola con cada cambio): `uv run flask --app app run --debug`

## Tests
```
uv run pytest
```

## Licencia
[MIT](LICENSE)
