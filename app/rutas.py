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

from app.db import (
    actualizar_movimiento,
    agregar_movimiento,
    borrar_movimiento,
    borrar_presupuesto,
    calcular_saldo,
    conectar,
    es_mes_valido,
    gastos_por_categoria,
    guardar_presupuesto,
    listar_categorias,
    listar_movimientos,
    listar_presupuestos,
    obtener_movimiento,
    presupuestos_con_gasto,
    resumir,
)
from app.dinero import formatear_monto, leer_monto, separar_miles
from app.exportar import generar_csv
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


def obtener_conexion():
    """Abre la base de datos una vez por visita y la reutiliza durante esa visita."""
    if "conexion" not in g:
        g.conexion = conectar(current_app.config["BASE_DE_DATOS"])
    return g.conexion


def cerrar_conexion(error=None):
    """Flask llama a esta función al terminar cada visita."""
    conexion = g.pop("conexion", None)
    if conexion is not None:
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
        mes = date.today().strftime("%Y-%m")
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
        for fila in gastos_por_categoria(conexion, mes, categoria)
    ]


def ir_al_mes_de(fecha):
    """Redirige a la página principal mostrando el mes de esa fecha (AAAA-MM-DD)."""
    # Redirigir tras guardar evita que al recargar la página (F5)
    # se envíe el formulario otra vez y se duplique el movimiento.
    return redirect(url_for("inicio", mes=fecha[:7]))


def mostrar_inicio(formulario=None, error=None, codigo=200):
    """Dibuja la página principal: saldo, formulario, filtros y movimientos."""
    conexion = obtener_conexion()
    mes, categoria, aviso = leer_filtros()
    categorias_usadas = listar_categorias(conexion)
    # Los presupuestos son mensuales: solo se evalúan cuando se mira un mes concreto.
    presupuestos = []
    if mes:
        presupuestos = [
            evaluar(p["categoria"], p["presupuesto"], p["gastado"])
            for p in presupuestos_con_gasto(conexion, mes, categoria)
        ]
    if formulario is None:
        # Valores iniciales del formulario: un gasto con fecha de hoy.
        formulario = {"tipo": "gasto", "fecha": date.today().isoformat()}

    html = render_template(
        "inicio.html",
        saldo=calcular_saldo(conexion),
        formulario=formulario,
        error=error,
        categorias=CATEGORIAS_SUGERIDAS,
        # Filtros y lo que se ve con ellos
        mes=mes,
        nombre_mes=nombre_mes(mes) if mes else None,
        categoria=categoria,
        aviso=aviso,
        categorias_usadas=categorias_usadas,
        movimientos=listar_movimientos(conexion, mes, categoria),
        resumen=resumir(conexion, mes, categoria),
        grafico=datos_grafico(conexion, mes, categoria),
        # Si no hay ninguna categoría usada, la base de datos está vacía.
        hay_movimientos=bool(categorias_usadas),
        presupuestos=presupuestos,
        superados=[p["categoria"] for p in presupuestos if p["estado"] == "superado"],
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
        dict(p, monto_texto=separar_miles(p["monto"])) for p in listar_presupuestos(conexion)
    ]
    # Sugerencias: las categorías ya usadas más las sugeridas, sin repetir.
    sugerencias = sorted(set(listar_categorias(conexion)) | set(CATEGORIAS_SUGERIDAS))
    html = render_template(
        "presupuestos.html",
        presupuestos=presupuestos,
        categorias=sugerencias,
        error=error,
        formulario=formulario or {},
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
            agregar_movimiento(obtener_conexion(), *datos)
        except ValueError as error:
            # Volver a mostrar la página con el mensaje y lo que el usuario escribió.
            return mostrar_inicio(formulario=request.form, error=str(error), codigo=400)
        return ir_al_mes_de(datos[2])  # datos[2] es la fecha

    @app.route("/editar/<int:id_movimiento>", methods=["GET", "POST"])
    def editar(id_movimiento):
        conexion = obtener_conexion()
        movimiento = obtener_movimiento(conexion, id_movimiento)
        if movimiento is None:
            abort(404)  # 404 = "no encontrado"

        if request.method == "GET":
            # Rellenar el formulario con los datos actuales.
            formulario = dict(movimiento, monto=separar_miles(movimiento["monto"]))
            return mostrar_edicion(id_movimiento, formulario)

        try:
            datos = leer_formulario(request.form)
            actualizar_movimiento(conexion, id_movimiento, *datos)
        except ValueError as error:
            return mostrar_edicion(id_movimiento, request.form, str(error), codigo=400)
        return ir_al_mes_de(datos[2])

    # Solo POST: borrar únicamente con el botón, nunca al visitar un enlace.
    @app.route("/borrar/<int:id_movimiento>", methods=["POST"])
    def borrar(id_movimiento):
        conexion = obtener_conexion()
        movimiento = obtener_movimiento(conexion, id_movimiento)
        if movimiento is None:
            abort(404)
        borrar_movimiento(conexion, id_movimiento)
        return ir_al_mes_de(movimiento["fecha"])

    # ---------- Exportar ----------

    @app.route("/exportar.csv")
    def exportar():
        """Descarga los movimientos que se ven con los filtros actuales."""
        mes, categoria, _aviso = leer_filtros()
        movimientos = listar_movimientos(obtener_conexion(), mes, categoria)
        nombre = f"movimientos-{mes or 'todos'}.csv"
        return Response(
            generar_csv(movimientos),
            mimetype="text/csv",
            # "attachment" hace que el navegador lo descargue en vez de mostrarlo.
            headers={"Content-Disposition": f'attachment; filename="{nombre}"'},
        )

    # ---------- Presupuestos ----------

    @app.route("/presupuestos", methods=["GET", "POST"])
    def presupuestos():
        if request.method == "GET":
            return mostrar_presupuestos()

        try:
            monto = leer_monto(request.form.get("monto", ""))
            guardar_presupuesto(obtener_conexion(), request.form.get("categoria", ""), monto)
        except ValueError as error:
            return mostrar_presupuestos(str(error), request.form, codigo=400)
        return redirect(url_for("presupuestos"))

    # La categoría va en el formulario (no en la dirección) porque puede tener espacios.
    @app.route("/presupuestos/borrar", methods=["POST"])
    def borrar_presupuesto_web():
        if not borrar_presupuesto(obtener_conexion(), request.form.get("categoria", "")):
            abort(404)
        return redirect(url_for("presupuestos"))
