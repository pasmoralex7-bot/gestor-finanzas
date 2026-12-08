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
`public/static/vendor/`).
Las dependencias se gestionan con [uv](https://docs.astral.sh/uv/).

## Instalación
1. Instalar [uv](https://docs.astral.sh/uv/getting-started/installation/).
2. Descargar el proyecto:
   ```
   git clone https://github.com/pasmoralex7-bot/gestor-finanzas.git
   cd gestor-finanzas
   ```
   La primera vez que se ejecuta, uv instala Python y las dependencias automáticamente.
3. Crear la base de datos en [Supabase](https://supabase.com/) (plan gratuito):
   - **New project**. En "Advanced configuration" elegir la región más cercana (para
     Paraguay: South America, São Paulo); "Americas" a secas puede quedar en EE. UU.
   - Contraseña de la base: larga y solo con letras y números.
   - Desmarcar "Expose new tables... to the Data API" y marcar "Enable RLS on new tables
     automatically" (la app, además, protege sus tablas al crearlas).
4. En el proyecto: **Connect → Session pooler**, copiar la dirección completa y ponerla en un
   archivo `.env` en la carpeta del proyecto (nunca se sube a git), cambiando
   `[YOUR-PASSWORD]` por la contraseña, **sin los corchetes**:
   ```
   DATABASE_URL=postgresql://postgres.<proyecto>:<contraseña>@<servidor>.pooler.supabase.com:5432/postgres
   ```
   Las tablas se crean solas la primera vez que se enciende la app.

Nota: Supabase pausa los proyectos gratuitos que pasan una semana casi sin uso; se
reactivan desde su panel.

## Uso
- **Windows:** doble clic en `iniciar.bat`. Enciende la app y abre http://127.0.0.1:5000
  en el navegador. Para apagarla, cerrar la ventana negra.
- **Cualquier sistema:**
  ```
  uv run flask --app app run
  ```
  y abrir http://127.0.0.1:5000.

La primera vez, crear una cuenta en "Crear cuenta" (correo y contraseña). Las contraseñas
se guardan cifradas. La app necesita internet (los datos están en Supabase).

Quien venga de la versión con SQLite (`datos/finanzas.sqlite`) puede copiar sus datos una
sola vez con `uv run python -m app.migrar_sqlite` (verifica filas y totales; el archivo
SQLite no se modifica).

Para programar (recarga sola con cada cambio): `uv run flask --app app run --debug`

## Publicarla en internet (Vercel)
La beta funciona en [Vercel](https://vercel.com/) (plan Hobby, gratuito), en la región de
São Paulo (`vercel.json`). La entrada es `wsgi.py`.
1. En Vercel: **Add New → Project**, importar este repositorio de GitHub.
2. Antes de publicar, en **Environment Variables** agregar:
   - `DATABASE_URL`: la dirección de Supabase de **Connect → Transaction pooler**
     (puerto 6543), con la contraseña y sin corchetes.
   - `SECRET_KEY`: una clave larga al azar (distinta de la del `.env`).
   - `CODIGO_INVITACION`: el código que hay que escribir para crear una cuenta.
   Si falta `SECRET_KEY` o `CODIGO_INVITACION`, la app no arranca (a propósito).
3. **Deploy**. Después, cada `git push` publica la nueva versión sola.

Vercel no crea las tablas al arrancar: se crean al abrir la app en la computadora.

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
