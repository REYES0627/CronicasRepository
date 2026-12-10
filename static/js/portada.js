(function () {
  "use strict";

  var VELOCIDAD = 24;

  function prefiereMenosMovimiento() {
    return Boolean(
      window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches
    );
  }

  function vigilarMenosMovimiento(completar) {
    if (!window.matchMedia) {
      return;
    }
    var consulta = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    );
    if (!consulta.addEventListener) {
      return;
    }
    consulta.addEventListener("change", function (evento) {
      if (evento.matches) {
        completar();
      }
    });
  }

  function iniciar() {
    var seccion = document.getElementById("premisa");
    var texto = document.getElementById("premisa-texto");

    if (
      !seccion ||
      !texto ||
      !texto.parentNode ||
      prefiereMenosMovimiento()
    ) {
      return;
    }

    var contenido = String(texto.textContent || "")
      .replace(/\s+/g, " ")
      .trim();

    if (!contenido) {
      return;
    }

    var salida = document.createElement("span");
    salida.className = "premisa-escritura";
    salida.setAttribute("aria-hidden", "true");

    var alturaTexto = texto.offsetHeight;
    if (alturaTexto > 0) {
      salida.style.minHeight = alturaTexto + "px";
    }

    var posicion = 0;
    var terminado = false;
    var temporizador = null;

    function limpiarOyentes() {
      seccion.removeEventListener("click", completar);
      document.removeEventListener("keydown", completar, true);
    }

    function completar() {
      if (terminado) {
        return;
      }
      terminado = true;
      if (temporizador !== null) {
        window.clearTimeout(temporizador);
        temporizador = null;
      }
      salida.textContent = contenido;
      salida.classList.add("premisa-escritura--lista");
      salida.style.minHeight = "";
      limpiarOyentes();
    }

    function escribir() {
      if (terminado) {
        return;
      }
      posicion += 1;
      salida.textContent = contenido.slice(0, posicion);
      if (posicion >= contenido.length) {
        completar();
        return;
      }
      temporizador = window.setTimeout(escribir, VELOCIDAD);
    }

    texto.parentNode.insertBefore(salida, texto.nextSibling);
    texto.classList.add("solo-lectores");

    seccion.addEventListener("click", completar);
    document.addEventListener("keydown", completar, true);
    vigilarMenosMovimiento(completar);
    temporizador = window.setTimeout(escribir, VELOCIDAD);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
