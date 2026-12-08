(function () {
  "use strict";

  function iniciar() {
    var formulario = document.getElementById("formulario-ingreso");
    var campo = document.getElementById("codigo-brigada");
    var boton = document.getElementById("boton-entrar");
    var avisos = document.getElementById("avisos-ingreso");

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

    function entrar(codigo) {
      habilitar(false);
      limpiarAviso();
      Cronicas.sesion.guardar(codigo, "");
      Cronicas.api
        .llamar("/api/ingreso", {
          metodo: "POST",
          sinRedireccion: true
        })
        .then(function (datos) {
          var nombre = datos && datos.nombre ? datos.nombre : "";
          var codigoFinal =
            datos && datos.codigo ? datos.codigo : codigo;
          Cronicas.sesion.guardar(codigoFinal, nombre);
          window.location.href = "misiones.html";
        })
        .catch(function (error) {
          Cronicas.sesion.cerrar();
          habilitar(true);
          if (error && error.status === 401) {
            mostrarAviso(
              "Ese código no es válido. Revisa con tu docente."
            );
          } else {
            mostrarAviso(
              error && error.mensaje
                ? error.mensaje
                : "No se pudo entrar al archivo. Inténtalo de nuevo."
            );
          }
        });
    }

    formulario.addEventListener("submit", function (evento) {
      evento.preventDefault();
      var codigo = campo.value.trim();
      if (!codigo) {
        mostrarAviso("Escribe el código de tu brigada.");
        campo.focus();
        return;
      }
      entrar(codigo);
    });

    var parametros = new URLSearchParams(window.location.search);
    if (parametros.get("motivo") === "sesion") {
      mostrarAviso(
        "Tu sesión terminó. Vuelve a escribir tu código."
      );
    }

    campo.focus();

    var codigoGuardado = Cronicas.sesion.codigo();
    if (!codigoGuardado) {
      return;
    }

    habilitar(false);
    Cronicas.sesion.guardar(
      codigoGuardado,
      Cronicas.sesion.nombre() || ""
    );
    Cronicas.api
      .llamar("/api/ingreso", {
        metodo: "POST",
        sinRedireccion: true
      })
      .then(function (datos) {
        var nombre = datos && datos.nombre ? datos.nombre : "";
        var codigoFinal =
          datos && datos.codigo ? datos.codigo : codigoGuardado;
        Cronicas.sesion.guardar(codigoFinal, nombre);
        window.location.href = "misiones.html";
      })
      .catch(function () {
        Cronicas.sesion.cerrar();
        habilitar(true);
        campo.focus();
      });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", iniciar);
  } else {
    iniciar();
  }
})();
