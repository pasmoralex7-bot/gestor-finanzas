# Gestor de finanzas personales

Aplicación web para registrar ingresos y gastos personales en guaraníes (₲).
Cada persona tiene su cuenta y solo ve sus propios datos, que se guardan en una base de
datos PostgreSQL (en [Supabase](https://supabase.com/)).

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
Python 3.14, Flask, PostgreSQL (psycopg) y pytest. Gráficos con Chart.js (incluido en
`app/static/vendor/`).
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
Los tests usan un PostgreSQL instalado en la propia computadora (nunca la base real):
1. Instalar [PostgreSQL](https://www.postgresql.org/download/) (versión 17) y crear una base
   cuyo nombre termine en `pruebas`, por ejemplo `gestor_pruebas`.
2. En el archivo `.env` (no se sube a git):
   ```
   TEST_DATABASE_URL=postgresql://postgres:CONTRASEÑA@localhost:5432/gestor_pruebas
   ```
3. Ejecutar:
   ```
   uv run pytest
   ```
Por seguridad, los tests no arrancan si esa dirección no es `localhost` o si el nombre de la
base no termina en `pruebas`: borran y crean tablas en cada ejecución.

## Licencia
[MIT](LICENSE)
