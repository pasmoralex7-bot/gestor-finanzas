# Requisitos: Gestor de finanzas personales

## Versión 1 (mínimo funcional)
- [x] Registrar un ingreso: cantidad, fecha, categoría, descripción.
- [x] Registrar un gasto: cantidad, fecha, categoría, descripción.
- [x] Ver la lista de movimientos.
- [x] Editar y borrar un movimiento.
- [x] Ver el saldo total (ingresos − gastos).
- [x] Los datos se guardan y siguen ahí al cerrar la app.

## Versión 2 (completa: 2026-12-07)
- [x] Filtrar por mes y por categoría.
- [x] Resumen mensual: total de ingresos, gastos y ahorro.
- [x] Gráficos de gastos por categoría.
- [x] Presupuestos por categoría con aviso al superarlos.
- [x] Exportar a Excel/CSV (CSV que Excel abre directamente).

## Versión 3 (en curso)
- [x] Movimientos fijos (ej. sueldo de ₲ 3.000.000): botón "Cobrar sueldo" en el panel
      del saldo que abre un formulario para elegir la fecha y confirmar (una vez por mes),
      y aviso si algún mes ya terminado quedó sin registrar. La primera vez, botón
      "Registrar salario" para cargar el monto; luego "Cambiar monto" para editarlo.
- [x] Comparar meses (página Evolución): ingresos, gastos, balance y % de ahorro de los
      últimos 6 o 12 meses, con gráfico y promedio.
- [x] Icono de la pestaña.
- [ ] Ideas: importar CSV del banco, gastos automáticos desde
      Gmail (recibos de Bolt; pospuesto, ver bitácora).

## Preguntas resueltas (2026-12-07)
- ¿App web, de escritorio o de terminal? → **Web local.**
- ¿Una o varias monedas? → **Una: guaraníes (₲).**
- ¿Solo para mí o con varios usuarios? → **Solo para mí.**
