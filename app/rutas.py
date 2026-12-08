"""Las páginas de la aplicación (qué pasa al visitar cada dirección)."""

from datetime import date

from flask import (
    Response,
    abort,
    current_app,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from flask_login import current_user

from app.db import (
    actualizar_fijo,
    actualizar_movimiento,
    agregar_fijo,
    agregar_movimiento,
    borrar_fijo,
    borrar_movimiento,
    borrar_presupuesto,
    calcular_saldo,
    conectar,
    es_mes_valido,
    gastos_por_categoria,
    guardar_presupuesto,
    listar_categorias,
    listar_fijos,
    listar_movimientos,
    listar_presupuestos,
    meses_registrados,
    obtener_fijo,
    obtener_movimiento,
    presupuestos_con_gasto,
    resumir,
    totales_por_mes,
)
from app.dinero import formatear_monto, leer_monto, separar_miles
from app.evolucion import armar_filas, promedio, ultimos_meses
from app.exportar import generar_csv
from app.fijos import meses_faltantes
from app.presupuestos import evaluar

# Sugerencias para el campo "categoría" (se puede escribir cualquier otra).
CATEGORIAS_SUGERIDAS = [
    "Sueldo", "Comida", "Supermercado", "Transporte", "Vivienda",
    "Servicios", "Salud", "Educación", "Ocio", "Otros",
]

MESES = [
    "enero", "febrero", "marzo", "abril", "mayo", "junio", "julio",
    "agosto", "septiembre", "octubre", "noviembre", "diciembre",
]


def nombre_mes(mes):
    """ "2026-12" → "diciembre de 2026" """
    anio, numero = mes.split("-")
    return f"{MESES[int(numero) - 1]} de {anio}"


def mes_corto(mes):
    """ "2026-12" → "dic 2026" (para las etiquetas del gráfico, donde hay poco espacio)."""
    anio, numero = mes.split("-")
    return f"{MESES[int(numero) - 1][:3]} {anio}"


def hoy():
    """La fecha de hoy. Los tests pueden fijar otra con la opción "HOY" de la app,
    así se puede probar, por ejemplo, qué pasa el día 3 o el día 7 de un mes."""
    return current_app.config.get("HOY") or date.today()


def usuario_actual():
    """El id de la cuenta que entró. Toda lectura o cambio de datos va con este id,
    así cada persona solo ve y toca lo suyo."""
    return current_user.id


def obtener_conexion():
    """Una conexión por visita (del pool, si la app tiene uno), reutilizada durante la visita."""
    if "conexion" not in g:
        pool = current_app.extensions.get("pool")
        g.conexion = pool.getconn() if pool else conectar(current_app.config["BASE_DE_DATOS"])
    return g.conexion


def cerrar_conexion(error=None):
    """Flask llama a esta función al terminar cada visita."""
    conexion = g.pop("conexion", None)
    if conexion is None:
        return
    pool = current_app.extensions.get("pool")
    if pool:
        # Lo guardado ya se confirmó (commit); se descarta lo que quedara a medias
        # y la conexión vuelve al pool, lista para la próxima visita.
        conexion.rollback()
        pool.putconn(conexion)
    else:
        conexion.close()


def leer_formulario(datos):
    """Saca del formulario los datos de un movimiento.

    Devuelve (tipo, monto, fecha, categoria, descripcion).
    Lanza ValueError si el monto no es válido; el resto lo valida db.py.
    """
    return (
        datos.get("tipo", ""),
        leer_monto(datos.get("monto", "")),
        datos.get("fecha", ""),
        datos.get("categoria", ""),
        datos.get("descripcion", ""),
    )


def leer_formulario_fijo(datos):
    """Saca del formulario los datos de un movimiento fijo.

    Devuelve (nombre, tipo, categoria, monto, desde_mes).
    Lanza ValueError si el monto no es válido; el resto lo valida db.py.
    """
    return (
        datos.get("nombre", ""),
        datos.get("tipo", ""),
        datos.get("categoria", ""),
        leer_monto(datos.get("monto", "")),
        datos.get("desde_mes", ""),
    )


def leer_filtros():
    """Lee los filtros de la dirección (por ejemplo /?mes=2026-12&categoria=Comida).

    Devuelve (mes, categoria, aviso). None significa "sin filtrar".
    - Sin "mes" en la dirección → el mes actual.
    - "mes" vacío (/?mes=) → todos los meses.
    - "mes" inválido → todos los meses y un aviso.
    """
    aviso = None
    mes = request.args.get("mes")
    if mes is None:
        mes = hoy().strftime("%Y-%m")
    elif mes == "":
        mes = None
    elif not es_mes_valido(mes):
        aviso = f"Mes no válido: {mes!r}. Se muestran todos los meses."
        mes = None

    categoria = request.args.get("categoria") or None  # "" = todas
    return mes, categoria, aviso


def datos_grafico(conexion, mes, categoria):
    """Gastos por categoría para el gráfico, con el monto ya escrito en guaraníes.

    El formato del dinero se decide aquí (en Python) y no en JavaScript,
    para que haya un solo lugar donde cambiarlo.
    """
    return [
        dict(fila, texto=formatear_monto(fila["total"]))
        for fila in gastos_por_categoria(conexion, usuario_actual(), mes, categoria)
    ]


def ir_al_mes_de(fecha):
    """Redirige a la página principal mostrando el mes de esa fecha (AAAA-MM-DD)."""
    # Redirigir tras guardar evita que al recargar la página (F5)
    # se envíe el formulario otra vez y se duplique el movimiento.
    return redirect(url_for("inicio", mes=fecha[:7]))


def revisar_fijos(conexion):
    """Revisa los movimientos fijos (por ejemplo el sueldo).

    Devuelve (botones, faltantes):
    - botones: un botón "Cobrar"/"Pagar" por fijo, para el panel del saldo. Al pulsarlo
      se abre un formulario con la fecha propuesta: hoy, o el día 1 del mes olvidado
      si el de este mes ya está. `hecho` es True si no falta ningún mes (no hay botón).
    - faltantes: por cada fijo, los meses ya terminados en los que no se registró.
    """
    mes_actual = hoy().strftime("%Y-%m")
    botones, faltantes = [], []
    for fijo in listar_fijos(conexion, usuario_actual()):
        if fijo["desde_mes"] > mes_actual:
            continue  # empieza más adelante: todavía nada que hacer
        registrados = meses_registrados(conexion, usuario_actual(), fijo["tipo"], fijo["categoria"])
        faltan = meses_faltantes(fijo, registrados, hoy())
        falta_este_mes = mes_actual not in registrados
        # Fecha propuesta: hoy; si este mes ya está, el día 1 del primer mes olvidado.
        if falta_este_mes:
            fecha = hoy().isoformat()
        elif faltan:
            fecha = f"{faltan[0]}-01"
        else:
            fecha = None  # todo al día: no hay formulario

        es_ingreso = fijo["tipo"] == "ingreso"
        monto = formatear_monto(fijo["monto"] if es_ingreso else -fijo["monto"])
        botones.append(dict(
            fijo,
            hecho=not falta_este_mes and not faltan,
            texto=f"{'Cobrar' if es_ingreso else 'Pagar'} {fijo['nombre'].lower()} · {monto}",
            confirmar="Confirmar cobro" if es_ingreso else "Confirmar pago",
            etiqueta_fecha="Fecha del cobro" if es_ingreso else "Fecha del pago",
            hecho_texto=(f"{fijo['nombre']} de {MESES[hoy().month - 1]} "
                         f"{'cobrado' if es_ingreso else 'pagado'} ✓"),
            fecha=fecha,
            fecha_minima=f"{fijo['desde_mes']}-01",
            fecha_maxima=hoy().isoformat(),
        ))

        if faltan:
            faltantes.append({
                "nombre": fijo["nombre"],
                "meses": [{"mes": m, "nombre": nombre_mes(m)} for m in faltan],
            })
    return botones, faltantes


def validar_fecha_de_cobro(conexion, fijo, texto):
    """Comprueba la fecha elegida al pulsar "Cobrar"/"Pagar". Lanza ValueError si no sirve.

    - Debe ser una fecha real (AAAA-MM-DD).
    - No puede ser posterior a hoy ni anterior al mes en que empieza el fijo.
    - Ese mes no puede estar ya registrado (así nunca se suma dos veces).
    """
    try:
        fecha = date.fromisoformat(texto)
    except ValueError:
        raise ValueError(f"Fecha no válida: {texto!r}. Elige un día del calendario.") from None
    if fecha > hoy():
        raise ValueError("La fecha no puede ser posterior a hoy.")
    mes = texto[:7]
    if mes < fijo["desde_mes"]:
        raise ValueError(
            f"La fecha no puede ser anterior a {nombre_mes(fijo['desde_mes'])}, "
            f"cuando empieza {fijo['nombre']}."
        )
    if mes in meses_registrados(conexion, usuario_actual(), fijo["tipo"], fijo["categoria"]):
        raise ValueError(f"{fijo['nombre']} de {nombre_mes(mes)} ya está registrado.")


def mostrar_inicio(formulario=None, error=None, codigo=200, error_cobro=None, error_salario=None):
    """Dibuja la página principal: saldo, formulario, filtros y movimientos."""
    conexion = obtener_conexion()
    mes, categoria, aviso = leer_filtros()
    categorias_usadas = listar_categorias(conexion, usuario_actual())
    # Los presupuestos son mensuales: solo se evalúan cuando se mira un mes concreto.
    presupuestos = []
    if mes:
        presupuestos = [
            evaluar(p["categoria"], p["presupuesto"], p["gastado"])
            for p in presupuestos_con_gasto(conexion, usuario_actual(), mes, categoria)
        ]
    botones, faltantes = revisar_fijos(conexion)
    # Primera vez: sin ningún ingreso fijo, el panel ofrece "Registrar salario".
    falta_salario = not any(f["tipo"] == "ingreso" for f in listar_fijos(conexion, usuario_actual()))
    if formulario is None:
        # Valores iniciales del formulario: un gasto con fecha de hoy.
        formulario = {"tipo": "gasto", "fecha": hoy().isoformat()}

    html = render_template(
        "inicio.html",
        saldo=calcular_saldo(conexion, usuario_actual()),
        formulario=formulario,
        error=error,
        categorias=CATEGORIAS_SUGERIDAS,
        # Filtros y lo que se ve con ellos
        mes=mes,
        nombre_mes=nombre_mes(mes) if mes else None,
        categoria=categoria,
        aviso=aviso,
        categorias_usadas=categorias_usadas,
        movimientos=listar_movimientos(conexion, usuario_actual(), mes, categoria),
        resumen=resumir(conexion, usuario_actual(), mes, categoria),
        grafico=datos_grafico(conexion, mes, categoria),
        # Si no hay ninguna categoría usada, la base de datos está vacía.
        hay_movimientos=bool(categorias_usadas),
        presupuestos=presupuestos,
        superados=[p["categoria"] for p in presupuestos if p["estado"] == "superado"],
        botones=botones,
        # {"id": id del fijo, "mensaje": ...} si falló el formulario de "Cobrar".
        error_cobro=error_cobro,
        falta_salario=falta_salario,
        error_salario=error_salario,
        faltantes=faltantes,
    )
    return html, codigo


def mostrar_edicion(id_movimiento, formulario, error=None, codigo=200):
    """Dibuja la página para editar un movimiento."""
    html = render_template(
        "editar.html",
        id_movimiento=id_movimiento,
        formulario=formulario,
        error=error,
        categorias=CATEGORIAS_SUGERIDAS,
    )
    return html, codigo


def mostrar_presupuestos(error=None, formulario=None, codigo=200):
    """Dibuja la página de presupuestos: los que hay y el formulario para añadir."""
    conexion = obtener_conexion()
    presupuestos = [
        dict(p, monto_texto=separar_miles(p["monto"])) for p in listar_presupuestos(conexion, usuario_actual())
    ]
    # Sugerencias: las categorías ya usadas más las sugeridas, sin repetir.
    sugerencias = sorted(set(listar_categorias(conexion, usuario_actual())) | set(CATEGORIAS_SUGERIDAS))
    html = render_template(
        "presupuestos.html",
        presupuestos=presupuestos,
        categorias=sugerencias,
        error=error,
        formulario=formulario or {},
    )
    return html, codigo


def mostrar_fijos(error=None, formulario=None, codigo=200):
    """Dibuja la página de movimientos fijos: los que hay y el formulario para añadir."""
    conexion = obtener_conexion()
    if formulario is None:
        formulario = {"tipo": "ingreso", "desde_mes": hoy().strftime("%Y-%m")}
    html = render_template(
        "fijos.html",
        fijos=[dict(f, nombre_desde=nombre_mes(f["desde_mes"])) for f in listar_fijos(conexion, usuario_actual())],
        categorias=sorted(set(listar_categorias(conexion, usuario_actual())) | set(CATEGORIAS_SUGERIDAS)),
        error=error,
        formulario=formulario,
    )
    return html, codigo


def mostrar_edicion_fijo(id_fijo, formulario, error=None, codigo=200):
    """Dibuja la página para cambiar un movimiento fijo."""
    html = render_template(
        "fijo_editar.html",
        id_fijo=id_fijo,
        formulario=formulario,
        error=error,
        categorias=sorted(set(listar_categorias(obtener_conexion(), usuario_actual())) | set(CATEGORIAS_SUGERIDAS)),
    )
    return html, codigo


def registrar_rutas(app):
    app.teardown_appcontext(cerrar_conexion)

    @app.route("/")
    def inicio():
        return mostrar_inicio()

    @app.route("/nuevo", methods=["POST"])
    def nuevo():
        try:
            datos = leer_formulario(request.form)
            agregar_movimiento(obtener_conexion(), usuario_actual(), *datos)
        except ValueError as error:
            # Volver a mostrar la página con el mensaje y lo que el usuario escribió.
            return mostrar_inicio(formulario=request.form, error=str(error), codigo=400)
        return ir_al_mes_de(datos[2])  # datos[2] es la fecha

    @app.route("/editar/<int:id_movimiento>", methods=["GET", "POST"])
    def editar(id_movimiento):
        conexion = obtener_conexion()
        movimiento = obtener_movimiento(conexion, usuario_actual(), id_movimiento)
        if movimiento is None:
            abort(404)  # 404 = "no encontrado"

        if request.method == "GET":
            # Rellenar el formulario con los datos actuales.
            formulario = dict(movimiento, monto=separar_miles(movimiento["monto"]))
            return mostrar_edicion(id_movimiento, formulario)

        try:
            datos = leer_formulario(request.form)
            actualizar_movimiento(conexion, usuario_actual(), id_movimiento, *datos)
        except ValueError as error:
            return mostrar_edicion(id_movimiento, request.form, str(error), codigo=400)
        return ir_al_mes_de(datos[2])

    # Solo POST: borrar únicamente con el botón, nunca al visitar un enlace.
    @app.route("/borrar/<int:id_movimiento>", methods=["POST"])
    def borrar(id_movimiento):
        conexion = obtener_conexion()
        movimiento = obtener_movimiento(conexion, usuario_actual(), id_movimiento)
        if movimiento is None:
            abort(404)
        borrar_movimiento(conexion, usuario_actual(), id_movimiento)
        return ir_al_mes_de(movimiento["fecha"])

    # ---------- Exportar ----------

    @app.route("/exportar.csv")
    def exportar():
        """Descarga los movimientos que se ven con los filtros actuales."""
        mes, categoria, _aviso = leer_filtros()
        movimientos = listar_movimientos(obtener_conexion(), usuario_actual(), mes, categoria)
        nombre = f"movimientos-{mes or 'todos'}.csv"
        return Response(
            generar_csv(movimientos),
            mimetype="text/csv",
            # "attachment" hace que el navegador lo descargue en vez de mostrarlo.
            headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
        )

    # ---------- Movimientos fijos ----------

    @app.route("/fijos", methods=["GET", "POST"])
    def fijos():
        if request.method == "GET":
            return mostrar_fijos()
        try:
            agregar_fijo(obtener_conexion(), usuario_actual(), *leer_formulario_fijo(request.form))
        except ValueError as error:
            return mostrar_fijos(str(error), request.form, codigo=400)
        return redirect(url_for("fijos"))

    @app.route("/fijos/<int:id_fijo>", methods=["GET", "POST"])
    def editar_fijo(id_fijo):
        conexion = obtener_conexion()
        fijo = obtener_fijo(conexion, usuario_actual(), id_fijo)
        if fijo is None:
            abort(404)
        if request.method == "GET":
            formulario = dict(fijo, monto=separar_miles(fijo["monto"]))
            return mostrar_edicion_fijo(id_fijo, formulario)
        try:
            actualizar_fijo(conexion, usuario_actual(), id_fijo, *leer_formulario_fijo(request.form))
        except ValueError as error:
            return mostrar_edicion_fijo(id_fijo, request.form, str(error), codigo=400)
        return redirect(url_for("fijos"))

    @app.route("/fijos/<int:id_fijo>/borrar", methods=["POST"])
    def borrar_fijo_web(id_fijo):
        if not borrar_fijo(obtener_conexion(), usuario_actual(), id_fijo):
            abort(404)
        return redirect(url_for("fijos"))

    @app.route("/fijos/<int:id_fijo>/registrar", methods=["POST"])
    def registrar_fijo(id_fijo):
        """El formulario del botón "Cobrar"/"Pagar": lo registra con la fecha elegida.

        Si ese mes ya está registrado, no suma nada y muestra un error:
        así un doble clic, o elegir otra fecha del mismo mes, nunca lo duplica.
        """
        conexion = obtener_conexion()
        fijo = obtener_fijo(conexion, usuario_actual(), id_fijo)
        if fijo is None:
            abort(404)
        fecha = request.form.get("fecha", "")
        try:
            validar_fecha_de_cobro(conexion, fijo, fecha)
        except ValueError as error:
            return mostrar_inicio(codigo=400, error_cobro={"id": id_fijo, "mensaje": str(error)})
        agregar_movimiento(
            conexion, usuario_actual(),
            fijo["tipo"], fijo["monto"], fecha, fijo["categoria"], fijo["nombre"],
        )
        return ir_al_mes_de(fecha)

    @app.route("/salario", methods=["POST"])
    def registrar_salario():
        """La primera vez: guarda el salario como fijo mensual (nombre y categoría "Sueldo").

        Desde el mes actual; después aparece el botón "Cobrar sueldo".
        Si ya hay un salario, no crea otro (se cambia con "Cambiar monto").
        """
        conexion = obtener_conexion()
        if any(f["tipo"] == "ingreso" for f in listar_fijos(conexion, usuario_actual())):
            return redirect(url_for("inicio"))
        try:
            monto = leer_monto(request.form.get("monto", ""))
        except ValueError as error:
            return mostrar_inicio(codigo=400, error_salario=str(error))
        agregar_fijo(conexion, usuario_actual(), "Sueldo", "ingreso", "Sueldo", monto, hoy().strftime("%Y-%m"))
        return redirect(url_for("inicio"))

    # ---------- Evolución (comparar meses) ----------

    @app.route("/evolucion")
    def evolucion():
        # Solo dos opciones: 6 o 12 meses. Cualquier otro valor → 6.
        cantidad = 12 if request.args.get("meses") == "12" else 6
        meses = ultimos_meses(hoy(), cantidad)
        totales = totales_por_mes(obtener_conexion(), usuario_actual(), meses[0], meses[-1])
        filas = armar_filas(totales, meses)
        # Datos para el gráfico, con el dinero ya escrito en guaraníes.
        grafico = [
            {
                "mes": mes_corto(fila["mes"]),
                "ingresos": fila["ingresos"],
                "gastos": fila["gastos"],
                "texto_ingresos": formatear_monto(fila["ingresos"]),
                "texto_gastos": formatear_monto(fila["gastos"]),
            }
            for fila in filas
        ]
        return render_template(
            "evolucion.html",
            cantidad=cantidad,
            filas=filas,
            promedio=promedio(filas),
            grafico=grafico,
            hay_datos=bool(totales),
            nombre_mes=nombre_mes,
        )

    # ---------- Presupuestos ----------

    @app.route("/presupuestos", methods=["GET", "POST"])
    def presupuestos():
        if request.method == "GET":
            return mostrar_presupuestos()

        try:
            monto = leer_monto(request.form.get("monto", ""))
            guardar_presupuesto(obtener_conexion(), usuario_actual(), request.form.get("categoria", ""), monto)
        except ValueError as error:
            return mostrar_presupuestos(str(error), request.form, codigo=400)
        return redirect(url_for("presupuestos"))

    # La categoría va en el formulario (no en la dirección) porque puede tener espacios.
    @app.route("/presupuestos/borrar", methods=["POST"])
    def borrar_presupuesto_web():
        if not borrar_presupuesto(obtener_conexion(), usuario_actual(), request.form.get("categoria", "")):
            abort(404)
        return redirect(url_for("presupuestos"))
