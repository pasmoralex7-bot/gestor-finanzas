# Guía de estilo — Gestor de finanzas

Estilo "revista financiera": páginas casi en blanco y negro, bordes finos en vez de
sombras, un solo grosor de letra y **un único color de acento** (azul `#316be8`; antes era amarillo flúor) para
las acciones. Adaptado de una guía de estilo de referencia de una fintech (2026-12-07);
se toma solo el estilo, nunca nombres ni logos de terceros.

Los valores viven como variables CSS al principio de `app/static/estilos.css`.
**Usar siempre las variables**, nunca colores o medidas sueltas.

## Colores

| Variable | Valor | Uso |
|---|---|---|
| `--acento` | `#316be8` | **Solo** acciones principales (botón Guardar) y estados activos. Nunca de fondo decorativo. Hover: `--acento-hover` `#2557c9`. |
| `--sobre-acento` | `#ffffff` | Texto encima del acento (contraste 4,8:1). |
| `--tinta` | `#0c0a08` | Texto principal, títulos. |
| `--obsidiana` | `#1a1919` | Paneles oscuros (la tarjeta del saldo total). |
| `--papel` | `#ffffff` | Tarjetas. |
| `--hueso` | `#f4f2f0` | Fondo de la página, cajas suaves, hover de enlaces. |
| `--ceniza` | `#6d6c6b` | Texto secundario, etiquetas. |
| `--linea` | `#e5e7eb` | Bordes de tarjetas y separadores (1px). |
| `--humo` | `#d3d3d3` | Bordes de campos de formulario. |

### Excepción decidida: ingresos y gastos
La guía original solo admite un acento, pero en finanzas el color ayuda a leer rápido
si algo suma o resta. Decisión del usuario: **verde y rojo apagados**, solo para dinero.

| Variable | Valor | Uso |
|---|---|---|
| `--ingreso` | `#2d6a3e` | Montos de ingreso y balances positivos (sobre fondo claro). |
| `--gasto` | `#a8322d` | Montos de gasto, balances negativos y el botón Borrar. |
| `--gasto-sobre-oscuro` | `#ff9b91` | Saldo negativo sobre el panel oscuro (contraste suficiente). |

No añadir más colores.

## Tipografía
- **Letra del sistema** (Segoe UI en Windows): no hay que descargar nada.
  La letra original de la guía es de pago; no se usa.
- **Un solo grosor: 400.** Nada de negritas: la jerarquía se marca con el tamaño.
- Números de dinero con `font-variant-numeric: tabular-nums` (cifras del mismo ancho,
  así las columnas de montos quedan alineadas).
- Escala: 12px (etiquetas en MAYÚSCULAS, con `letter-spacing: 0.05em`, color ceniza),
  16px (texto), 24px (títulos de sección), 40px (título de la app), 48px (saldo total).
- Títulos grandes con interlineado ajustado (≈1.05). Texto siempre alineado a la izquierda.

## Formas y espaciado
- Espaciado en múltiplos de 4px: 4, 8, 12, 16, 24, 32, 48.
- Radios: **6px** botones, **10px** campos, **12px** cajas suaves, **16px** tarjetas.
  Ningún otro radio (ni 4px ni píldoras redondas).
- **Sin sombras.** Las tarjetas se separan del fondo con un borde de 1px `--linea`.

## Componentes
- **Tarjeta:** fondo papel, borde 1px línea, radio 16px, relleno 24px.
- **Caja suave** (resumen): fondo hueso, sin borde, radio 12px.
- **Panel oscuro** (saldo total): fondo obsidiana, texto papel.
- **Botón principal:** fondo acento, texto blanco (`--sobre-acento`), radio 6px, alto 44px. Uno por formulario.
- **Botón secundario** (Filtrar): sin fondo, borde 1px tinta, radio 6px.
- **Enlace/botón fantasma** (Editar, Cancelar, Todos los meses): sin fondo ni borde;
  al pasar el ratón, fondo hueso.
- **Borrar:** botón fantasma con texto `--gasto`.
- **Campo de formulario:** fondo papel, borde 1px humo, radio 10px, alto 44px.
- **Foco del teclado:** contorno de 2px tinta (se ve sobre blanco y sobre el azul).

## Movimiento
- Transiciones de 0.3s `ease-out`, solo de colores y fondos. Nada decorativo.
- Respetar `prefers-reduced-motion`: sin transiciones ni animaciones para quien lo pida.

## Gráficos
- Barras en `--tinta`; la barra destacada (la mayor) va en `--acento`.
- Ejes y rejilla en `--linea`, textos en `--ceniza`. Sin sombras ni degradados.
