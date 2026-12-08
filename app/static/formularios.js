// Comportamiento de los formularios, sin JavaScript dentro del HTML
// (la política de seguridad de la app no permite scripts escritos en el HTML).
//
// - <form data-confirmar="¿Seguro?">: pregunta antes de enviar; con "Cancelar" no se envía.
// - <button class="cancelar"> dentro de un <details>: cierra el desplegable.
// - <button class="ver-clave" aria-controls="id">: muestra u oculta esa contraseña.

document.addEventListener("submit", function (evento) {
  const pregunta = evento.target.dataset.confirmar;
  if (pregunta && !window.confirm(pregunta)) {
    evento.preventDefault();
  }
});

document.addEventListener("click", function (evento) {
  const boton = evento.target.closest("button.cancelar");
  const desplegable = boton && boton.closest("details");
  if (desplegable) {
    desplegable.open = false;
  }
});

// Botón "Mostrar" de las contraseñas: cambia el campo entre puntos y texto visible.
document.addEventListener("click", function (evento) {
  const boton = evento.target.closest("button.ver-clave");
  if (!boton) {
    return;
  }
  const campo = document.getElementById(boton.getAttribute("aria-controls"));
  const mostrar = campo.type === "password";
  campo.type = mostrar ? "text" : "password";
  boton.textContent = mostrar ? "Ocultar" : "Mostrar";
  boton.setAttribute("aria-label", mostrar ? "Ocultar contraseña" : "Mostrar contraseña");
});

// Antes de enviar, las contraseñas vuelven a quedar ocultas (por si el navegador
// guarda lo escrito en campos de texto visibles).
document.addEventListener("submit", function (evento) {
  evento.target.querySelectorAll("button.ver-clave").forEach(function (boton) {
    document.getElementById(boton.getAttribute("aria-controls")).type = "password";
  });
});

// Los botones "Mostrar" empiezan ocultos: solo aparecen si este archivo funciona.
document.querySelectorAll("button.ver-clave").forEach(function (boton) {
  boton.hidden = false;
});
