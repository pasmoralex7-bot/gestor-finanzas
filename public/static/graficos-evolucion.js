// Gráfico de la página Evolución: ingresos y gastos de cada mes, uno al lado del otro.
// Los datos los prepara Python (rutas.py → evolucion) con el dinero ya formateado.
// Colores según docs/guia-de-estilo.md: verde y rojo apagados, solo para el dinero.

(function () {
  const lienzo = document.getElementById("grafico-evolucion");
  const fuente = document.getElementById("datos-evolucion");
  if (!lienzo || !fuente || typeof Chart === "undefined") return;

  // [{mes, ingresos, gastos, texto_ingresos, texto_gastos}, ...] del mes más viejo al actual
  const datos = JSON.parse(fuente.textContent);

  let grafico = null;

  // Dibuja el gráfico con los colores actuales (los lee de las variables CSS).
  // Se vuelve a llamar al cambiar entre modo claro y oscuro.
  function dibujar() {
    if (grafico) grafico.destroy();
    const css = getComputedStyle(document.documentElement);
    const color = (nombre) => css.getPropertyValue(nombre).trim();
    const tinta = color("--tinta");
    const linea = color("--linea");

    const sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.color = color("--ceniza");

    const serie = (nombre, campo, colorBarra) => ({
      label: nombre,
      data: datos.map((d) => d[campo]),
      backgroundColor: colorBarra,
      borderRadius: 6,
      maxBarThickness: 24,
    });

    grafico = new Chart(lienzo, {
      type: "bar",
      data: {
        labels: datos.map((d) => d.mes),
        datasets: [
          serie("Ingresos", "ingresos", color("--ingreso")),
          serie("Gastos", "gastos", color("--gasto")),
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: sinMovimiento ? false : { duration: 400, easing: "easeOutQuart" },
        plugins: {
          legend: { position: "bottom", labels: { boxWidth: 12, boxHeight: 12 } },
          tooltip: {
            backgroundColor: tinta,
            callbacks: {
              // "Ingresos: ₲ 3.000.000" (el texto viene de Python)
              label: (item) => {
                const d = datos[item.dataIndex];
                const texto = item.datasetIndex === 0 ? d.texto_ingresos : d.texto_gastos;
                return `${item.dataset.label}: ${texto}`;
              },
            },
          },
        },
        scales: {
          // Sin números en el eje: los montos exactos están en la tabla de abajo.
          y: { beginAtZero: true, ticks: { display: false }, grid: { color: linea }, border: { display: false } },
          x: { grid: { display: false }, border: { color: linea }, ticks: { color: tinta } },
        },
      },
    });
  }

  dibujar();
  document.addEventListener("tema-cambiado", dibujar);
})();
