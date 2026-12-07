// Gráfico de gastos por categoría, con Chart.js (app/static/vendor/).
// Los datos los prepara Python (rutas.py → datos_grafico) con el dinero ya formateado.
// Estilo según docs/guia-de-estilo.md: barras en tinta, la mayor resaltada en azul (el acento).

(function () {
  const lienzo = document.getElementById("grafico-gastos");
  const fuente = document.getElementById("datos-grafico");
  if (!lienzo || !fuente || typeof Chart === "undefined") return;

  // [{categoria, total, texto}, ...] ordenado de mayor a menor gasto
  const datos = JSON.parse(fuente.textContent);

  // Leer los colores de las variables CSS, así el gráfico sigue la guía de estilo.
  let grafico = null;

  // Dibuja el gráfico con los colores actuales (los lee de las variables CSS).
  // Se vuelve a llamar al cambiar entre modo claro y oscuro.
  function dibujar() {
    if (grafico) grafico.destroy();
    const css = getComputedStyle(document.documentElement);
    const color = (nombre) => css.getPropertyValue(nombre).trim();
    const tinta = color("--tinta");
    const acento = color("--acento");
    const ceniza = color("--ceniza");
    const linea = color("--linea");

    // Alto según la cantidad de categorías: unos 44px por barra.
    lienzo.parentElement.style.height = Math.max(120, datos.length * 44 + 24) + "px";

    // Quien pide "reducir movimiento" en su sistema ve el gráfico sin animación.
    const sinMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    Chart.defaults.font.family = getComputedStyle(document.body).fontFamily;
    Chart.defaults.color = ceniza;

    grafico = new Chart(lienzo, {
      type: "bar",
      data: {
        // Cada etiqueta lleva el monto, así se lee sin pasar el ratón: "Comida  ₲ 45.000"
        labels: datos.map((d) => [d.categoria, d.texto]),
        datasets: [
          {
            data: datos.map((d) => d.total),
            // La primera barra (la de más gasto) en azul; el resto en tinta.
            backgroundColor: datos.map((_, i) => (i === 0 ? acento : tinta)),
            borderRadius: 6,
            barThickness: 20,
          },
        ],
      },
      options: {
        indexAxis: "y", // barras horizontales: los nombres largos se leen mejor
        responsive: true,
        maintainAspectRatio: false,
        animation: sinMovimiento ? false : { duration: 400, easing: "easeOutQuart" },
        plugins: {
          legend: { display: false },
          tooltip: {
            backgroundColor: tinta,
            displayColors: false,
            callbacks: {
              title: (items) => datos[items[0].dataIndex].categoria,
              label: (item) => datos[item.dataIndex].texto, // "₲ 45.000"
            },
          },
        },
        scales: {
          // El eje de los montos no muestra números: el monto ya va en cada etiqueta.
          x: { beginAtZero: true, ticks: { display: false }, grid: { color: linea }, border: { display: false } },
          y: { grid: { display: false }, border: { color: linea }, ticks: { color: tinta } },
        },
      },
    });
  }

  dibujar();
  document.addEventListener("tema-cambiado", dibujar);
})();
