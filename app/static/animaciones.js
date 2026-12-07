// Animaciones con JavaScript (las demás están en estilos.css, sección "Animaciones").
// Contador: los montos con data-contar (saldo y resumen) "cuentan" desde 0 hasta su valor.
// Quien pide "reducir movimiento" en su sistema ve los montos quietos.

(function () {
  if (window.matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  // Igual que formatear_monto en app/dinero.py: 150000 → "₲ 150.000", -75500 → "-₲ 75.500"
  function formatear(monto) {
    const miles = String(Math.abs(monto)).replace(/\B(?=(\d{3})+(?!\d))/g, ".");
    return (monto < 0 ? "-" : "") + "₲ " + miles;
  }

  const DURACION = 900; // milisegundos

  document.querySelectorAll("[data-contar]").forEach(function (elemento) {
    const final = Number(elemento.dataset.contar);
    if (!Number.isInteger(final) || final === 0) return;
    const textoFinal = elemento.textContent; // el texto exacto que puso el servidor
    const inicio = performance.now();

    function paso(ahora) {
      const avance = Math.min(1, (ahora - inicio) / DURACION);
      const suave = 1 - Math.pow(1 - avance, 3); // rápido al principio, lento al final
      elemento.textContent = formatear(Math.round(final * suave));
      if (avance < 1) {
        requestAnimationFrame(paso);
      } else {
        elemento.textContent = textoFinal;
      }
    }
    elemento.textContent = formatear(0);
    requestAnimationFrame(paso);
  });
})();
