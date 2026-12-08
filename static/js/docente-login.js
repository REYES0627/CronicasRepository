(function () {
  "use strict";

  function iniciar() {
    var formulario = document.getElementById("formulario-login");
    var campo = document.getElementById("clave-docente");
    var boton = document.getElementById("boton-entrar");
    var avisos = document.getElementById("avisos");

    if (!formulario || !campo || !boton || !avisos) {
      return;
    }

    function mostrarAviso(texto) {
      avisos.textContent = texto;
      avisos.classList.remove("oculto");
    }

    function limpiarAviso() {
      avisos.textContent = "";
      avisos.classList.add("oculto");
    }

    function habilitar(estado) {
      boton.disabled = !estado;
    }

    var parametros = new URLSearchParams(
      window.location.search
    );
    if (parametros.get("motivo") === "clave") {
      mostrarAviso(
        "Tu clave dejó de ser válida. Vuelve a escribirla."
      );
    }

    campo.focus();

    if (Cronicas.docente.hayClave()) {
      habilitar(false);
      Cronicas.api
        .llamar("/api/docente/misiones", { rol: "docente" })
        .then(function () {
          window.location.href = "brigadas.html";
        })
        .catch(function () {
          Cronicas.docente.borrarClave();
          habilitar(true);
          campo.focus();
        });
    }

    formulario.addEventListener("submit", function (evento) {
      evento.preventDefault();
      limpiarAviso();

      var clave = campo.value.trim();
      if (!clave) {
        mostrarAviso("Escribe la clave del docente.");
        campo.focus();
        return;
      }

      habilitar(false);
      if (!Cronicas.docente.guardarClave(clave)) {
        habilitar(true);
        mostrarAviso(
          "Tu navegador no permite guardar la sesión del docente."
        );
        campo.focus();
        return;
      }

      Cronicas.api
        .llamar("/api/docente/misiones", { rol: "docente" })
        .then(function () {
          window.location.href = "brigadas.html";
        })
        .catch(function (error) {
          Cronicas.docente.borrarClave();
          habilitar(true);
          campo.value = "";
          if (error && error.status === 401) {
            mostrarAviso("La clave no es correcta.");
          } else {
            mostrarAviso(
              error && error.mensaje
                ? error.mensaje
                : "No se pudo entrar al panel. Inténtalo de nuevo."
            );
          }
          campo.focus();
        });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
