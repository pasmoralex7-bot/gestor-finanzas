// Botón "Modo oscuro" / "Modo claro" del menú.
// El modo inicial lo pone un script pequeño en <head> (base.html), antes de dibujar la página.
// La elección se guarda en el navegador (localStorage): no va al servidor ni a la base de datos.

(function () {
  const boton = document.getElementById("cambiar-tema");
  if (!boton) return;
  const raiz = document.documentElement;

  function mostrar() {
    const oscuro = raiz.getAttribute("data-tema") === "oscuro";
    boton.textContent = oscuro ? "Modo claro" : "Modo oscuro";
    boton.setAttribute("aria-pressed", oscuro ? "true" : "false");
  }

  boton.addEventListener("click", function () {
    const nuevo = raiz.getAttribute("data-tema") === "oscuro" ? "claro" : "oscuro";
    raiz.setAttribute("data-tema", nuevo);
    localStorage.setItem("tema", nuevo);
    mostrar();
    // Los gráficos leen los colores al dibujarse: se les avisa para que se redibujen.
    document.dispatchEvent(new Event("tema-cambiado"));
  });

  mostrar();
  boton.hidden = false;
})();
