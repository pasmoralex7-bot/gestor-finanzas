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

## 2026-12-07 — Versión 2: filtros por mes y categoría + resumen ✅
- Encima de la lista: filtro por **mes** (selector de mes) y **categoría** (las ya usadas).
  Debajo, un resumen de lo filtrado: **ingresos, gastos y balance**. Cubre también el
  requisito "Resumen mensual".
- Decisiones:
  - Al abrir la app se ve **el mes actual** (lo eligió el usuario). "Todos los meses" y
    "Mes actual" son enlaces rápidos.
  - El filtro va en la dirección: `/?mes=2026-12&categoria=Comida`. Sin `mes` = mes actual;
    `mes=` vacío = todos; mes inválido = todos + aviso (no rompe la página).
  - El **saldo total** de arriba no cambia con los filtros (es todo tu dinero).
  - Tras guardar, editar o borrar, la página va **al mes de ese movimiento**, para que no
    "desaparezca" si es de otro mes.
  - Lista vacía: "Todavía no hay movimientos" si la base está vacía; "No hay movimientos
    para este filtro" si el filtro no encuentra nada.
- Código:
  - `app/db.py`: `listar_movimientos(con, mes, categoria)`, `resumir`, `listar_categorias`,
    `es_mes_valido`. `_condiciones` arma el filtro con "?" (nunca pegando texto en el SQL,
    para evitar inyección SQL).
  - `app/rutas.py`: `leer_filtros`, `nombre_mes` ("2026-12" → "diciembre de 2026"), `ir_al_mes_de`.
- Tests: 82 pasan. Probado en el navegador (salto al mes, filtro por categoría, todos los meses).
- **Ojo con los tests y "el mes actual":** dos tests viejos miraban `/` esperando ver un
  movimiento con fecha 2026-12-07. Desde ahora `/` = mes actual, así que en enero fallarían.
  Se cambiaron a `/?mes=` (todos). Regla: un test no debe depender de la fecha de hoy,
  salvo que use `date.today()` a propósito.
- Problema repetido: la herramienta de navegador volvió a guardar en `proyectos\.playwright-mcp`
  (la sesión estaba abierta en `proyectos`). Se borró. Abrir VS Code en `gestor-finanzas`.

## 2026-12-07 — Rediseño con guía de estilo ✅
- El usuario aportó una guía de estilo de referencia (fintech, estilo "revista financiera").
  Se guardó **adaptada** en `docs/guia-de-estilo.md` (solo el estilo, sin nombres ni logos).
- Decisiones del usuario:
  - Ingresos/gastos en **verde y rojo apagados** (excepción a la regla de "un solo acento").
  - **Letra del sistema** (Segoe UI): la de la guía original es de pago.
  - Orden: primero el estilo, después el gráfico de Chart.js (commit aparte).
- `app/static/estilos.css` reescrito con **variables CSS** (`--acento`, `--tinta`, ...).
  Saldo total en panel oscuro; botón Guardar amarillo; Filtrar con contorno; Editar,
  Cancelar y enlaces de filtro como botones "fantasma"; tarjetas sin sombra.
- La guía está enlazada desde `CLAUDE.md` y desde el subagente `.claude/agents/frontend.md`.

### Error: filas enteras de la tabla en verde o rojo
- **Causa:** la regla `.ingreso { color: verde }` también se aplicaba a `<tr class="ingreso">`.
- **Solución:** limitar el color a los montos: `tr.ingreso .monto` y `.resumen .ingreso`.

## 2026-12-07 — Versión 2: gráfico de gastos por categoría ✅
- Barras horizontales con **Chart.js 4.6.3**, debajo del resumen. Respeta los filtros.
  Ordenadas de mayor a menor; la mayor en amarillo (acento), el resto en tinta.
  Cada etiqueta lleva el monto ("Comida / ₲ 75.000"), así se lee sin pasar el ratón.
  Si no hay gastos en lo filtrado, no se dibuja (ni se carga la librería).
- **Instalación de Chart.js** (licencia MIT): se descargó el paquete oficial del registro npm,
  se **comprobó su huella sha512** contra la publicada por el registro, y se copiaron solo
  `chart.umd.min.js` y su licencia (`chartjs-LICENSE.md`) a `app/static/vendor/`.
  Sin CDN: la app funciona sin internet y la versión no cambia sola.
  Para actualizarla: repetir lo mismo con la versión nueva.
- Código:
  - `app/db.py`: `gastos_por_categoria(con, mes, categoria)`.
  - `app/rutas.py`: `datos_grafico` añade el monto ya formateado ("₲ 75.000"): el formato
    del dinero se decide solo en Python, nunca en JavaScript.
  - `app/templates/inicio.html`: los datos viajan como JSON en
    `<script type="application/json" id="datos-grafico">`. El `<canvas>` tiene un
    `aria-label` con el texto para lectores de pantalla.
  - `app/static/graficos.js`: dibuja el gráfico; lee los colores de las variables CSS
    (sigue la guía de estilo) y no anima si el sistema pide "reducir movimiento".
- Tests: 88 pasan (los tests leen el JSON de la página; el dibujo se revisó en el navegador).

## 2026-12-07 — Versión 2: presupuestos por categoría con aviso ✅
- Página nueva **/presupuestos** (enlace "Presupuestos" en la cabecera): crear, cambiar
  (se vuelve a guardar la misma categoría) y quitar un límite mensual por categoría.
- Decisiones del usuario: **el mismo presupuesto vale para todos los meses**;
  "cerca del límite" desde el **80 %**.
- En la página principal, al mirar un mes: bloque "Presupuestos del mes" con barra de
  progreso y texto "Te quedan ₲ X" / "Te pasaste por ₲ X". Estados: bien, cerca (marca
  "Cerca del límite"), superado (barra y texto en rojo apagado). Con "Todos los meses" no
  aparece. Si se supera alguno, aviso arriba: "Superaste el presupuesto de ... en <mes>".
- Código:
  - `app/presupuestos.py` (nuevo): `evaluar(categoria, presupuesto, gastado)` y
    `UMBRAL_CERCA = 80`. Lógica pura y **solo enteros** (porcentaje con `//`).
  - `app/db.py`: tabla `presupuestos` (categoria PRIMARY KEY, monto INTEGER > 0, STRICT),
    se crea sola al arrancar sin tocar los movimientos. Funciones `guardar_presupuesto`
    (inserta o actualiza con ON CONFLICT), `listar_presupuestos`, `borrar_presupuesto`,
    `presupuestos_con_gasto` (LEFT JOIN: incluye presupuestos con 0 gastado).
  - `app/rutas.py`: `/presupuestos` (GET/POST) y `/presupuestos/borrar` (POST; la categoría
    va en el formulario porque puede tener espacios).
  - Plantillas: `presupuestos.html` (nueva), menú en `base.html`, bloque y aviso en `inicio.html`.
- Cuidado aprendido: no meter textos del usuario dentro de `onsubmit="confirm('...')"`;
  un nombre con apóstrofo (d'Ana) rompería el JavaScript. Se usa un texto fijo.
- Tests: 118 pasan. Probado en el navegador (los tres estados y el aviso).

### Error (al hacer el commit de presupuestos): el commit no se hizo, sin mensaje visible
- **Síntoma:** `git commit` desde PowerShell dejó los archivos preparados pero no creó el commit.
- **Causa:** el mensaje tenía comillas dobles dentro ("Presupuestos del mes"). PowerShell 5.1
  pasa mal las comillas dobles a programas externos como git y el mensaje se rompe.
  Además, los errores estaban ocultos (`2>$null`), así que no se vio nada.
- **Solución:** repetir el commit desde Bash (Git Bash). Desde entonces: **comprobar siempre
  con `git log` que el commit existe**, y evitar comillas dobles dentro de los mensajes en PowerShell.

## 2026-12-07 — Versión 2: exportar a CSV ✅ (Versión 2 completa)
- Botón **"Descargar CSV"** junto a los filtros: descarga lo que se está viendo
  (`movimientos-2026-12.csv`, `movimientos-todos.csv`; respeta la categoría).
- Decisión del usuario: **solo CSV** (sin dependencias nuevas; Excel lo abre igual).
- `app/exportar.py` (nuevo): `generar_csv(movimientos)` con el módulo `csv` de Python.
  - Separador `;` (Excel en español usa la coma para decimales).
  - Monto entero con signo (gastos negativos), sin "₲" ni puntos: Excel puede sumarlo.
  - Marca BOM al principio: Excel reconoce UTF-8 (tildes, ñ, ₲ se ven bien).
  - **Protección contra inyección CSV:** textos que empiezan por `=`, `+`, `-`, `@` llevan
    un apóstrofo delante para que Excel no los ejecute como fórmula.
- `app/rutas.py`: ruta `/exportar.csv` con los mismos filtros que la lista;
  `Content-Disposition: attachment` hace que el navegador lo descargue.
- Tests: 129 pasan. Probado descargando un CSV real: BOM, `;`, tildes y suma = balance del mes.

## 2026-12-07 — Versión 3: movimientos fijos (sueldo) ✅
- Pedido del usuario: su **sueldo de ₲ 3.000.000** se cobra todos los meses, normalmente
  **del 2 al 5**, a veces el 1 o después del 5. **Ningún mes debe quedar sin registrar.**
- Decisión: **no registrarlo automáticamente** (la fecha real varía); en su lugar,
  recordatorio con botón y fecha editable.
- Página nueva **/fijos** (menú "Fijos"): crear, cambiar (ej. un aumento) y quitar fijos.
  Sirve también para gastos fijos (alquiler...). Quitar un fijo no borra lo ya registrado.
- En la página principal, al mirar un mes:
  - Tarjeta "Pendiente en <mes>" mientras el fijo no esté registrado ese mes, con fecha
    propuesta (hoy en el mes actual; si no, el primer día habitual) y botón "Registrar cobro".
  - Estado: "proximo" (antes del día 2), "Toca cobrar" (del 2 al 5), "Atrasado" (después).
  - Aviso arriba (en cualquier mes): "Falta registrar Sueldo de: <meses>", con enlaces.
    Solo cuenta desde el mes de inicio del fijo, y el mes actual solo tras el día 5.
- **Cómo sabe que ya se registró:** hay un movimiento del mismo tipo y categoría ese mes
  (ingreso en "Sueldo"). Extras como el aguinaldo: mejor en otra categoría.
- Código:
  - `app/fijos.py` (nuevo, lógica pura): `meses_entre`, `estado_del_mes`, `fecha_sugerida`
    (no se sale del mes: un 31 en febrero → 28/29), `meses_faltantes`.
  - `app/db.py`: tabla `fijos` (STRICT; días 1–31 y desde ≤ hasta con CHECK); funciones
    `agregar_fijo`, `listar_fijos`, `obtener_fijo`, `actualizar_fijo`, `borrar_fijo`,
    `meses_registrados`.
  - `app/rutas.py`: `hoy()` (los tests pueden fijar la fecha con la opción `HOY`),
    `revisar_fijos`, rutas `/fijos`, `/fijos/<id>`, `/fijos/<id>/borrar`, `/fijos/<id>/registrar`.
  - Plantillas: `fijos.html`, `fijo_editar.html`, `_campos_fijo.html`; tarjeta y aviso en `inicio.html`.
- **Fecha de "hoy" en los tests:** antes la app usaba `date.today()` directamente; ahora usa
  `hoy()`, y los tests crean la app con `"HOY": date(2026, 12, 3)` para probar cada caso.
- Tests: 171 pasan. Probado en el navegador con una base de prueba vacía (crear fijo,
  tarjeta "Atrasado", registrar con otra fecha → tarjeta y aviso desaparecen).
- Se creó el fijo **Sueldo** en la base de datos real del usuario (desde diciembre de 2026).

## 2026-12-07 — V3: Evolución (comparar meses)
- Página nueva **/evolucion** (menú "Evolución"): gráfico de barras de ingresos (verde) y
  gastos (rojo) por mes, y tabla con ingresos, gastos, balance, % de ahorro y promedio.
- Selector de **6 o 12 meses** (por defecto 6; cualquier otro valor en la dirección → 6).
  Los meses sin movimientos aparecen con ₲ 0; cada mes enlaza a sus movimientos.
- **Promedio:** solo cuenta los meses con movimientos. Motivo: la app se empezó a usar en
  diciembre de 2026 y los meses vacíos anteriores bajarían el promedio sin motivo real.
- **% de ahorro** = balance × 100 ÷ ingresos, entero y cortado hacia cero (33,3 % → 33;
  -33,3 % → -33). Sin ingresos se muestra "—" (no se puede dividir por cero).
- Balance en verde si es positivo, rojo si es negativo y neutro si es cero.
- Código:
  - `app/evolucion.py` (nuevo, lógica pura): `ultimos_meses`, `porcentaje_ahorro`,
    `armar_filas`, `promedio`.
  - `app/db.py`: `totales_por_mes(desde, hasta)` (una consulta con GROUP BY por mes).
  - `app/rutas.py`: ruta `/evolucion` y `mes_corto` ("dic 2026", para el gráfico).
  - `app/templates/evolucion.html`, `app/static/graficos-evolucion.js`, estilos en `estilos.css`.
- Cambio respecto al plan: `nombre_mes` y `meses_entre` no se movieron a un archivo nuevo
  (no hacía falta; se importan desde donde estaban).
- Tests: 194 pasan. Probado en el navegador con una base de prueba de 4 meses.
- Nota de prueba: la primera captura del gráfico salió con las barras amontonadas a la
  izquierda; no era un error, sino la animación de Chart.js a medio camino.

## 2026-12-07 — Idea pospuesta: gastos automáticos desde Gmail (Bolt)
- El banco no envía avisos por correo; sí **Bolt** (recibos de viajes).
- Plan acordado para más adelante: API oficial de Gmail con permiso de solo lectura,
  botón "Buscar gastos en Gmail", lista "Por revisar" antes de guardar, categoría
  Transporte, sin duplicados (recordar el id de cada correo). La llave de Google en `datos/`.
- Descartado: entrar a Gmail con Playwright (no sería automático, Google bloquea los
  navegadores automatizados y vería todo el buzón).
- Para retomarlo hace falta un recibo de Bolt de ejemplo (con datos personales tapados).

## 2026-12-07 — V3: icono de la pestaña ✅
- `app/static/icono.svg`: cuadrado con el acento amarillo y el símbolo ₲ en tinta.
  SVG (imagen hecha de texto): se ve nítido en cualquier tamaño y no necesita herramientas.
- Enlazado en `base.html` (`<link rel="icon">`), así aparece en todas las páginas.
- Quita el error 404 de `/favicon.ico` que aparecía en la consola del navegador.
- Tests: 196 pasan.

## 2026-12-07 — Fijos: botón "Cobrar sueldo" en lugar de la tarjeta "Pendiente"
- **Problema real:** el usuario registró el sueldo con fecha de enero por error (01 en vez
  de 12); la app avisó que faltaba diciembre y, al registrarlo otra vez, el saldo quedó en
  ₲ 6.000.000. Después borró todo (movimientos y fijo) para empezar de cero.
- **Decisión del usuario:** un botón "Cobrar" en el panel del saldo; cada vez que cobra,
  lo pulsa y se suma. Con **verificación** para no sumarlo por tocarlo sin querer.
- Cómo funciona:
  - Botón "Cobrar sueldo · ₲ 3.000.000" (o "Pagar alquiler · -₲ ..." para gastos fijos).
  - **Primera versión:** `confirm()` ("¿Registrar el cobro...?") y fecha de hoy fija.
  - **Versión final (pedido del usuario: elegir la fecha al cobrar):** el botón es un
    `<details>`/`<summary>` (HTML, sin JavaScript) que abre un formulario con
    "Fecha del cobro" + "Confirmar cobro" / "Cancelar". La verificación son esos dos pasos;
    se quitó el `confirm()` para no preguntar tres veces.
  - Fecha propuesta: hoy; si este mes ya está cobrado pero falta uno anterior, el día 1
    del mes olvidado. Límites `min` (inicio del fijo) y `max` (hoy), validados también en
    el servidor (`validar_fecha_de_cobro`): fecha real, no futura, no anterior al fijo,
    y ese mes no registrado ("Sueldo de diciembre de 2026 ya está registrado.").
  - Si hay error, el formulario queda abierto con el mensaje (`error_cobro`).
  - Todo al día → el botón se cambia por "Sueldo de diciembre cobrado ✓".
  - Se mantiene el aviso "Falta registrar..." solo para meses **ya terminados**.
- Se quitaron: la tarjeta "Pendiente" y los días habituales (del 2 al 5) de los fijos
  (`estado_del_mes`, `fecha_sugerida`, campos del formulario, columna "Días").
- **Base de datos:** la tabla `fijos` ya no tiene `dia_desde`/`dia_hasta`. SQLite no deja
  borrar columnas usadas en un CHECK, así que `_quitar_dias_de_fijos` (en `crear_tablas`)
  crea la tabla nueva, copia los datos y borra la vieja. Probado con un test y en el
  navegador con una base en formato viejo.
- Se volvió a crear el fijo **Sueldo** en la base real (₲ 3.000.000, desde diciembre de 2026).
- Error en un test: contaba "2026-12-07" en la página, pero esa fecha también aparece como
  valor por defecto del formulario. Ahora cuenta los movimientos en la base de datos.
- Error: con todo al día, el código calculaba igual la fecha del "primer mes olvidado"
  sobre una lista vacía (IndexError). Ahora solo se calcula si hay alguno.
- Tests: 192 pasan. Probado en el navegador: abrir, Cancelar (no suma), cobrar con otra
  fecha (3 de diciembre) y mes olvidado (propone el día 1 de ese mes).

## 2026-12-07 — Acceso directo en el escritorio
- `iniciar.bat` (en la raíz del proyecto): entra en la carpeta, enciende la app **sin**
  `--debug` (uso diario) y abre el navegador a los 3 segundos. Si la app ya está encendida
  (puerto 5000 ocupado, se comprueba con `netstat`), solo abre el navegador.
  Al final tiene `pause`: si algo falla, la ventana queda abierta para leer el error.
  Escrito sin tildes y con saltos de línea de Windows (CRLF) para que `cmd` lo lea bien.
- `app/static/icono.ico`: el icono de la pestaña (₲ amarillo) en formato de Windows.
  Se capturó el SVG a 256 px con fondo transparente (Playwright) y se guardó como PNG
  dentro de un `.ico` (Windows lo admite desde Vista), sin instalar nada.
- Acceso directo "Gestor de finanzas" en el escritorio (fuera del proyecto, no va a git),
  creado con PowerShell (`WScript.Shell`), apuntando a `iniciar.bat` con ese icono.
- Si se mueve la carpeta del proyecto, hay que volver a crear el acceso directo.

## 2026-12-07 — Primera vez: "Registrar salario" y "Cambiar monto"
- Pedido del usuario (pensando en publicar la app para otras personas): la primera vez,
  el panel del saldo muestra **"Registrar salario"**; al guardar el monto queda como fijo
  mensual y aparece el botón "Cobrar sueldo". Se puede cambiar cuando haga falta.
- "Registrar salario" usa el mismo desplegable (`<details>`) que "Cobrar": pide el monto,
  y `POST /salario` crea el fijo "Sueldo" (ingreso, categoría Sueldo, desde el mes actual).
  Si ya hay un ingreso fijo no crea otro. Un gasto fijo (alquiler) no cuenta como salario.
- Enlace **"Cambiar monto"** al lado del botón y del texto "cobrado ✓", hacia `/fijos/<id>`.
- Error encontrado al revisar (los tests no lo veían): el enlace estaba dentro del
  `<details>`, y lo que hay dentro (salvo el `<summary>`) no se ve mientras está cerrado.
  Se movió afuera, en un contenedor `.fijo-saldo`.
- Tests: 200 pasan. Probado en el navegador con una base vacía.

## 2026-12-07 — Preparación para publicar en GitHub (repositorio público)
- Revisión antes de publicar: la base de datos real (`datos/`) nunca estuvo en git; no hay
  contraseñas ni claves. Sí había datos personales en los archivos y en el historial.
- **Monto real del sueldo:** reemplazado por un monto de ejemplo (₲ 3.000.000) en todos los
  archivos **y en todo el historial** (`git filter-branch --tree-filter`). En un test de
  Evolución el gasto de ejemplo pasó a ₲ 1.000.000, así que su % de ahorro pasó a 66 %.
  La base de datos real no se tocó.
- **Autor de los commits:** cambiado al usuario de GitHub con su correo anónimo
  (`...@users.noreply.github.com`), también en el historial; configurado en este repositorio
  (`git config user.email`) para los commits futuros.
- Antes de reescribir: copia de seguridad del historial original en un `.bundle` fuera del
  proyecto. Después: borrada la copia interna de git (`refs/original`) y limpiado (`git gc`)
  para que el historial viejo no se pueda subir por error.
- `LICENSE` (MIT) y README pensado para otras personas (qué hace, instalación, uso).
- Tests: 200 pasan.

## 2026-12-07 — Diseño: acento azul #316be8 (antes amarillo)
- Pedido del usuario: botones azules, tono `#316be8`. Hover `#2557c9`.
- Texto de los botones en blanco (variable nueva `--sobre-acento`): contraste 4,8:1
  (el mínimo recomendado para texto es 4,5:1). Sobre el amarillo el texto era negro.
- Cambian: botones principales, "Cobrar sueldo"/"Registrar salario", la opción activa de
  Evolución (6/12 meses), la barra mayor del gráfico de gastos (ya sin borde tinta),
  `icono.svg` (azul con ₲ blanco) e `icono.ico` (regenerado igual que antes).
- `button.secundario` ahora fija su color de texto (tinta): antes lo heredaba del botón
  principal y habría quedado blanco sobre blanco.
- Actualizados: `docs/guia-de-estilo.md`, `CLAUDE.md` y el agente `frontend`.
- Tests: 202 pasan. Revisado en el navegador (inicio y Evolución).

## 2026-12-07 — Diseño: modo oscuro
- Botón "Modo oscuro" / "Modo claro" en el menú (todas las páginas).
- La elección se guarda en el navegador (`localStorage`), no en el servidor. Si nunca se
  eligió, se usa el modo del sistema (`prefers-color-scheme`).
- **Sin parpadeo:** un script pequeño en `<head>` (antes de cargar los estilos) pone
  `data-tema="oscuro"|"claro"` en `<html>` antes de dibujar la página. `tema.js` maneja el
  botón (oculto con `hidden` hasta tener el texto correcto).
- **Colores:** `:root[data-tema="oscuro"]` redefine las mismas variables (tinta clara,
  papel/hueso oscuros, verde/rojo del dinero más claros) y `color-scheme: dark` para los
  controles del navegador (calendario, listas). El resto del CSS no cambia.
- El panel del saldo escribía en claro usando `--papel`/`--humo`, que en oscuro se
  invierten: se crearon `--panel-texto` y `--panel-suave`, que no cambian con el modo.
- Los gráficos leían los colores una sola vez: ahora se dibujan con una función `dibujar()`
  que se vuelve a llamar con el evento `tema-cambiado` que lanza `tema.js`.
- Tests: 209 pasan. Probado en el navegador: cambio de modo, gráficos, Evolución, y que la
  elección se mantiene al cambiar de página y al recargar.

## 2026-12-07 — Diseño: animaciones
- El usuario propuso **ReactBits**. Se descartó: es para páginas hechas con React, y la app
  usa Flask + plantillas HTML. Habría exigido Node.js, npm, un paso de compilación y
  reescribir páginas. Los mismos efectos se hicieron con CSS y un poco de JavaScript propio.
- Efectos (inspirados en "Fade Content", "Count Up" y "Animated List" de ReactBits):
  tarjetas que aparecen en cascada, filas de tablas en cascada (`style="--i: N"`), barras de
  presupuesto que se llenan, desplegables que se abren deslizándose, botones que suben y se
  hunden, transición suave al cambiar de modo, y **contador** del saldo y del resumen.
- Contador (`animaciones.js`): lee el valor entero de `data-contar`, cuenta en 0,9s con
  `requestAnimationFrame` y termina poniendo el texto exacto del servidor. Su formato se
  comparó con `formatear_monto` de Python (incluidos negativos y miles de millones).
- `prefers-reduced-motion: reduce` apaga todo (la regla CSS existente y una comprobación en
  el script). Probado en el navegador simulando esa opción.
- Tests: 213 pasan.

## 2026-12-07 — Diseño: el modo oscuro como interruptor
- Pedido del usuario: que el botón sea un interruptor. Ahora es "Modo oscuro" + una pista
  con una bolita que se desliza (gris y a la izquierda = claro; azul y a la derecha = oscuro).
- `role="switch"` con `aria-checked`: los lectores de pantalla lo anuncian como interruptor.
  El CSS mueve la bolita según `aria-checked`; `tema.js` solo cambia ese valor.
- Al pasar el ratón la pista se oscurece (sin sombra, como pide la guía de estilo).
- Tests: 214 pasan. Probado en el navegador en los dos estados.

## 2026-12-07 — Publicación, fase 0: red de seguridad ✅
- Plan de publicación en `docs/plan-publicacion.md` (6 fases), propuesto desde otro chat
  y aprobado por el usuario. Una fase a la vez, con aprobación antes de cada una.
- **pytest-cov** (dependencia solo de desarrollo): mide qué líneas ejecutan los tests.
  Resultado inicial: 99 %. Faltaban 3 casos de error en `rutas.py` (editar un fijo
  inexistente, editarlo con datos inválidos, borrar uno inexistente): tests agregados → 100 %.
- GitHub (con `gh`, ya instalado): activadas las alertas de **Dependabot** y **CodeQL**
  (configuración por defecto). El escaneo de secretos y el bloqueo al subir ya venían
  activados (GitHub los activa en repositorios públicos).
- Tests: 217 pasan.

## 2026-12-08 — Publicación, fase 1 (1/3): clave secreta, CSRF y ajustes de producción
- CodeQL (activado ayer): primer análisis terminado, 0 alertas. Dependabot: 0 alertas.
- Dependencias nuevas: **Flask-WTF** (protección CSRF; trae WTForms) y **python-dotenv**
  (lee el archivo `.env`). Se consultó su documentación actual antes de usarlas.
- **Clave secreta** (`app/seguridad.py`, `clave_secreta`): se toma del entorno; si no, del
  `.env`; si no existe, se genera al azar (`secrets.token_hex(32)`) y se agrega al `.env`,
  para que sea la misma en cada arranque. El `.env` se carga explícitamente al crear la app
  (el comando `flask` solo lo carga por su cuenta; en un servidor de producción no).
  Los tests pasan su propia clave, así que nunca crean un `.env` real.
- **CSRF** (`CSRFProtect`): los 11 formularios POST llevan
  `<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`. Un envío sin el
  código se rechaza (400). En los tests se apaga con `WTF_CSRF_ENABLED=False` salvo en los
  de seguridad, que comprueban el rechazo, el envío correcto y que ningún formulario
  POST de ninguna página se quede sin el código.
- **Ajustes:** `MAX_CONTENT_LENGTH` = 1 MB (más grande → 413), cookie con
  `SameSite=Lax` (`HttpOnly` ya venía activado), debug apagado salvo con `--debug`.
- Probado en el navegador con la protección encendida: registrar salario, cobrar,
  nuevo gasto, borrar y presupuestos.
- Tests: 226 pasan.

## 2026-12-08 — Publicación, fase 1 (2/3): cabeceras de seguridad y JavaScript fuera del HTML
- **Cabeceras** (`app/seguridad.py`, `agregar_cabeceras`, en cada respuesta):
  `Content-Security-Policy` (solo se cargan scripts, estilos e imágenes del propio sitio;
  la página no se puede meter dentro de otra), `X-Content-Type-Options: nosniff`,
  `X-Frame-Options: DENY`, `Referrer-Policy: same-origin` y `Permissions-Policy`
  (sin cámara, micrófono ni ubicación).
- **Por qué mover el JavaScript:** la política `script-src 'self'` bloquea todo script
  escrito dentro del HTML (así se frena un ataque XSS aunque alguien lograra colar código).
  - El script del `<head>` que elige el modo claro/oscuro pasó a `tema-inicial.js`
    (se sigue cargando antes de dibujar la página, sin parpadeo).
  - Los `onsubmit="return confirm(...)"` pasaron a `data-confirmar="..."` y los
    `onclick` de "Cancelar" a la clase `cancelar`; los atiende `formularios.js`.
- Se permite `style="..."` dentro de las etiquetas (`style-src-attr 'unsafe-inline'`)
  porque lo usan el retraso de las animaciones (`--i`) y el ancho de las barras de
  presupuesto. Es un riesgo bajo: no ejecuta código.
- Probado en el navegador: ningún aviso de bloqueo en la consola en ninguna página;
  gráficos, modo oscuro (se guarda al recargar), contador, "Cancelar" y la confirmación
  de borrar (Cancelar no borra, Aceptar sí) funcionan.
- Tests: 229 pasan.

## 2026-12-08 — Publicación, fase 1 (3/3): páginas de error y revisión con Bandit
- **Páginas de error propias** (`app/errores.py`, plantilla `error.html`): 400, 404, 405,
  413 y 500 se muestran en español, con el diseño de la app y un botón "Volver al inicio".
  Nunca muestran el detalle técnico (queda solo en la ventana del servidor). Si falla el
  código de seguridad del formulario (CSRF) dice "El formulario caducó" y cómo seguir.
  - Se registra un manejador para `HTTPException` (todos los códigos HTTP) y otro para
    500, que también atrapa cualquier fallo inesperado del código.
- **Bandit:** las 3 falsas alarmas B608 de `app/db.py` quedan marcadas con `# nosec B608`
  y un comentario que explica por qué no hay riesgo. Ahora: "No issues identified".
  - Error: la marca no servía en la línea de `conexion.execute(`. Bandit avisa en la
    línea del texto SQL; en las consultas de varias líneas va al final del texto
    (`""",  # nosec B608`). Además, la palabra "nosec" escrita dentro de un comentario
    explicativo lo confunde: no usarla fuera de la marca.
- **pip-audit:** sin vulnerabilidades conocidas.
- Se agregó un test de la app tomando la clave del `.env` (con un `.env` temporal):
  cobertura otra vez al 100 %.
- `.coverage` (resultado temporal de pytest-cov) se había subido a git en la fase 0:
  se quitó del repositorio y se agregó a `.gitignore`.
- Tests: 236 pasan. **Fase 1 terminada.**

## 2026-12-08 — Publicación, fase 2 (1/3): cuentas (crear, entrar, salir)
- Dependencia nueva: **Flask-Login** 0.6.3 (recuerda quién entró). Las contraseñas se
  cifran con `generate_password_hash` (scrypt), que ya viene con Flask: nada más que instalar.
- Tabla `usuarios` (correo único sin distinguir mayúsculas, `clave_hash`, fecha de alta).
  La contraseña nunca se guarda ni se vuelve a mostrar en la página.
- `app/cuentas.py`: páginas `/registrarse`, `/entrar` y `/salir`.
  - **Toda página pide sesión** con un único chequeo antes de cada visita
    (`exigir_sesion`), en vez de marcar ruta por ruta: una página nueva queda protegida
    aunque se olvide marcarla. Solo son públicas Entrar, Crear cuenta y `static`.
  - Entrar con datos equivocados da siempre "Correo o contraseña incorrectos.", exista o
    no el correo (así no se puede averiguar quién tiene cuenta).
  - Salir es un botón (POST con CSRF), no un enlace: otra web no puede cerrar la sesión.
  - "Mantener la sesión iniciada": cookie de 30 días, `HttpOnly` y `SameSite=Lax`.
  - Al entrar se vacía la sesión anterior (cookie limpia).
- Menú: sin sesión solo se ve el interruptor del modo oscuro; con sesión, el correo y "Salir".
- Tests: `tests/ayudas.py` crea una cuenta de prueba (datos inventados) y entra; todos los
  tests anteriores usan ese "navegador con sesión". `tests/test_cuentas.py`: 27 tests nuevos.
  - Error: avisos "unclosed database" en tests nuevos que abrían la base para revisarla →
    `with closing(conectar(...))`.
  - Flask-Login 0.6.3 avisa de una función de fechas antigua (es interno de la librería):
    se silencia solo ese aviso en `pyproject.toml`.
  - Los tests tardan más (~50 s): cada uno crea una cuenta y scrypt es lento a propósito.
- **Todavía** todas las cuentas ven los mismos datos: se separan en el paso 2/3.
- Tests: 266 pasan, cobertura 100 %, Bandit sin avisos.

## 2026-12-08 — Botón "Mostrar" en las contraseñas
- Pedido del usuario antes de crear su cuenta: poder ver la contraseña mientras se escribe.
- Cada campo de contraseña (Entrar: 1; Crear cuenta: 2) tiene un botón "Mostrar" dentro
  del campo, a la derecha; al tocarlo pasa a "Ocultar". Es un botón discreto (no azul:
  el azul es solo para la acción principal).
- Plantilla reutilizable `_campo_clave.html` (macro `campo_clave`) y lógica en
  `formularios.js` (sin JavaScript dentro del HTML, por la CSP). El botón empieza oculto y
  solo aparece si el script funciona; al enviar, las contraseñas vuelven a ocultarse.
- Probado en el navegador (modo claro y oscuro). Tests: 269 pasan.

## 2026-12-08 — Publicación, fase 2 (2/3): cada cuenta con sus propios datos
- Columna `usuario_id` (con `REFERENCES usuarios`) en movimientos, presupuestos y fijos.
  `conectar` activa `PRAGMA foreign_keys`: un dato no puede ser de una cuenta inexistente.
- **Toda función de `app/db.py` recibe `id_usuario` y filtra por él** (también al obtener,
  cambiar o borrar por id: lo de otra cuenta es como si no existiera → la página da 404).
  En `rutas.py` cada llamada pasa `usuario_actual()` (la cuenta que entró).
- Presupuestos: antes la categoría era única en toda la base; ahora lo es dentro de cada
  cuenta (`UNIQUE (usuario_id, categoria)`). SQLite no deja cambiarlo en una tabla
  existente: se crea la nueva, se copian los datos y se borra la vieja.
- **Migración de bases anteriores** (al arrancar, en `crear_tablas`): los datos pasan a la
  primera cuenta. Si todavía no hay cuentas quedan sin dueño (invisibles para todos) y los
  adopta la primera cuenta que se cree (`crear_usuario`).
- Antes de migrar la base real: copia en `datos/respaldo-antes-fase2.sqlite` (ignorada por
  git) y ensayo sobre otra copia (todo quedó en la cuenta 1; `integrity_check` ok).
- Tests: `tests/test_db.py` usa una cuenta de prueba (`USUARIO`); tests nuevos de datos
  separados, de no poder tocar lo ajeno y de las dos migraciones. 275 pasan, cobertura 100 %.

## 2026-12-08 — Publicación, fase 2 (3/3): tests de aislamiento entre cuentas
- `tests/test_aislamiento.py`: "Ana" y "Beto" (datos inventados) usan la misma app desde
  las páginas. Ana guarda un movimiento, un fijo, su sueldo y un presupuesto con un texto
  y un monto únicos.
  - Beto no ve ese texto ni ese monto en ninguna página (inicio, filtros, fijos,
    presupuestos, evolución, CSV) y empieza con "Registrar salario".
  - Beto escribe a mano las direcciones de lo de Ana (ver, editar, borrar, cobrar el fijo,
    borrar el presupuesto): todo da 404 y los datos de Ana quedan idénticos.
  - Lo que guarda Beto no le llega a Ana; salir y entrar con otra cuenta no deja restos.
  - **Guardia:** un test recorre todas las páginas de la app y falla si alguna con un id
    en la dirección no está en la lista de intentos de Beto. Comprobado quitando una a
    propósito: el test falla y nombra la página que falta.
- Primer intento: falló un caso que no era una fuga. Al filtrar por la categoría de Ana, el
  título repite lo que Beto escribió en la dirección (su propio texto); se separó en un
  test que comprueba que no aparece ningún movimiento ni monto.
- Tests: 289 pasan, cobertura 100 %. **Fase 2 terminada.**

## 2026-12-08 — Publicación, fase 3 (1/3): el código pasa a PostgreSQL
- Decisión del usuario: **Supabase** (PostgreSQL alojado). Documentación de Supabase
  consultada: desde una red IPv4 el plan gratuito se conecta por el *session pooler*
  (puerto 5432); las tablas de `public` quedan expuestas por la API pública salvo que se
  activen RLS y se quiten los permisos (commit 2); el proyecto gratuito se pausa tras una
  semana sin uso y se reactiva desde el panel.
- Dependencia nueva: **psycopg 3** (`psycopg[binary]`, para hablar con PostgreSQL desde
  Python; trae `tzdata`, las zonas horarias que Windows no incluye).
- `app/db.py` reescrito para PostgreSQL, con las mismas funciones y parámetros:
  - Montos en `BIGINT`. `SUM` de enteros en PostgreSQL devuelve un decimal ("numeric"):
    se convierte con `::bigint` para que el dinero siga siendo entero.
  - `%s` en vez de `?`; `RETURNING id` en vez de `lastrowid`; filas como diccionarios.
  - Correo único sin distinguir mayúsculas: índice único sobre `lower(correo)`.
  - `usuario_id` obligatorio (`NOT NULL`): en PostgreSQL no hay datos sin dueño.
  - Si un correo repetido falla, se deshace la transacción (PostgreSQL no acepta más
    consultas en una transacción con error).
  - Se quitaron las migraciones de SQLite (y sus tests): la base nueva nace con el formato
    final; los datos reales se copiarán con un script en el commit 3.
- `create_app` toma `DATABASE_URL` del entorno o de `.env`; si falta, error claro.
- Tests: PostgreSQL 17 instalado en la PC, base `gestor_pruebas` (`TEST_DATABASE_URL`).
  `tests/conftest.py` recrea las tablas al empezar y las vacía antes de cada test; se niega
  a correr si la base no es localhost/...pruebas.
  - Error: un test leía el resultado por posición (`[0]`); ahora las filas tienen nombres.
  - Los tests tardan ~2 min (antes ~45 s): cada conexión a PostgreSQL en Windows cuesta
    ~77 ms (medido) y cada visita abre una. Si la app real resulta lenta con Supabase, se
    agregará un *pool* de conexiones (`psycopg_pool`).
- 288 tests pasan, cobertura 100 %, Bandit sin avisos.
- **La app real no se reinició**: el proceso abierto sigue con el código anterior hasta
  que los datos estén en Supabase (commit 3).

## 2026-12-08 — Publicación, fase 3 (2/3): la API pública de Supabase, cerrada
- Riesgo (documentación de Supabase): cada tabla nueva de `public` queda publicada por su
  API, a la que se entra con la clave "anon" (visible en cualquier web que la use). Sin
  protección, alguien con la dirección del proyecto podría leer o cambiar las tablas.
- `crear_tablas` ahora llama a `_cerrar_la_api_publica`:
  1. **RLS** (seguridad por filas) activada en las 4 tablas y sin reglas: la API no ve
     ninguna fila. La app entra como dueña de las tablas, así que no le afecta.
  2. **Sin permisos** para los roles de la API (`anon`, `authenticated`) sobre las tablas y
     sus contadores de id (`REVOKE`). En un PostgreSQL que no es Supabase esos roles no
     existen y este paso no hace nada.
  - Nombres de tablas y roles armados con `psycopg.sql.Identifier` (forma segura).
- Tests: `conftest.py` simula Supabase (crea esos roles y les da por defecto todos los
  permisos, como hace Supabase), así el test comprueba que de verdad se quitan.
  - Guardia: un test recorre TODAS las tablas de la base y falla si alguna no tiene RLS.
- 294 tests pasan, cobertura 100 %, Bandit sin avisos.

## 2026-12-08 — Supabase: región São Paulo y pool de conexiones
- Primer proyecto de Supabase: quedó en Ohio (`us-east-2`), porque el formulario solo
  ofrece zonas generales ("Americas") y la región exacta está en "Advanced configuration".
  Medido desde Paraguay: conectar ~1.200 ms, cada consulta ~200 ms (3-4 s por página).
  Se borró y se creó otro en **São Paulo** (`sa-east-1`): conectar ~300 ms, consulta ~42 ms.
  Al crearlo: desmarcado "Expose new tables... to the Data API" y marcado "Enable RLS on
  new tables automatically" (dos barreras más, además de las del código).
- Errores al escribir `DATABASE_URL`: quedaron partes del ejemplo (`xxxxx`, `aws-...`) y
  los corchetes de `[YOUR-PASSWORD]`. Lección: copiar la dirección completa desde
  "Connect → Session pooler" y quitar los corchetes. Una contraseña con símbolos debe ir
  codificada en la dirección (`urllib.parse.quote`).
- **Pool de conexiones** (`psycopg_pool`, dependencia nueva vía `psycopg[binary,pool]`):
  `crear_pool` en `db.py` deja de 1 a 4 conexiones abiertas y las reutiliza, así los
  ~300 ms de conectarse se pagan una vez y no en cada página. Antes de prestar una
  conexión comprueba que siga viva. En los tests no se usa (cientos de apps → cientos de
  pools); un test dedicado lo enciende y comprueba que las conexiones se reutilizan y vuelven.
- 296 tests pasan, cobertura 100 %, Bandit sin avisos.

## 2026-12-08 — Publicación, fase 3 (3/3): los datos reales, en Supabase
- `app/migrar_sqlite.py` (copia única): abre el SQLite en solo lectura, copia cuentas y
  datos en una transacción, compara filas y suma de montos por cuenta antes de confirmar,
  y se niega si el destino ya tiene cuentas o hay datos sin dueño. Nunca muestra montos.
  9 tests con datos inventados (incluida una copia que "pierde" una fila: se detecta y no
  se guarda nada).
  - Bandit: otra falsa alarma B608 (nombre de tabla de una lista fija), marcada y explicada.
- Copia real: se cerró la app, respaldo en `datos/respaldo-antes-supabase.sqlite` y
  `uv run python -m app.migrar_sqlite` → 1 cuenta, 1 movimiento, 0 presupuestos, 1 fijo;
  filas y totales coinciden.
- Verificado en Supabase: las 4 tablas con RLS activado y sin permisos para `anon` ni
  `authenticated`.
- Medido con la app real (pool, São Paulo): inicio ~525 ms (la primera visita ~820 ms,
  abre la conexión); fijos, presupuestos, evolución y CSV 200-260 ms. Si el inicio se
  siente lento, juntar algunas de sus consultas.
- README: cómo crear el proyecto en Supabase y escribir `DATABASE_URL`. **Fase 3 terminada.**

## 2026-12-08 — Publicación, fase 4 (1/4): la app lista para Vercel
- El usuario prefirió **Vercel** (plan Hobby gratis, sin tarjeta) a Fly.io. Se eligió la región
  São Paulo (`gru1`), junto a la base de Supabase. Vercel no tiene un servidor siempre
  encendido: "despierta" la app en cada visita (la primera tras un rato tarda más).
- `wsgi.py`: la entrada que busca Vercel → `create_app({"PRODUCCION": True})`.
- `preparar_produccion` (`app/seguridad.py`): `SECRET_KEY` y `CODIGO_INVITACION` salen de las
  variables del servidor y, si faltan, la app no arranca (nunca se inventa la clave ni queda
  el registro abierto); cookies `Secure`; `ProxyFix` para saber que la visita vino por HTTPS.
  En producción no se crean tablas (sería lento en cada arranque) ni se usa pool.
- HSTS en toda respuesta por HTTPS (la app local por http:// no lo envía).
- `app/static/` → `public/static/` (Vercel sirve `public/` sin pasar por Python; la
  dirección `/static/...` no cambió). `vercel.json` les agrega `nosniff` y HSTS.
- Código de invitación al crear cuenta (`hmac.compare_digest`, sin pistas por el tiempo).
  Sin `CODIGO_INVITACION` (en la computadora) no se pide.
- Supabase: en Vercel se usa el *transaction pooler* (puerto 6543), que no admite consultas
  preparadas → `prepare_threshold=None` en todas las conexiones (`OPCIONES_DE_CONEXION`).
- `.python-version` = 3.14 (Vercel usaría 3.12 por defecto).
- 321 tests pasan (16 nuevos: `tests/test_produccion.py` y los de invitación), cobertura 100 %,
  Bandit sin avisos.

## 2026-12-08 — Publicación, fase 4 (2/4): la beta, en internet
- Publicada en https://gestor-finanzas-dusky.vercel.app (Vercel Hobby, región `gru1`).
- Primer intento: error 500 `FUNCTION_INVOCATION_FAILED`. En **Logs** del proyecto:
  `RuntimeError: Falta CODIGO_INVITACION` (la protección de `preparar_produccion` funcionó).
  Causa: se usó **Import .env** con el `.env` local, que subió `TEST_DATABASE_URL` y la
  clave local, y no tenía el código. Solución: cargar a mano solo `DATABASE_URL`
  (transaction pooler, 6543), `SECRET_KEY` (nueva) y `CODIGO_INVITACION`, borrar
  `TEST_DATABASE_URL` y **Redeploy** (las variables solo se aplican al volver a publicar).
  Lección: nunca usar "Import .env" con el `.env` de la computadora.
- Comprobado: todas las cabeceras de seguridad, cookie `Secure; HttpOnly; SameSite=Lax`,
  HSTS, "Crear cuenta" pide el código. Con una cuenta temporal inventada (borrada después):
  crear cuenta 0,76 s; inicio, fijos, presupuestos, evolución y CSV 0,25-0,31 s (más rápido
  que la app local, porque Vercel está al lado de Supabase).

## 2026-12-08 — La app en el celular
- En el celular la página se veía achicada: tarjetas angostas, campos que se salían, el
  saldo apretado. Reproducido en un navegador de 390 px (Playwright, base de pruebas con
  datos inventados): la página medía 430 px. Causa: `label.ancho { grid-column: span 2 }`
  obligaba a 2 columnas donde solo cabe 1, y el celular achicaba todo para que entrara.
- Arreglo en `estilos.css`, solo para pantallas de hasta 600 px (la computadora no cambia):
  la descripción ocupa la fila (`1 / -1`), saldo en columna, menos relleno, título más chico,
  presupuestos que pasan a 2 renglones, tablas que se deslizan de lado, y en la tabla de
  movimientos se oculta la descripción (`.descripcion`) para que el monto entre sin deslizar.
- Comprobado: ningún elemento más ancho que la pantalla en inicio, fijos, presupuestos,
  evolución y editar. 323 tests pasan.
- Lección: una copia de la app sin `--debug` no relee las plantillas; reiniciarla tras cambiarlas.

## 2026-12-08 — Instalarla en el celular (PWA)
- La idea del usuario es tener una app descargable. Primer paso, sin tiendas: PWA, la
  página se instala con "Agregar a pantalla de inicio" y se abre a pantalla completa.
- `public/static/manifest.webmanifest`: nombre ("Finanzas" bajo el icono), `start_url` `/`,
  `display: standalone`, colores del modo oscuro. En `base.html`: manifest,
  `apple-touch-icon`, título para iPhone y `theme-color`.
- Iconos `icono-180/192/512.png` generados desde `icono-app.svg` (cuadrado sin esquinas,
  el celular las redondea; ₲ dentro de la zona segura) con el navegador de Playwright.
- Sin service worker (modo sin conexión): la app necesita internet igual (Supabase) y
  guardar páginas con datos financieros en el celular agrega riesgo sin mucho beneficio.
- 5 tests nuevos (enlaces, manifiesto servido sin sesión y con su tipo, PNG del tamaño
  justo). 328 tests pasan.
- La app instalada guarda su propia sesión: hay que entrar una vez dentro de ella.
