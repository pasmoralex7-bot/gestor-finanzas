# Gestor de finanzas personales

## Qué es
Aplicación para registrar mis ingresos y gastos y ver el estado de mis finanzas.
Los requisitos están en `docs/requisitos.md`.

## Decisiones (tomadas el 2026-12-07)
- App web local (se usa en el navegador). Desde la fase 2 del plan de publicación tiene
  cuentas (Flask-Login, `app/cuentas.py`): toda página nueva pide sesión automáticamente.
- Cada cuenta ve solo lo suyo: **toda función de `app/db.py` recibe `id_usuario` y filtra
  por él**; en las rutas se pasa `usuario_actual()`. Una consulta nueva sin ese filtro es un error.
  Una página nueva con un id en la dirección debe sumarse a `intentos_de_beto` en
  `tests/test_aislamiento.py` (un test lo exige).
- Una sola moneda: guaraníes (₲). Se muestran con punto de miles: ₲ 150.000.
- Tecnología: Python 3.14 + Flask (web) + PostgreSQL con psycopg (base de datos) + pytest (tests).
  Desde la fase 3 la base real está en Supabase (`DATABASE_URL` en `.env`); la de los tests es un
  PostgreSQL 17 local (`TEST_DATABASE_URL`, base `gestor_pruebas`). `tests/conftest.py` vacía las
  tablas antes de cada test y se niega a usar una base que no sea localhost/...pruebas.
  `datos/finanzas.sqlite` (ignorado) queda solo como respaldo de la época SQLite (copiado a
  Supabase con `app/migrar_sqlite.py`, una sola vez). Fuera de los tests la app usa un pool de
  conexiones (`crear_pool`). Proyecto Supabase en São Paulo (`sa-east-1`), session pooler.
- Toda tabla nueva debe sumarse a `NOMBRES_DE_TABLAS` en `app/db.py`: así se le activa RLS y
  se le quitan los permisos de la API pública de Supabase (un test lo exige).
- Dependencias gestionadas con `uv` (entorno aislado en `.venv`).
- Seguridad: Flask-WTF (CSRF en todos los formularios POST) y python-dotenv (lee `.env`).
  La clave secreta (`SECRET_KEY`) vive en `.env`, se crea sola si falta y nunca va a git.
- Cabeceras de seguridad con CSP (`app/seguridad.py`): **nada de JavaScript dentro del HTML**
  (ni `<script>` con código ni `onclick`/`onsubmit`); todo va en archivos de `public/static/`.
  Confirmaciones: `data-confirmar="..."`; botón que cierra un desplegable: clase `cancelar`.
- Páginas de error propias en `app/errores.py` (sin detalles internos).
- Chart.js 4.6.3 (gráficos) guardado en `public/static/vendor/` (sin CDN: funciona sin internet).
- Estilos, scripts e iconos en `public/static/` (Vercel sirve `public/` directamente; Flask los
  sirve en la computadora con la misma dirección `/static/...`).
- Beta en internet (fase 4): **Vercel**, región São Paulo (`gru1`, en `vercel.json`), plan Hobby.
  Entrada: `wsgi.py` → `create_app({"PRODUCCION": True})` (`preparar_produccion` en
  `app/seguridad.py`): exige `SECRET_KEY` y `CODIGO_INVITACION` en las variables de Vercel,
  cookies Secure, ProxyFix, sin pool y **sin crear tablas** (una tabla nueva se crea al abrir
  la app en la computadora, que usa la misma base). En Vercel `DATABASE_URL` es el
  *transaction pooler* de Supabase (puerto 6543): por eso psycopg no prepara consultas
  (`OPCIONES_DE_CONEXION` en `db.py`). Cada `git push` a `main` publica una versión nueva.

## Estado
- Fase: Versiones 1-3 completas. Plan de publicación: fases 0-3 ✅ (2026-12-08); fase 4 ✅ (beta en Vercel); fase 5 aprobada, sin empezar (ver `docs/plan-publicacion.md`).
- Plan V1: 1) base del proyecto ✅  2) dinero y base de datos ✅  3) registrar/listar + saldo ✅  4) editar/borrar ✅
- V2: filtros por mes/categoría + resumen ✅ · gráfico de gastos (Chart.js) ✅ · presupuestos con aviso ✅ · exportar CSV ✅
- V3: movimientos fijos con botón "Cobrar sueldo" (elegir fecha y confirmar) y aviso ✅ · Evolución (comparar meses) ✅ · icono de la pestaña ✅

## Diseño
- Todo cambio visual sigue `docs/guia-de-estilo.md` (estilo editorial, acento azul `#316be8`
  solo para acciones, sin sombras, sin negritas, verde/rojo apagados solo para el dinero).

## Bitácora
- `docs/bitacora.md` registra decisiones, avances y errores con su solución.
- Ante un error, buscarlo primero ahí. Al terminar un paso o resolver un error, añadir una entrada al final.

## Grafo del código (graphify)
- `graphify-out/` (ignorado por git) contiene un grafo del proyecto: `graph.json` (datos), `graph.html` (dibujo), `GRAPH_REPORT.md` (informe).
- Para preguntas de estructura (quién llama a qué, qué tests cubren algo, qué toca un cambio grande) consultar primero el grafo; para búsquedas puntuales basta buscar texto.
- El grafo puede estar desactualizado: confirmar en el código antes de fiarse.
- Después de cada commit con cambios de código, actualizarlo con `/graphify . --update`.

## GitHub (repositorio público)
- https://github.com/pasmoralex7-bot/gestor-finanzas (licencia MIT).
- Es público: nunca poner montos, nombres, correos ni datos reales en archivos, tests o commits.
  Los commits usan el correo anónimo de GitHub (configurado en este repositorio).
- Subir cambios después de cada commit: `git push`.

## Comandos
- Ejecutar: `uv run flask --app app run --debug` y abrir http://127.0.0.1:5000
- Tests: `uv run pytest` (~2 min; los de la web entran con una cuenta de prueba: `tests/ayudas.py`)
- Cobertura de los tests: `uv run pytest --cov=app --cov-report=term-missing` (hoy 100 %)
- Plan de publicación (fases, una a la vez y con aprobación): `docs/plan-publicacion.md`

## Reglas del proyecto
- Las cantidades de dinero NUNCA se guardan como números decimales de coma flotante (float). Los guaraníes no tienen céntimos: se guardan como enteros (150000 = ₲ 150.000).
- Las fechas se guardan en formato ISO (AAAA-MM-DD).
- Los datos financieros reales no se suben a git (ver `.gitignore`).
