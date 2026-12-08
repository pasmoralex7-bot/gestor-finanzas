// Comportamiento de los formularios, sin JavaScript dentro del HTML
// (la política de seguridad de la app no permite scripts escritos en el HTML).
//
// - <form data-confirmar="¿Seguro?">: pregunta antes de enviar; con "Cancelar" no se envía.
// - <button class="cancelar"> dentro de un <details>: cierra el desplegable.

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
