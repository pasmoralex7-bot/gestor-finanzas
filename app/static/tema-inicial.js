// Modo claro u oscuro, ANTES de dibujar la página (así no hay un parpadeo blanco).
// Se carga en <head>, antes de los estilos (base.html). El botón está en tema.js.
// Se usa lo que la persona eligió (guardado en el navegador); si nunca eligió,
// el modo de su sistema (Windows en oscuro → app en oscuro).
(function () {
  var guardado = localStorage.getItem("tema");
  var sistemaOscuro = window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.setAttribute("data-tema", guardado || (sistemaOscuro ? "oscuro" : "claro"));
})();
