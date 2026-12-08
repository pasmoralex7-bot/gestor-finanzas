# Plan de publicación

Objetivo: que otras personas puedan usar la app, cada una con sus propios datos.
Es un proyecto de aprendizaje: los testers reportan errores y la app se pule paso a paso.

**Reglas del plan**
- Sin cambios bruscos: cada fase es pequeña, con tests, commit y `git push`, y la app
  sigue funcionando entre una fase y otra.
- Antes de empezar cada fase, se pide la aprobación del usuario.
- El repositorio es público: nunca datos reales, claves ni contraseñas en git.

## Revisión inicial de seguridad (2026-12-07, solo lectura)
- `pip-audit`: sin vulnerabilidades conocidas en las dependencias.
- Bandit: 3 avisos B608 ("posible inyección SQL") en `app/db.py`. Son **falsas alarmas**: el
  texto `WHERE` lo arma `_condiciones()` con partes fijas, y los valores van aparte con `?`.
- Plantillas: no usan `|safe`, `Markup` ni desactivan el escape automático (protegidas contra XSS).
- Falta: usuarios con inicio de sesión (lo más grave), protección CSRF en los formularios,
  `SECRET_KEY` y una configuración de producción con el modo debug apagado.

## Próximo paso (al retomar)
Fase 4 aprobada (2026-12-08) con **Vercel** (Hobby, región São Paulo `gru1`), en vez de un
servidor con gunicorn. Pasos:
1. ✅ Preparar la app (`wsgi.py`, `vercel.json`, modo PRODUCCION, HSTS, `public/static`,
   código de invitación, consultas no preparadas para el transaction pooler).
2. ✅ Cuenta de Vercel, repositorio importado y variables cargadas
   (`DATABASE_URL` del transaction pooler, `SECRET_KEY`, `CODIGO_INVITACION`).
   Publicada en https://gestor-finanzas-dusky.vercel.app
3. ✅ Comprobado (tiempos y cabeceras). Falta que el usuario la pruebe desde el celular.
4. Testers con datos inventados; errores en GitHub Issues (plantilla).

## Fases

| Fase | Qué se hace | Estado |
|---|---|---|
| 0. Red de seguridad | Medir la cobertura de los tests (pytest-cov). Activar en GitHub las alertas de Dependabot, el escaneo de secretos (con bloqueo al subir) y CodeQL. | ✅ Hecha (cobertura 100 %, 217 tests) |
| 1. Blindaje | `SECRET_KEY` desde un `.env` (fuera de git), CSRF con Flask-WTF, cabeceras de seguridad, páginas de error genéricas, debug apagado en producción. Documentar los falsos positivos de Bandit. | ✅ Hecha (236 tests, cobertura 100 %, Bandit y pip-audit limpios) |
| 2. Usuarios | Registro e inicio de sesión (Flask-Login, contraseñas cifradas). `usuario_id` en movimientos, presupuestos y fijos; cada consulta filtrada por usuario; tests que prueben que A no puede ver ni cambiar los datos de B. Los datos reales actuales pasan a la cuenta del dueño. | ✅ Hecha (289 tests, cobertura 100 %; aislamiento probado en `tests/test_aislamiento.py`) |
| 3. Base de datos en producción | Decidir entre SQLite en el servidor y Supabase/PostgreSQL. `db.py` está aislado, así que el cambio queda contenido. En PostgreSQL, los montos en `BIGINT`. | ✅ Hecha: Supabase (São Paulo), RLS + sin permisos de la API, pool de conexiones, datos copiados y verificados |
| 4. Beta | Servidor con HTTPS y servidor de producción (waitress/gunicorn). Testers con datos inventados. Errores en GitHub Issues (Sentry opcional). | Pendiente |
| 5. Antes de abrir al público | Auditoría completa (skill security-audit), límite de intentos de inicio de sesión, pruebas en el sitio real (OWASP ZAP baseline solo sobre nuestro sitio, securityheaders.com, SSL Labs). | Pendiente |

## Herramientas de revisión
- `bandit -r app`: busca patrones de código inseguro en Python.
- `pip-audit`: busca vulnerabilidades conocidas en las dependencias.
  `uv export --frozen --no-hashes --format requirements-txt --no-emit-project > <temp>\req.txt`
  y luego `pip-audit -r <temp>\req.txt`.
- Skill `security-audit` (Cloudflare): auditoría de solo lectura; los informes van fuera del repositorio.
