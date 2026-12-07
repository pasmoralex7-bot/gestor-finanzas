# Bitácora del proyecto

Registro del proceso: decisiones, avances y errores (con su solución).
Las entradas más nuevas van al final. Antes de arreglar un error, buscar aquí
si ya pasó antes (Ctrl+F con el mensaje de error).

Para volver a una versión anterior del *código* se usa git (`git log`), no este archivo.

---

## 2026-12-06 — Estructura inicial
- Se crearon `docs/requisitos.md`, `CLAUDE.md`, `README.md` y `.gitignore`.
- Se instaló Git (2.56.1). Commit `ab45a09`.

## 2026-12-07 — Decisiones de la Versión 1
- App **web local**, **un solo usuario** (sin login), **una sola moneda: guaraníes**.
- Tecnología: Python 3.14 + Flask + SQLite + pytest, con `uv` para las dependencias.
  - Por qué Python + Flask: lo más simple y legible para aprender; Python ya estaba instalado.
  - Por qué SQLite: es un solo archivo y viene con Python, sin instalar nada.
- Los guaraníes no tienen céntimos: los importes se guardan como **enteros** (150000 = ₲ 150.000).

## 2026-12-07 — Paso 1: base del proyecto ✅
- Creados `pyproject.toml`, `app/__init__.py` (página de prueba) y `tests/test_app.py`.
- Instalados Flask y pytest dentro del proyecto (`.venv`).
- Commit `61bc505` (hecho desde otra sesión de Claude Code).

### Error: `ModuleNotFoundError: No module named 'app'` al ejecutar `uv run pytest`
- **Causa:** pytest no buscaba módulos en la carpeta raíz del proyecto.
- **Solución:** añadir `pythonpath = ["."]` en `[tool.pytest.ini_options]` de `pyproject.toml`.

### Problema: "se perdió" el chat de Claude Code
- **Causa:** usar *File → Open Folder* en VS Code abre otra ventana, y el panel de Claude empieza de cero.
- **Solución:** el chat no se borra; se recupera con el historial del panel (icono de reloj) o `/resume`.
  Para crear carpetas dentro del proyecto no hace falta *Open Folder*.

### Organización entre sesiones de Claude
- Hay dos sesiones de Claude Code en este proyecto. Acuerdo: una se encarga del código
  (`app/`, `tests/`, `docs/`, `CLAUDE.md`, `README.md`), la otra solo de herramientas.
- La otra sesión instaló **Graphify** (mapa del código en `graphify-out/`, ignorado por git)
  y el plugin **mattpocock-skills** (instrucciones extra para Claude, por ejemplo `tdd`).
- Se creó esta bitácora (`docs/bitacora.md`) para no perder el proceso entre sesiones.

## 2026-12-07 — Paso 2: dinero y base de datos ✅
- Método: primero los tests (fallaron porque el código no existía), luego el código hasta que pasaron.
- `app/dinero.py`:
  - `leer_monto("₲ 150.000")` → `150000`. Acepta "150000", "150.000", "₲" y "Gs.".
    Rechaza vacío, letras, decimales ("150,50"), negativos, 0 y puntos mal puestos.
  - `formatear_monto(150000)` → `"₲ 150.000"` (negativos: `"-₲ 75.500"`, para el saldo).
- `app/db.py`: tabla `movimientos` (id, tipo, monto, fecha, categoria, descripcion).
  - Funciones: `conectar`, `crear_tablas`, `agregar_movimiento`, `listar_movimientos`.
  - El monto se guarda como INTEGER y la fecha como texto AAAA-MM-DD.
  - Doble protección contra datos inválidos: validación en Python + tabla `STRICT` con `CHECK`.
  - La lista sale ordenada del más reciente al más antiguo.
- Tests: 29 pasan (`tests/test_dinero.py`, `tests/test_db.py`, `tests/test_app.py`).
  Los tests usan una base de datos temporal: nunca tocan los datos reales.
- Pendiente para el paso 3: conectar la base de datos a la web (archivo real en `datos/finanzas.sqlite`).

## 2026-12-07 — Paso 3: registrar, listar y saldo ✅
- Una sola página (`/`) con: saldo total, formulario "Nuevo movimiento" y lista de movimientos.
- Archivos nuevos:
  - `app/rutas.py`: las páginas. `/` muestra todo; `/nuevo` recibe el formulario.
  - `app/templates/inicio.html`: el HTML. `app/static/estilos.css`: los estilos.
- `app/__init__.py`: la base de datos real es `datos/finanzas.sqlite` (se crea sola al arrancar).
  Los tests pasan otra ruta con `create_app({"BASE_DE_DATOS": ...})` para no tocar los datos reales.
- `app/db.py`: nueva función `calcular_saldo`; la categoría ahora es obligatoria.
- Decisiones:
  - Tras guardar, se **redirige** a `/`. Así, recargar con F5 no duplica el movimiento.
  - Si hay un error, se muestra el mensaje y **se conserva lo escrito** en el formulario.
  - En la lista, los gastos se muestran en rojo con signo negativo; los ingresos en verde.
  - La categoría es texto libre, con sugerencias (Sueldo, Comida, Transporte...).
- Tests: 40 pasan. Además se probó en un navegador real (con una base de datos de prueba aparte).
- Nota: en la consola del navegador aparece un 404 de `favicon.ico` (el icono de la pestaña).
  Es inofensivo; no hay icono todavía.
- La herramienta de navegador de Claude (Playwright) crea una carpeta `.playwright-mcp/`
  en el proyecto: se añadió al `.gitignore`.

## 2026-12-07 — Paso 4: editar y borrar ✅ (Versión 1 completa)
- En la lista, cada movimiento tiene "Editar" y "Borrar".
- Editar: `/editar/<id>` muestra el formulario rellenado (el monto con puntos: "45.000").
  Si hay un error, se muestra el mensaje y no se cambia nada.
- Borrar: `/borrar/<id>` **solo con el botón** (POST), nunca visitando un enlace, y pide
  confirmación en el navegador ("¿Borrar este movimiento?"). Cancelar no borra nada.
- Un id que no existe responde 404 ("no encontrado").
- Código:
  - `app/db.py`: `obtener_movimiento`, `actualizar_movimiento`, `borrar_movimiento`.
  - `app/dinero.py`: `separar_miles` (45000 → "45.000"), usada también por `formatear_monto`.
  - `app/rutas.py`: `leer_formulario` la usan "nuevo" y "editar" (no se repite código).
  - Plantillas: `base.html` (cabecera común), `_campos.html` (campos del formulario,
    compartidos), `inicio.html`, `editar.html`.
  - CSS: el diseño en cuadrícula ahora es solo para `form.campos`; si no, el pequeño
    formulario del botón "Borrar" dentro de la tabla también se volvía cuadrícula.
- Tests: 59 pasan. Probado en el navegador: editar, borrar con Cancelar y con Aceptar.
- Problema: la herramienta de navegador guardó sus archivos en `proyectos\.playwright-mcp`
  (la carpeta de arriba), porque se abrió cuando la sesión de VS Code estaba en `proyectos`.
  **Solución:** se borró esa carpeta. Abrir siempre VS Code en la carpeta `gestor-finanzas`.
